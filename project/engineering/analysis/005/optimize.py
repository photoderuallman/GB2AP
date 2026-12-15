#!/usr/bin/env python3
"""GB2A-P task 005. Search for the highest screened still-air cruise range.
Python 3.9+ standard library and AVL 3.52. See --help and accompanying README.
All dimensions are SI, angles in degrees. Screening hypotheses are editable.
"""
import argparse
import collections
import dataclasses
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile

G = 9.80665                 # m/s², standard gravity, task 004
MTOW, FUEL_FRAC = 8618., .70   # kg, dimensionless, task 005
CABIN, BAGS = 4., 2.        # m³ clear volumes, task 005
# Task 002/004 atmosphere, payload, analogue dry mass and fuel density.
# Other entries are trial hypotheses chosen for task 005, not measured data.
DEFAULTS = {
    'sea_density_kg_m3': 1.225, 'sea_sound_m_s': 340.294,
    'cruise_density_kg_m3': .36392, 'cruise_sound_m_s': 295.07,
    'liftoff_m_s': 82., 'climb_m_s': 110., 'approach_m_s': 72.,
    'climb_gradient': .04, 'approach_gradient': -.0524, 'turn_load_factor': 1.3,
    'max_strip_cl': 1.35, 'max_alpha_deg': 10., 'max_tail_deg': 12.,
    'min_static_margin_mac': .02, 'min_cnb_per_rad': .005,
    'static_thrust_N': 20462., 'cruise_flow_lb_h': 1188.,
    'tsfc_weight_per_h': .95, 'phase_burn_fraction_mtow': .03,
    'reserve_fraction_loaded_fuel': .15, 'fuel_kg_m3': 800.,
    'tank_fraction_gross_wing': .55, 'body_clear_width_m': 1.55,
    'body_clear_height_m': 1.35, 'cabin_start_m': 1.1,
    'body_radial_allowance_m': .06, 'body_wet_cylinder_fraction': .75,
    'friction_form_coefficient': .0032, 'wave_onset_normal_mach': .70,
    'wave_drag_gain': 1.5, 'base_core_kg': 3000.,
    'wing_kg_m2': 19., 'tail_kg_m2': 13., 'crew_kg': 180., 'bags_kg': 46.,
}

# Bounds below are editable, finite design priors for fields marked x.
# They are proposals of this search, not additional user restrictions.
PRIORS = {
    'wing_taper': (.0,1.0), 'wing_sweep_deg': (0.,100.), 'wing_dihedral_deg': (.1,15.),
    'wing_twist_deg': (-10.,10.), 'kink_eta': (.1,1.), 'kink_chord_bias': (-1.,1.),
    'outer_sweep_delta_deg': (-100.,100.), 'winglet_height_m': (.1,3.),
    'winglet_cant_deg': (1.,100.), 'span_h_m': (0.1,10.), 'span_v_m': (.1,5.0),
    'root_h_m': (.1,3.), 'root_v_m': (0.1,5.), 'taper_h': (.1,1.),
    'taper_v': (.1,1.), 'sweep_h_deg': (0.,90.), 'sweep_v_deg': (1.,100.),
    'twist_h_deg': (-5.,5.), 'tail_bias_deg': (-10.,10.),
    'tail_kink': (-.15,.15), 'fin_kink': (-1.,1.),
    'core_station_m': (0.1,10.), 'forward_tank_preference': (0.,1.), 'fuel_fill': (.1,3.),
}
# Unit-cube genes for template ranges or categorical choices.
EXTRA = ('mac','span','wing_x','stab_x','stab_z','fin_x','fin_z','has_kink',
         'has_winglet','wing_root_foil','wing_tip_foil','tail_foil','fin_foil',
         'tail_sections','fin_sections')
GENES = list(PRIORS) + list(EXTRA)
NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'


def number_token(token, unit_coordinate, proposed=None):
    """Single number is fixed, lo-hi interpolates, x needs a derived value."""
    if token.lower() == 'x' and proposed is not None:
        return proposed
    if re.fullmatch(NUMBER, token):
        return float(token)
    pair = re.fullmatch(f'({NUMBER})-({NUMBER})', token)
    if pair:
        lo, hi = map(float, pair.groups())
        if hi >= lo:
            return lo + (hi-lo)*unit_coordinate
    raise ValueError(f'Unsupported limits token or missing derived value: {token}')


def read_limits(path):
    lines = [re.split('[#!]', s)[0].strip() for s in path.read_text().splitlines()]
    lines = [s for s in lines if s]
    if len(lines)<6 or lines[5]!='SURFACE':
        raise ValueError('Expected the task 005 five-line header and surface blocks')
    title, mach, sym, ref, origin = lines[:5]
    if float(mach)!=.83 or list(map(float,sym.split()))!=[0,0,0] or len(ref.split())!=3:
        raise ValueError('Expected Mach 0.83, explicit mirrored surfaces and three references')
    if list(map(float,origin.split()))!=[0,0,0]:
        raise ValueError('Expected the task 005 origin')
    blocks = {}
    i=5
    while i<len(lines):
        if lines[i]!='SURFACE': raise ValueError(f'Expected SURFACE at {lines[i]}')
        name, mesh = lines[i+1:i+3]
        if name in blocks: raise ValueError(f'Duplicate {name}')
        b={'mesh':mesh}
        if len(mesh.split())!=4 or not all(re.fullmatch(NUMBER,t) for t in mesh.split()):
            raise ValueError('Expected fixed four-value surface grid')
        i+=3
        while i<len(lines) and lines[i]!='SURFACE':
            k=lines[i]; i+=1
            if k in ('AFIL','AFILE'):
                # The supplied stab and fin AFIL entries have no argument.
                if i<len(lines) and lines[i]=='x': i+=1
            elif k in ('YDUPLICATE','ANGLE','TRANSLATE','SECTION') and k not in b:
                b[k]=lines[i]; i+=1
            else: raise ValueError(f'Unsupported or duplicate template entry {k}')
        if b.get('SECTION','').split()!=['x']*5 or len(b['TRANSLATE'].split())!=3:
            raise ValueError(f'Expected five free section fields and a translation for {name}')
        blocks[name]=b
    if set(blocks)!=set(('Wing','Stab','Rudder')):
        raise ValueError('Expected Wing, Stab and Rudder (the fixed fin)')
    for name in ('Wing','Stab'):
        if float(blocks[name]['YDUPLICATE'])!=0: raise ValueError('Expected mirror about y=0')
    if 'YDUPLICATE' in blocks['Rudder']: raise ValueError('Expected one fin')
    return title,float(mach),sym,ref.split(),origin,blocks


def lerp(a,b,t): return a+(b-a)*t

def choose(items,t): return items[min(len(items)-1,int(t*len(items)))]

def tan(d): return math.tan(math.radians(d))

def rows(points): return '\n'.join(' '.join(f'{v:.10g}' for v in p) for p in points)

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def naca(name):
    """Analytic 4-digit and normal (non-reflex) 230-series mean lines."""
    xs=[(1-math.cos(i*math.pi/60))/2 for i in range(61)]
    up=[]; low=[]
    for x in xs:
        thick=int(name[-2:])*.01
        yt=5*thick*(.2969*math.sqrt(x)-.1260*x-.3516*x*x+.2843*x**3-.1015*x**4)
        if name=='23012':
            m,k=.2025,15.957  # standard 230 mean-line constants, PDAS NACA456
            if x<m:
                yc=k/6*(x**3-3*m*x*x+m*m*(3-m)*x)
                slope=k/6*(3*x*x-6*m*x+m*m*(3-m))
            else: yc,slope=k*m**3*(1-x)/6,-k*m**3/6
        else:
            cam=int(name[0])*.01; p=int(name[1])*.1
            if not cam: yc=slope=0.
            else:
                den=p*p if x<p else (1-p)**2
                yc=cam/den*((2*p*x-x*x) if x<p else (1-2*p+2*p*x-x*x))
                slope=2*cam/den*(p-x)
        theta=math.atan(slope)
        up.append((x-yt*math.sin(theta),yc+yt*math.cos(theta)))
        low.append((x+yt*math.sin(theta),yc-yt*math.cos(theta)))
    return list(reversed(up))+low[1:]


def airfoils(paths):
    # NASA TP-2969 Table XVII, task 002 transcription. Embedded for portability.
    tab=[tuple(map(float,s.split(','))) for s in SC.strip().splitlines()]
    sc=[(x,u) for x,u,l in reversed(tab)]+[(x,l) for x,u,l in tab[1:]]
    foils={n:naca(n) for n in ('2412','23012','0010','0012')}
    foils['SC20612']=sc
    for p in paths:
        pts=[]
        for i,s in enumerate(p.read_text().splitlines()):
            if not s.strip(): continue
            try: x,z=map(float,s.split())
            except ValueError:
                if i==0: continue
                raise ValueError(f'Invalid airfoil coordinate line in {p}')
            pts.append((x,z))
        if (len(pts)<8 or not all(math.isfinite(x) and math.isfinite(z) for x,z in pts)
              or not all(-.02<=x<=1.02 and abs(z)<.5 for x,z in pts)
              or min(x for x,z in pts)>.01 or min(pts[0][0],pts[-1][0])<.98):
            raise ValueError(f'Expected normalized trailing-edge to nose to trailing-edge coordinates in {p}')
        if p.stem in foils: raise ValueError('Duplicate airfoil identifier')
        foils[p.stem]=pts
    return foils


@dataclasses.dataclass
class Station:
    x:float
    y:float
    z:float
    c:float
    inc:float
    foil:str


def surface_metrics(stations,vertical=False):
    """Single side. Analytic chord integrals along the projected span."""
    area=c2=skin=0.
    for a,b in zip(stations,stations[1:]):
        dy,dz=b.y-a.y,b.z-a.z
        db=dz if vertical else dy
        area+=db*(a.c+b.c)/2
        c2+=db*(a.c*a.c+a.c*b.c+b.c*b.c)/3
        skin+=math.hypot(dy,dz)*(a.c+b.c)/2
    return area,c2,skin


def planform(g,lim,foils):
    title,mach,sym,refs,origin,blocks=lim
    v={k:lerp(*bounds,g[k]) for k,bounds in PRIORS.items()}
    wlist=['2412','23012','SC20612']+[s for s in foils if s not in ('2412','23012','SC20612','0010','0012')]
    rootfoil=choose(wlist,g['wing_root_foil']); tipfoil=choose(wlist,g['wing_tip_foil'])
    mac=number_token(refs[1],g['mac'],lerp(1.3,3.,g['mac']))
    span=number_token(refs[2],g['span'],lerp(10.,20.,g['span']))
    tr={}
    for s,k in [('Wing','wing'),('Stab','stab'),('Rudder','fin')]:
        ts=blocks[s]['TRANSLATE'].split()
        tr[s]=[number_token(t,g.get(k+'_'+axis,.5),0.) for t,axis in zip(ts,'xyz')]
        if tr[s][1]!=0: raise ValueError('Expected centreline translation')
    winglet=g['has_winglet']>.5; height=v['winglet_height_m'] if winglet else 0
    outer=span/2-height*tan(v['winglet_cant_deg'])
    kink=v['kink_eta'] if g['has_kink']>.35 else 1.
    etas=[0,kink,1.] if kink<1 else [0,1.]
    def wstation(t):
        y=t*outer
        c=lerp(1.,v['wing_taper'],t)+(v['kink_chord_bias'] if 0<t<1 else 0)
        x=outer*(min(t,kink)*tan(v['wing_sweep_deg'])+
                 max(t-kink,0)*tan(v['wing_sweep_deg']+v['outer_sweep_delta_deg']))
        return Station(x,y,y*tan(v['wing_dihedral_deg']),c,t*v['wing_twist_deg'],
                       rootfoil if t<1 else tipfoil)
    w=[wstation(e) for e in etas]
    if winglet:
        tip=w[-1]
        w.append(Station(tip.x+.35*height,span/2,tip.z+height,.5*tip.c,
                         tip.inc,tipfoil))
    area,second,_=surface_metrics(w)
    scale=mac*area/second
    for s in w:
        s.c*=scale
        # Quarter-chord sweep referenced to the root quarter chord.
        s.x+=(scale-s.c)/4
    area,second,wskin=surface_metrics(w)
    area*=2
    if abs(number_token(refs[0],.5,area)-area)>1e-7: raise ValueError('Derived Sref conflicts with template')
    def tail(is_fin):
        p='v' if is_fin else 'h'
        frac=[0,.5,1.] if g['fin_sections' if is_fin else 'tail_sections']>.5 else [0,1.]
        stations=[]
        for t in frac:
            spanpos=v['span_'+p+'_m']*t/(1 if is_fin else 2)
            c=v['root_'+p+'_m']*(lerp(1.,v['taper_'+p],t)+
                (v['fin_kink' if is_fin else 'tail_kink'] if t==.5 else 0.))
            x=spanpos*tan(v['sweep_'+p+'_deg'])+(v['root_'+p+'_m']-c)/4
            foil=choose(('0010','0012'),g['fin_foil' if is_fin else 'tail_foil'])
            stations.append(Station(x,0 if is_fin else spanpos,spanpos if is_fin else 0,
                                    c,0 if is_fin else t*v['twist_h_deg'],foil))
        return stations
    surfs={'Wing':w,'Stab':tail(False),'Rudder':tail(True)}
    angles={'Wing':number_token(blocks['Wing']['ANGLE'],.5,0.),
            'Stab':number_token(blocks['Stab']['ANGLE'],g['tail_bias_deg'],v['tail_bias_deg'])}
    return surfs,tr,angles,area,mac,span,v


def geometry_text(model,lim,foils):
    surfaces,tr,angles,area,mac,span,_=model
    title,mach,sym,_,origin,blocks=lim
    lines=[title,str(mach),sym,rows([(area,mac,span)]),origin,'0.0']
    for name,ss in surfaces.items():
        b=blocks[name]
        lines.extend(['SURFACE',name,b['mesh']])
        if 'YDUPLICATE' in b: lines.extend(['YDUPLICATE',b['YDUPLICATE']])
        if name in angles: lines.extend(['ANGLE',str(angles[name])])
        lines.extend(['TRANSLATE',rows([tr[name]])])
        for s in ss:
            lines+=['SECTION',rows([(s.x,s.y,s.z,s.c,s.inc)]),'AIRFOIL',rows(foils[s.foil])]
            if name=='Stab':
                # Virtual all-moving tail for static pitch trim. No hinge hardware design.
                lines+=['CONTROL','tailtrim 1.0 0.0 0.0 1.0 0.0 1.0']
    return '\n'.join(lines)+'\n'

SC = """
0,0,0
0.002,0.0092,-0.0092
0.005,0.0141,-0.0141
0.01,0.019,-0.019
0.02,0.0252,-0.0252
0.03,0.0296,-0.0296
0.04,0.0329,-0.0329
0.05,0.0355,-0.0355
0.06,0.0378,-0.0378
0.07,0.0398,-0.0398
0.08,0.0416,-0.0416
0.09,0.0432,-0.0432
0.1,0.0447,-0.0447
0.11,0.046,-0.046
0.12,0.0472,-0.0473
0.13,0.0484,-0.0485
0.14,0.0495,-0.0496
0.15,0.0505,-0.0506
0.16,0.0514,-0.0515
0.17,0.0523,-0.0524
0.18,0.0531,-0.0532
0.19,0.0538,-0.054
0.2,0.0545,-0.0547
0.21,0.0551,-0.0554
0.22,0.0557,-0.056
0.23,0.0563,-0.0565
0.24,0.0568,-0.057
0.25,0.0573,-0.0575
0.26,0.0577,-0.0579
0.27,0.0581,-0.0583
0.28,0.0585,-0.0586
0.29,0.0588,-0.0589
0.3,0.0591,-0.0592
0.31,0.0593,-0.0594
0.32,0.0595,-0.0595
0.33,0.0597,-0.0596
0.34,0.0599,-0.0597
0.35,0.06,-0.0598
0.36,0.0601,-0.0598
0.37,0.0602,-0.0598
0.38,0.0602,-0.0598
0.39,0.0602,-0.0597
0.4,0.0602,-0.0596
0.41,0.0602,-0.0594
0.42,0.0601,-0.0592
0.43,0.06,-0.0589
0.44,0.0599,-0.0586
0.45,0.0598,-0.0582
0.46,0.0596,-0.0578
0.47,0.0594,-0.0573
0.48,0.0592,-0.0567
0.49,0.0589,-0.0561
0.5,0.0586,-0.0554
0.51,0.0583,-0.0546
0.52,0.058,-0.0538
0.53,0.0576,-0.0529
0.54,0.0572,-0.0519
0.55,0.0568,-0.0509
0.56,0.0563,-0.0497
0.57,0.0558,-0.0485
0.58,0.0553,-0.0472
0.59,0.0547,-0.0458
0.6,0.0541,-0.0444
0.61,0.0534,-0.0429
0.62,0.0527,-0.0414
0.63,0.052,-0.0398
0.64,0.0512,-0.0382
0.65,0.0504,-0.0365
0.66,0.0495,-0.0348
0.67,0.0486,-0.033
0.68,0.0476,-0.0312
0.69,0.0466,-0.0294
0.7,0.0456,-0.0276
0.71,0.0445,-0.0258
0.72,0.0434,-0.024
0.73,0.0422,-0.0222
0.74,0.041,-0.0204
0.75,0.0397,-0.0186
0.76,0.0384,-0.0168
0.77,0.0371,-0.015
0.78,0.0357,-0.0133
0.79,0.0343,-0.0117
0.8,0.0328,-0.0102
0.81,0.0313,-0.0087
0.82,0.0297,-0.0073
0.83,0.0281,-0.006
0.84,0.0265,-0.0048
0.85,0.0248,-0.0037
0.86,0.0231,-0.0028
0.87,0.0213,-0.0021
0.88,0.0195,-0.0016
0.89,0.0176,-0.0012
0.9,0.0157,-0.001
0.91,0.0137,-0.001
0.92,0.0117,-0.0013
0.93,0.0096,-0.0018
0.94,0.0075,-0.0025
0.95,0.0053,-0.0035
0.96,0.0031,-0.0048
0.97,0.0008,-0.0063
0.98,-0.0016,-0.0081
0.99,-0.0041,-0.0102
1,-0.0067,-0.0125
"""

def tank_section(pts,forward):
    """Clip the airfoil polygon at 45% chord. Return cell area and first x-moment."""
    cut=.45
    poly=[]
    for p,q in zip(pts,pts[1:]+pts[:1]):
        p_in=(p[0]<=cut)==forward; q_in=(q[0]<=cut)==forward
        if p_in: poly.append(p)
        if p_in!=q_in: poly.append((cut,lerp(p[1],q[1],(cut-p[0])/(q[0]-p[0]))))
    cross=[(x*v-u*z,x+u) for (x,z),(u,v) in zip(poly,poly[1:]+poly[:1])]
    area=sum(c for c,x in cross)/2
    if abs(area)<1e-8: raise ValueError('Airfoil with zero-width fuel cell')
    return abs(area),math.copysign(1.,area)*sum(c*x for c,x in cross)/6


def loading(model,a,foils):
    surf,tr,ang,S,mac,span,v=model
    width,height=a['body_clear_width_m'],a['body_clear_height_m']
    outer_diameter=math.hypot(width,height)+2*a['body_radial_allowance_m']
    cabin0=a['cabin_start_m']; cabin1=cabin0+CABIN/(width*height)
    bag1=cabin1+BAGS/(width*height)
    # Separate longitudinal rectangular clear-air bays, tanks outboard of the body.
    if bag1>min(tr['Stab'][0],tr['Rudder'][0]): raise Rejected('compartment fit')
    items=[('core',a['base_core_kg'],v['core_station_m'],0.,0.),
           ('crew',a['crew_kg'],(cabin0+cabin1)/2,0.,0.),
           ('baggage',a['bags_kg'],(cabin1+bag1)/2,0.,0.)]
    tanks=[]
    sections={name:[tank_section(p,forward) for forward in (True,False)] for name,p in foils.items()}
    for name,ss in surf.items():
        tx,ty,tz=tr[name]
        for s,e in zip(ss,ss[1:]):
            dy,dz=e.y-s.y,e.z-s.z
            ds=math.hypot(dy,dz)
            plan_area=ds*(s.c+e.c)/2
            # Area-based dry mass proxy with a span penalty for wing bending.
            areal=(a['wing_kg_m2']*(span/16.)**.65 if name=='Wing' else a['tail_kg_m2'])
            frac=(s.c+2*e.c)/(3*(s.c+e.c))
            c=lerp(s.c,e.c,frac)
            x=tx+lerp(s.x,e.x,frac)+.4*c
            y=lerp(s.y,e.y,frac); z=tz+lerp(s.z,e.z,frac)
            sides=[1] if name=='Rudder' else [-1,1]
            for sign in sides: items.append((name,areal*plan_area,x,sign*y,z))
            if name!='Wing' or dy<=abs(dz): continue
            start=max(0,(outer_diameter/2-s.y)/dy)
            if start>=1: continue
            # Three-point Gauss quadrature integrates cubic volume and quartic first moments.
            for xi,wt in [(-math.sqrt(.6),5/9),(0.,8/9),(math.sqrt(.6),5/9)]:
                t=start+(1+xi)*(1-start)/2
                c=lerp(s.c,e.c,t)
                for j,label in enumerate(('forward_fuel','aft_fuel')):
                    area=lerp(sections[s.foil][j][0],sections[e.foil][j][0],t)
                    moment=lerp(sections[s.foil][j][1],sections[e.foil][j][1],t)
                    vol=wt*(1-start)/2*dy*c*c*area
                    tank_kg=vol*a['tank_fraction_gross_wing']*a['fuel_kg_m3']
                    x=tx+lerp(s.x,e.x,t)+moment/area*c
                    for sign in [-1,1]:
                        tanks.append((label,tank_kg,x,sign*lerp(s.y,e.y,t),tz+lerp(s.z,e.z,t)))
    dry=sum(p[1] for p in items)
    cap=sum(p[1] for p in tanks)
    if dry>=MTOW or cap<=0: raise Rejected('mass or tank capacity')
    fuel=v['fuel_fill']*min(cap,MTOW-dry,dry*FUEL_FRAC/(1-FUEL_FRAC))
    fcap=sum(m for n,m,*_ in tanks if n=='forward_fuel')
    acap=cap-fcap
    fload=lerp(max(0.,fuel-acap),min(fuel,fcap),v['forward_tank_preference'])
    fills={'forward_fuel':fload/fcap,'aft_fuel':(fuel-fload)/acap}
    fuel_items=[(name,m*fills[name],x,y,z) for name,m,x,y,z in tanks]
    # Collapse each side to one point per kind plus its internal parallel-axis inertia.
    package={'human_volume_m3':CABIN,'luggage_volume_m3':BAGS,'clear_width_m':width,
             'clear_height_m':height,'cabin_start_m':cabin0,'cabin_end_m':cabin1,
             'luggage_end_m':bag1,'body_outer_diameter_m':outer_diameter,
             'forward_fuel_kg':fload,'aft_fuel_kg':fuel-fload,'tank_capacity_kg':cap,'fuel_loaded_kg':fuel}
    return items,fuel_items,package


def massprops(items):
    m=sum(p[1] for p in items)
    x,y,z=[sum(p[1]*p[i] for p in items)/m for i in (2,3,4)]
    inertia=[0.]*6
    for _,mi,xx,yy,zz in items:
        dx,dy,dz=xx-x,yy-y,zz-z
        for i,k in enumerate([dy*dy+dz*dz,dx*dx+dz*dz,dx*dx+dy*dy,dx*dy,dx*dz,dy*dz]):
            inertia[i]+=mi*k
    return (m,x,y,z,*inertia)


def mass_text(items,fuel,a):
    lines=['# task 005 provisional component point masses, kg and m; x aft, y right, z up.',
           'Lunit = 1.0 m','Munit = 1.0 kg','Tunit = 1.0 s',f'g = {G}',f"rho = {a['sea_density_kg_m3']}"]
    groups=collections.defaultdict(list)
    for p in items+fuel: groups[p[0],p[3]>0].append(p)
    for (name,_),group in groups.items():
        lines.append(rows([massprops(group)])+' ! '+name)
    return '\n'.join(lines)+'\n'


def flight_cases(model,items,tanks,a):
    surfaces,tr,_,S,mac,b,v=model
    fuel=sum(p[1] for p in tanks); dry=sum(p[1] for p in items); tow=dry+fuel
    end=a['reserve_fraction_loaded_fuel']*fuel
    start=fuel-a['phase_burn_fraction_mtow']*tow
    if start<=end: raise Rejected('phase fuel and reserve')
    mid=math.sqrt((dry+start)*(dry+end))-dry
    sea=a['sea_sound_m_s']; cs=a['cruise_sound_m_s']
    rho0=a['sea_density_kg_m3']; rhoc=a['cruise_density_kg_m3']; cruise=.83*cs
    # Attach a published-source atmosphere to every operating point.
    phases=[('liftoff',fuel,a['liftoff_m_s'],sea,rho0,1.,0.),
            ('initial_climb',.5*(fuel+start),a['climb_m_s'],sea,rho0,1.,a['climb_gradient']),
            ('cruise_start',start,cruise,cs,rhoc,1.,0.),
            ('cruise_mid',mid,cruise,cs,rhoc,1.,0.),
            ('cruise_end',end,cruise,cs,rhoc,1.,0.),
            ('maneuver',mid,cruise,cs,rhoc,a['turn_load_factor'],0.),
            ('approach',end,a['approach_m_s'],sea,rho0,1.,a['approach_gradient'])]
    wet=sum(surface_metrics(ss,n=='Rudder')[2]*(2 if n=='Rudder' else 4) for n,ss in surfaces.items())
    # Approximate body wetted area with a tapered fraction of its circumscribed cylinder.
    body_length=max(tr[n][0]+max(st.x+st.c for st in ss) for n,ss in surfaces.items())
    outer_diameter=math.hypot(a['body_clear_width_m'],a['body_clear_height_m'])+2*a['body_radial_allowance_m']
    wet+=math.pi*outer_diameter*body_length*a['body_wet_cylinder_fraction']
    csw=surfaces['Wing']
    segments=[]
    for s,e in zip(csw,csw[1:]):
        dy=e.y-s.y
        if dy<=abs(e.z-s.z): continue
        sweep=math.atan2(e.x+.25*e.c-s.x-.25*s.c,dy)
        segments.append((dy*(s.c+e.c)/S,math.cos(sweep)))
    cases=[]
    for name,remaining,speed,sound,rho,load,grad in phases:
        state=massprops(items+[(n,m*remaining/fuel,x,y,z) for n,m,x,y,z in tanks])
        qS=.5*rho*speed**2*S
        cl=state[0]*G*load/(qS*math.hypot(1,grad))
        mach=speed/sound
        cd0=wet*a['friction_form_coefficient']/S
        cd0+=sum(frac*a['wave_drag_gain']*max(0,mach*cos_sweep-a['wave_onset_normal_mach'])**2
                 for frac,cos_sweep in segments)
        available=(a['cruise_flow_lb_h']*.45359237*G/a['tsfc_weight_per_h']
                   if name.startswith('cruise') or name=='maneuver' else a['static_thrust_N'])
        cases.append(dict(name=name,mass_properties=state,speed_m_s=speed,rho_kg_m3=rho,
                          mach=mach,target_CL=cl,noninduced_CD=cd0,load=load,gradient=grad,
                          qS_N=qS,available_thrust_N=available,fuel_kg=remaining))
    return cases


def run_text(cases):
    out=[]
    for i,case in enumerate(cases,1):
        m,x,y,z,ixx,iyy,izz,ixy,ixz,iyz=case['mass_properties']
        cl=case['target_CL']
        out+=['',' ---------------------------------------------',f" Run case {i:2d}:  {case['name']}",'']
        conditions=[('alpha','CL',cl),('beta','beta',0),('pb/2V','pb/2V',0),
                    ('qc/2V','qc/2V',0),('rb/2V','rb/2V',0),('tailtrim','Cm pitchmom',0)]
        out += [f' {p:<12} ->  {q:<12} = {v: .10g}' for p,q,v in conditions]
        out+=['']
        fields=[('alpha',0),('beta',0),('pb/2V',0),('qc/2V',0),('rb/2V',0),('CL',cl),
                ('CDo',case['noninduced_CD']),('bank',0),('elevation',math.degrees(math.atan(case['gradient']))),
                ('heading',0),('Mach',case['mach']),('velocity',case['speed_m_s']),
                ('density',case['rho_kg_m3']),('grav.acc.',G),('turn_rad.',0),('load_fac.',case['load']),
                ('X_cg',x),('Y_cg',y),('Z_cg',z),('mass',m),('Ixx',ixx),('Iyy',iyy),('Izz',izz),
                ('Ixy',ixy),('Iyz',iyz),('Izx',ixz),('visc CL_a',0),('visc CL_u',0),
                ('visc CM_a',0),('visc CM_u',0)]
        out += [f' {n:<10}= {val: .11g}' for n,val in fields]
    return '\n'.join(out)+'\n'


class Rejected(Exception):
    """The candidate violates a screening constraint."""


class SolverError(Exception):
    """The solver failed to produce the requested numerical evidence."""


def extract(s,key):
    match=re.search(r'(?<!\w)'+re.escape(key)+r'\s*=\s*('+NUMBER+r')(?![\w.])',s)
    if not match: raise SolverError(f'Missing or non-finite AVL output {key}')
    val=float(match[1])
    if not math.isfinite(val): raise SolverError(f'Non-finite {key}')
    return val


def solve(folder,exe,cases,timeout):
    commands=['LOAD best.avl','MASS best.mass','CASE best.run','OPER']
    for i,c in enumerate(cases,1):
        commands += [str(i),'X','ST',f"c{i}.st",'FS',f"c{i}.fs"]
    commands+=['','QUIT','']
    cmd='\n'.join(commands)
    (folder/'check.in').write_text(cmd)
    with (folder/'solver.log').open('w') as stream:
        try:
            proc=subprocess.run([exe],input=cmd,text=True,stdout=stream,stderr=subprocess.STDOUT,
                                cwd=folder,timeout=timeout)
        except subprocess.TimeoutExpired as e: raise SolverError('AVL timeout') from e
    log=(folder/'solver.log').read_text(errors='replace')
    if proc.returncode or re.search(r'(?i)not converged|convergence failed|singular matrix|file.*not found|\*\* error',log):
        raise SolverError(f'AVL failure (status {proc.returncode}), inspect solver.log')
    for i,case in enumerate(cases,1):
        try:
            st=(folder/f'c{i}.st').read_text(); fs=(folder/f'c{i}.fs').read_text()
        except FileNotFoundError as e: raise SolverError(f'Missing {e.filename}') from e
        if f"Run case: {case['name']}" not in st:
            raise SolverError(f"Different AVL operating point for {case['name']}")
        d={k:extract(st,k) for k in ('CLtot','Cmtot','CDff','CLa','Cma','Cnb','Alpha','tailtrim','Mach','Xref','Zref','CDvis')}
        if (abs(d['Mach']-case['mach'])>.00052 or abs(d['CLtot']-case['target_CL'])>3e-5 or
            abs(d['Xref']-case['mass_properties'][1])>.001 or abs(d['Zref']-case['mass_properties'][3])>.001 or
            abs(d['Cmtot'])>3e-5 or abs(d['CDvis']-case['noninduced_CD'])>3e-5):
            raise SolverError('AVL case, lift, moment, reference or drag mismatch')
        strips=[]
        for line in fs.splitlines():
            tokens=line.split()
            if len(tokens)>=14 and tokens[0].isdigit():
                try: local=float(tokens[8])  # cl_norm in AVL 3.52 FS format
                except ValueError as e: raise SolverError('Unresolved strip loading') from e
                if not math.isfinite(local): raise SolverError('Nonfinite strip loading')
                strips.append(abs(local))
        if len(strips)!=int(extract(st,'# Strips')) or len(strips)==0:
            raise SolverError('Incomplete strip loads')
        d['max_abs_strip_cl']=max(strips)
        case.update(d)


def evaluate(g,lim,foils,a,exe,folder,timeout):
    model=planform(g,lim,foils)
    items,tanks,package=loading(model,a,foils)
    cases=flight_cases(model,items,tanks,a)
    for name,content in [('best.avl',geometry_text(model,lim,foils)),
                         ('best.mass',mass_text(items,tanks,a)),('best.run',run_text(cases))]:
        (folder/name).write_text(content)
    solve(folder,exe,cases,timeout)
    for c in cases:
        phase=c['name']
        if c['CDff']<=0 or c['CLa']<=0: raise Rejected('nonpositive induced drag or lift slope')
        c['static_margin_mac']=-c['Cma']/c['CLa']
        c['L_over_D']=c['CLtot']/(c['noninduced_CD']+c['CDff'])
        c['thrust_required_N']=c['qS_N']*(c['noninduced_CD']+c['CDff'])+(
            c['mass_properties'][0]*G*c['gradient']/math.hypot(1,c['gradient']))
        screens=[(abs(c['Alpha'])<=a['max_alpha_deg'],'angle'),
                 (abs(c['tailtrim'])<=a['max_tail_deg'],'pitch trim'),
                 (c['max_abs_strip_cl']<=a['max_strip_cl'],'strip lift'),
                 (c['static_margin_mac']>=a['min_static_margin_mac'],'static margin'),
                 (c['Cnb']>=a['min_cnb_per_rad'],'directional stability'),
                 (0<=c['thrust_required_N']<=c['available_thrust_N'],'thrust')]
        for ok,why in screens:
            if not ok: raise Rejected(phase+' '+why)
    # Simpson integration of V*(L/D)/c over log(m), three mass-specific AVL solutions.
    start,mid,end=cases[2:5]
    ld=(start['L_over_D']+4*mid['L_over_D']+end['L_over_D'])/6
    distance=start['speed_m_s']*3.6/a['tsfc_weight_per_h']*ld*math.log(
                  start['mass_properties'][0]/end['mass_properties'][0])
    if not math.isfinite(distance) or distance<=0: raise Rejected('range')
    ss,tr,angles,area,mac,span,v=model
    return dict(range_km=distance,packaging=package,cases=cases,genes=g,assumptions=a,
                area_m2=area,mac_m=mac,span_m=span,translations_m=tr,angles_deg=angles,
                surfaces={n:[dataclasses.asdict(s) for s in st] for n,st in ss.items()})

def validate_assumptions(a):
    for k,val in a.items():
        if isinstance(val,bool) or not isinstance(val,(float,int)) or not math.isfinite(val):
            raise ValueError(f'Expected finite numeric assumption {k}')
        if k not in ('approach_gradient',) and val<=0: raise ValueError(f'Expected positive {k}')
    for k in ('body_wet_cylinder_fraction','phase_burn_fraction_mtow','reserve_fraction_loaded_fuel','tank_fraction_gross_wing'):
        if a[k]>=1: raise ValueError(f'Expected {k} below 1')
    if a['approach_gradient']>0: raise ValueError('Expected descent on approach')


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--limits',type=Path,default=Path('tasks/005_limits.avl'))
    parser.add_argument('--avl',default=os.environ.get('AVL_BIN') or shutil.which('avl') or 'avl',
                        help='path to the AVL binary (or set AVL_BIN)')
    parser.add_argument('--out',type=Path,required=True,help='new output directory')
    parser.add_argument('--trials',type=int,default=96)
    parser.add_argument('--seed',type=int,default=5)
    parser.add_argument('--timeout',type=float,default=30.,help='seconds per AVL invocation')
    parser.add_argument('--assumptions',type=Path,help='JSON object overriding DEFAULTS')
    parser.add_argument('--foil',type=Path,action='append',default=[],help='add Selig ordered coordinates to wing library; repeatable')
    args=parser.parse_args()
    if args.trials<1 or args.timeout<=0 or not math.isfinite(args.timeout):
        parser.error('Trials and timeout must be positive')
    if args.out.exists(): parser.error('Output directory already exists. Choose a new path.')
    exe=shutil.which(args.avl)
    if not exe: parser.error(f'Cannot execute AVL: {args.avl}. Supply --avl /path/to/avl.')
    exe=str(Path(exe).resolve())
    lim=read_limits(args.limits); foils=airfoils(args.foil); a=DEFAULTS.copy()
    if args.assumptions:
        overrides=json.loads(args.assumptions.read_text())
        if not isinstance(overrides,dict) or set(overrides)-a.keys(): raise ValueError('Unknown assumption key or non-object')
        a.update(overrides)
    validate_assumptions(a)
    out=args.out.resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    rng=random.Random(args.seed); elite=[]; reasons=collections.Counter(); solved=0; best=None; history=[]
    # Publish only a complete winner or an explicit no-candidate report to a new directory.
    with tempfile.TemporaryDirectory(prefix='.gb2ap-',dir=out.parent) as tmp:
        tmp=Path(tmp); package=tmp/'result'; package.mkdir()
        for trial in range(1,args.trials+1):
            if trial==1:
                g={k:.5 for k in GENES}
            elif elite and trial%4!=0:
                parent=rng.choice(elite)[1]; g=parent.copy()
                for key in g:
                    if rng.random()<.30:
                        g[key]=max(0.,min(1.,g[key]+rng.gauss(0.,.20)))
            else: g={k:rng.random() for k in GENES}
            with tempfile.TemporaryDirectory(dir=tmp) as cand:
                folder=Path(cand)
                try: result=evaluate(g,lim,foils,a,exe,folder,args.timeout)
                except (Rejected,SolverError) as e:
                    reason=str(e)
                    if isinstance(e,SolverError):
                        reason='solver: '+reason
                        # Preserve the first identifiable failure for diagnosis.
                        error=package/'first_solver_failure'
                        if not error.exists(): shutil.copytree(folder,error)
                    else: solved+=int((folder/'solver.log').exists())
                    reasons[reason]+=1; history.append([trial,None,reason]); continue
                solved+=1; score=result['range_km']; history.append([trial,score,'passed'])
                elite.append((score,g)); elite.sort(key=lambda t:-t[0]); elite=elite[:8]
                if best is None or score>best['range_km']:
                    best=result; best['trial']=trial
                    dst=tmp/'incumbent'
                    if dst.exists(): shutil.rmtree(dst)  # private tempdir owned by this invocation
                    shutil.copytree(folder,dst)
        summary=dict(status='provisional_best_sampled' if best else 'no_feasible_candidate',
                     trials=args.trials,seed=args.seed,solver_completed=solved,
                     feasible=sum(score is not None for _,score,_ in history),rejections=dict(reasons),
                     source_sha256={'limits':digest(args.limits),'script':digest(Path(__file__)),
                                    'avl':digest(Path(exe)),**{str(f):digest(f) for f in args.foil}},
                     assumptions=a,search_history=history)
        if best:
            for file in (tmp/'incumbent').iterdir(): shutil.copy2(file,package/file.name)
            summary['best']=best
            summary['package_sha256']={f.name:digest(f) for f in package.iterdir() if f.is_file()}
        (package/'report.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
        # mkdir provides exclusive ownership of the published path, even for concurrent runs.
        out.mkdir()
        try:
            for file in package.iterdir(): file.rename(out/file.name)
        except BaseException:
            shutil.rmtree(out)
            raise
    print(f"{summary['status']}: {summary['feasible']} / {args.trials} passed; {out}")
    if not best: return 2
    print(f"Best sampled provisional still-air range: {best['range_km']:.1f} km (trial {best['trial']})")
    return 0


if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError) as exc: sys.exit(f'Input or execution error: {exc}')
