"""Read AVL lifting surfaces and build a closed, neutral-control OpenCASCADE model."""
from dataclasses import dataclass, field
from pathlib import Path
import math
import re
import numpy as np


def numbers(row, counts=None):
    vals = [float(x.replace("D", "E").replace("d", "e")) for x in row.split()]
    if not all(map(math.isfinite, vals)) or (counts and len(vals) not in counts):
        raise ValueError(f"unexpected numeric record: {row}")
    return vals


def clean(row):
    return re.split(r"[#!]", row, 1)[0].strip()


def naca(code):
    if not re.fullmatch(r"[0-9]{4}", code):
        raise ValueError(f"expected a four-digit NACA designation, got {code}")
    m, p, t = int(code[0])/100, int(code[1])/10, int(code[2:])/100
    if not t or (m and not p):
        raise ValueError(f"invalid or zero-thickness NACA {code}")
    x = (1 - np.cos(np.linspace(0, math.pi, 101)))/2
    zt = 5*t*(0.2969*np.sqrt(x) - 0.126*x - 0.3516*x**2 + 0.2843*x**3 - 0.1015*x**4)
    if m:
        left = x < p
        d = np.where(left, p**2, (1-p)**2)
        camber = np.where(left, 2*p*x-x*x, 1-2*p+2*p*x-x*x)*m/d
        ang = np.arctan(2*m*(p-x)/d)
    else:
        camber = ang = np.zeros_like(x)
    upper = np.c_[x - zt*np.sin(ang), camber + zt*np.cos(ang)]
    lower = np.c_[x + zt*np.sin(ang), camber - zt*np.cos(ang)]
    # AVL-style unit-chord contour. Close the slightly staggered NACA TE at x/c=1.
    upper[-1, 0] = lower[-1, 0] = 1
    return np.vstack((upper[::-1], lower[1:]))


@dataclass
class Section:
    data: list
    profile: object = None
    controls: dict = field(default_factory=dict)


@dataclass
class Surface:
    name: str
    sections: list = field(default_factory=list)
    mirror: float | None = None
    incidence: float = 0
    scale: list = field(default_factory=lambda: [1., 1., 1.])
    translate: list = field(default_factory=lambda: [0., 0., 0.])


def load_avl(path):
    lines = [s for row in path.read_text().splitlines() if (s := clean(row))]
    i = 0

    def take():
        nonlocal i
        if i >= len(lines):
            raise ValueError("unexpected end of AVL file")
        s = lines[i]
        i += 1
        return s

    title, mach = take(), numbers(take(), [1])[0]
    sym = numbers(take(), [3])
    if any(sym[:2]):
        raise ValueError("AVL image/ground symmetry is unsupported: provide explicit geometry or YDUPLICATE")
    refs, origin = numbers(take(), [3]), numbers(take(), [3])
    if min(refs) <= 0:
        raise ValueError("all AVL reference dimensions must be positive")
    if i < len(lines) and re.match(r"[+\-.\d]", lines[i]):
        numbers(take(), [1])  # optional inviscid model drag offset
    surfaces, surf, sec, dependencies = [], None, None, [path]
    while i < len(lines):
        line = take()
        fields = line.split()
        key = fields[0].upper()[:4]
        if len(fields) != 1:
            raise ValueError(f"{path}:{i}: unsupported keyword arguments: {line}")
        if key == "SURF":
            surf = Surface(take())
            numbers(take(), [2, 4])
            surfaces.append(surf)
            sec = None
        elif surf is None or key == "BODY":
            raise ValueError(f"unsupported geometry record: {line}")
        elif key == "SECT":
            sec = Section(numbers(take(), [5, 7]))
            if sec.data[3] <= 0:
                raise ValueError("a zero/negative chord requires an explicit tip geometry")
            surf.sections.append(sec)
        elif key in ("AIRF", "AFIL", "NACA") and sec is not None:
            if sec.profile is not None:
                raise ValueError("duplicate airfoil declaration")
            if key == "AIRF":
                coords = []
                while i < len(lines) and re.match(r"[+\-.\d]", lines[i]):
                    coords.append(numbers(take(), [2]))
                sec.profile = np.asarray(coords)
            elif key == "AFIL":
                name = take().strip('"').strip("'")
                foil = path.parent / name
                rows = [s for row in foil.read_text().splitlines() if (s := clean(row))]
                try:
                    numbers(rows[0], [2])
                except ValueError:
                    rows = rows[1:]  # optional XFOIL/Selig title
                sec.profile = np.asarray([numbers(row, [2]) for row in rows])
                dependencies.append(foil)
            else:
                sec.profile = naca(take())
        elif key == "CONT" and sec is not None:
            name, *data = take().split()
            if name in sec.controls:
                raise ValueError(f"duplicate control {name}")
            val = numbers(" ".join(data), [6])
            if not 0 < abs(val[1]) < 1:
                raise ValueError("supported hinges must lie strictly inside the chord")
            sec.controls[name] = val
        elif key == "YDUP":
            surf.mirror, = numbers(take(), [1])
        elif key in ("ANGL", "AINC"):
            surf.incidence, = numbers(take(), [1])
        elif key in ("TRAN", "SCAL"):
            vals = numbers(take(), [3])
            if key == "TRAN":
                surf.translate = vals
            else:
                if min(vals) <= 0:
                    raise ValueError("SCALE requires positive factors")
                surf.scale = vals
        elif key in ("COMP", "INDE", "CLAF", "CDCL"):
            numbers(take(), [6] if key == "CDCL" else [1])
        else:
            raise ValueError(f"{path}: unsupported AVL directive or misplaced record: {line}")
    if not surfaces:
        raise ValueError("no SURFACE records")
    for surf in surfaces:
        if len(surf.sections) < 2:
            raise ValueError(f"{surf.name}: at least two sections are required")
        if any(s.profile is None for s in surf.sections):
            raise ValueError(f"TODO: supply finite airfoil ordinates at every {surf.name} section")
    return title, mach, refs, origin, surfaces, dependencies


def branches(profile):
    if profile.ndim != 2 or len(profile) < 5:
        raise ValueError("airfoil requires a TE-to-LE-to-TE contour")
    j = np.argmin(profile[:, 0])
    a, b = profile[:j+1][::-1], profile[j:]
    if min(len(a), len(b)) < 2 or any(np.any(np.diff(v[:, 0]) <= 0) for v in (a, b)):
        raise ValueError("airfoil branches must be single valued in x/c")
    if abs(a[0, 0]) > 0.005 or any(abs(v[-1, 0]-1) > 1e-6 for v in (a,b)):
        raise ValueError("expected normalized unit-chord airfoil coordinates")
    if np.interp(.5, a[:, 0], a[:, 1]) < np.interp(.5, b[:, 0], b[:, 1]):
        a, b = b, a
    xs = np.unique(np.r_[a[1:-1, 0], b[1:-1, 0]])
    if np.any(np.interp(xs,a[:,0],a[:,1]) <= np.interp(xs,b[:,0],b[:,1])):
        raise ValueError("zero or crossed airfoil thickness inside chord")
    return a, b


def section_wires(occ, sec, normal, surf, hinge, mirror, units, rotate):
    up, low = branches(sec.profile)
    cuts = [up[0,0], 1.] if hinge is None else [up[0,0], hinge, 1.]
    pts = {}
    angle = math.radians(surf.incidence + sec.data[4]) if rotate else 0.
    chord = sec.data[3]
    ex = np.array([1.,0.,0.])

    def point(x, z):
        if (x,z) not in pts:
            px = x*math.cos(angle) + z*math.sin(angle)
            pz = z*math.cos(angle) - x*math.sin(angle)
            xyz = (np.array(sec.data[:3]) + chord*(px*ex + pz*normal))*surf.scale + surf.translate
            if mirror:
                xyz[1] = 2*surf.mirror - xyz[1]
            pts[x,z] = occ.addPoint(*(xyz*units))
        return pts[x,z]

    def curve(data, lo, hi, reverse):
        xx = [lo, *data[(data[:,0]>lo) & (data[:,0]<hi),0], hi]
        nodes = [point(x, np.interp(x, data[:,0], data[:,1])) for x in xx]
        if reverse:
            nodes.reverse()
        tag = occ.addSpline(nodes) if len(nodes) > 2 else occ.addLine(*nodes)
        return tag, nodes[0], nodes[-1]

    wires = []
    for lo, hi in zip(cuts, cuts[1:]):
        # Keep each neutral control portion as a single solid. Splitting its
        # wire allows independently prescribed node counts in each x/c band.
        knots=sorted({lo,hi,*[v for v in ((.00075,.015,.40,.75) if "wing" in surf.name.lower() else (.00075,.015)) if lo<v<hi]})
        upper=[curve(up,x,y,False) for x,y in zip(knots,knots[1:])]
        lower=[curve(low,x,y,True) for x,y in reversed(list(zip(knots,knots[1:])))]
        u0,u1=upper[0][1],upper[-1][2]
        l1,l0=lower[0][1],lower[-1][2]
        edges=[e[0] for e in upper]
        if u1 != l1:
            edges.append(occ.addLine(u1,l1))
        edges.extend(e[0] for e in lower)
        if l0 != u0:
            edges.append(occ.addLine(l0,u0))
        wires.append(occ.addWire(edges, checkClosed=True))
    return wires


def parts(occ, surfaces, units, rotate):
    solids, owners, expected = [], [], set()
    for surf in surfaces:
        sec = surf.sections
        known = {}
        for j,s in enumerate(sec):
            hinges = {abs(v[1]) for v in s.controls.values()}
            if len(hinges)>1:
                raise ValueError(f"{surf.name}: multiple hinge stations on one section are unsupported")
            if hinges:
                known[j] = hinges.pop()
        hinge = [known[min(known, key=lambda k:abs(k-j))] if known else None for j in range(len(sec))]
        span = np.diff(np.asarray([s.data[1:3] for s in sec]), axis=0)
        lens = np.linalg.norm(span,axis=1)
        if min(lens) <= 0:
            raise ValueError("consecutive sections coincide in the y-z plane")
        span = span/lens[:,None]
        station = np.vstack((span[0], span[:-1]+span[1:], span[-1]))
        if np.min(np.linalg.norm(station,axis=1)) < 1e-8:
            raise ValueError("folded-back section frame")
        station /= np.linalg.norm(station,axis=1)[:,None]
        normals = np.c_[np.zeros(len(sec)),-station[:,1],station[:,0]]
        # A section on the mirror plane must end on that plane. An oblique
        # thickness axis here would penetrate the opposite half at the root.
        if surf.mirror is not None:
            for j in (0, len(sec)-1):
                y = sec[j].data[1]*surf.scale[1] + surf.translate[1]
                if abs(y-surf.mirror) <= 1e-12:
                    if abs(normals[j,2]) < 1e-8:
                        raise ValueError("duplicating a vertical section on the mirror plane is ambiguous")
                    normals[j] = [0., 0., np.sign(normals[j,2])]
        for mirror in ([False,True] if surf.mirror is not None else [False]):
            wires = [section_wires(occ,s,n,surf,h,mirror,units,rotate) for s,n,h in zip(sec,normals,hinge)]
            used = set()
            for j,(left,right) in enumerate(zip(wires,wires[1:])):
                controls = sorted(sec[j].controls.keys() & sec[j+1].controls.keys())
                used.update(controls)
                signs = {np.sign(sec[k].controls[c][1]) for c in controls for k in (j,j+1)}
                if len(signs)>1:
                    raise ValueError("mixed leading/trailing edge hinge definitions")
                for portion,(a,b) in enumerate(zip(left,right)):
                    ctrl = controls if signs and portion == (1 if next(iter(signs))>0 else 0) else []
                    names = [surf.name, *ctrl]
                    label = "wall_" + "_".join(re.sub(r"[^a-zA-Z0-9_]+","_",name) for name in names)
                    if mirror or surf.mirror is not None:
                        label += "_mirror" if mirror else "_source"
                    solid = occ.addThruSections([a,b], makeSolid=True, makeRuled=True)
                    if len(solid)!=1 or solid[0][0]!=3:
                        raise ValueError("failed to create closed section loft")
                    solids.extend(solid)
                    owners.append((label, tuple(names),mirror))
                    expected.add(label)
            if set().union(*(s.controls.keys() for s in sec)) != used:
                raise ValueError(f"{surf.name}: isolated CONTROL has no bounded span interval")
    if len(expected)!=len(set(owners)):
        raise ValueError("ambiguous marker names after sanitization")
    return solids, [o[0] for o in owners], expected
