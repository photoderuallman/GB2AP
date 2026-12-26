"""Validate the mesh family and converged solutions used for a two-grid comparison."""
import csv
import json
import math
from collections import deque
from pathlib import Path

import numpy as np
from mesh_quality import result
from su2_mesh import read, validate_arrays


def _case_options(text):
    options = {}
    for line in text.splitlines():
        clean = line.partition("%")[0].strip()
        if clean:
            name, sep, value = clean.partition("=")
            name = name.strip().upper()
            if not sep or name in options:
                raise ValueError("malformed or duplicate solver configuration option")
            options[name] = "".join(value.split())
    return options


def _run_config(path, reference_text, mesh_name):
    """Compare actual run inputs, allowing only run length and output changes."""
    actual = _case_options(path.read_text())
    reference = _case_options(reference_text)
    if Path(actual.get("MESH_FILENAME", "")).name != mesh_name:
        raise ValueError("run configuration names another mesh")
    output_only = {
        "MESH_FILENAME","ITER","HISTORY_OUTPUT","SCREEN_OUTPUT","VOLUME_OUTPUT",
        "OUTPUT_FILES","OUTPUT_WRT_FREQ","HISTORY_WRT_FREQ_INNER","SCREEN_WRT_FREQ_INNER",
        "CONV_FILENAME","WRT_FORCES_BREAKDOWN","BREAKDOWN_FILENAME","SOLUTION_FILENAME",
        "RESTART_FILENAME","VOLUME_FILENAME","SURFACE_FILENAME",
    }
    # Keep every physical, discretization and reference parameter, as well as
    # restart behavior. Unrecognized configuration differences fail closed.
    if {k:v for k,v in actual.items() if k not in output_only} != {
            k:v for k,v in reference.items() if k not in output_only}:
        raise ValueError("run configuration physics or numerical setup differs from the declared case")


def _history(path):
    # Operational screening policy. Reserve at most a tenth of each grid
    # tolerance for iterative force variation. RMS density is SU2 log10 RMS.
    window = 500
    tail = deque(maxlen=window)
    previous = None
    initial_residual = None
    with path.open() as stream:
        rows = csv.reader(stream, skipinitialspace=True)
        headers = [field.strip() for field in next(rows, [])]
        fields = ["Inner_Iter","CL","CD","rms[Rho]","CMy"]
        if any(headers.count(name) != 1 for name in fields):
            raise ValueError("history needs unique Inner_Iter, CL, CD and rms[Rho] columns")
        indices = [headers.index(k) for k in fields]
        for row in rows:
            step, lift, drag, residual, pitch = (float(row[i]) for i in indices)
            if not all(map(math.isfinite, (step,lift,drag,residual,pitch))) or not step.is_integer():
                raise ValueError("invalid iteration, force or residual in history")
            if previous is not None and step != previous+1:
                raise ValueError("expected strictly increasing steady inner iterations")
            if previous is None:
                initial_residual = residual
            previous = step
            tail.append((step,lift,drag,residual,pitch))
    if len(tail) < window or initial_residual is None:
        raise ValueError(f"insufficient history: need {window} terminal samples")
    values = np.asarray(tail)
    coefficient = values[-1,1:3]
    if np.any(coefficient == 0):
        raise ValueError("relative force differences are undefined at zero coefficient")
    spread = 100*np.ptp(values[:,1:3], axis=0)/np.abs(coefficient)
    drop = float(initial_residual - values[:,3].max())
    if drop < 4 or max(spread) >= .1 or abs(values[-1,4]) == 0 or 100*np.ptp(values[:,4])/abs(values[-1,4]) >= .1:
        raise ValueError("terminal forces or residuals fail the declared iterative convergence checks")
    return {"CL":float(coefficient[0]),"CD":float(coefficient[1]),
            "terminal_samples":window,"first_terminal_iteration":int(values[0,0]),
            "last_iteration":int(values[-1,0]),"terminal_CL_range_percent":float(spread[0]),
            "terminal_CD_range_percent":float(spread[1]),"log10_density_residual_drop":drop}


def _mesh_scales(arrays):
    p,t,w,groups = arrays
    areas = {}
    bounds = {}
    for name, faces in groups.items():
        a,b,c = np.moveaxis(p[faces],1,0)
        areas[name] = float(.5*np.linalg.norm(np.cross(b-a,c-a),axis=1).sum())
        coords = p[np.unique(faces)]
        bounds[name] = np.stack((coords.min(axis=0),coords.max(axis=0)))
    return areas,bounds


def _refinement(medium,fine,chord):
    # validate_arrays checks connectivity, shell closure, volumes and Jacobians
    # on the complete native medium mesh. The fine mesh already passed it.
    mt = validate_arrays(*medium)
    fm,mm = fine[3],medium[3]
    if set(mm) != set(fm):
        raise ValueError("medium/fine boundary markers differ")
    ma,mb = _mesh_scales(medium)
    fa,fb = _mesh_scales(fine)
    if not np.allclose(mb["farfield"],fb["farfield"],rtol=0,atol=1.e-8*chord):
        raise ValueError("medium/fine outer domains differ")
    direction = {}
    for name in sorted(fm):
        if name == "farfield":
            continue
        if np.max(np.abs(mb[name]-fb[name])) > .01*chord:
            raise ValueError(f"geometry bounds differ at {name}")
        # A smaller characteristic length on every skin is a measurable part
        # of systematic refinement; compare areas to guard against lost skin.
        if abs(ma[name]/fa[name]-1) > .02:
            raise ValueError(f"wall area differs by more than 2% at {name}")
        ratio = math.sqrt((ma[name]/len(mm[name]))/(fa[name]/len(fm[name])))
        if ratio <= 1:
            raise ValueError(f"no tangential mesh refinement at {name}")
        direction[name] = ratio
    if len(fine[1]) <= len(medium[1]) or len(fine[2]) <= len(medium[2]):
        raise ValueError("both tetrahedral core and prism region must be refined")
    return {"medium_cells":len(medium[1])+len(medium[2]),"fine_cells":len(fine[1])+len(fine[2]),
            "medium_topology":mt["status"],"wall_spacing_ratios_medium_over_fine":direction}


def compare(ref,artifact,mesh_hash,geometry_id,case_hash,fine_arrays,case_text,fine_name,chord):
    if fine_arrays is None or case_text is None or fine_name is None or not chord or chord <= 0:
        raise ValueError("mesh-independence evidence requires the audited fine mesh and run case")
    if not isinstance(ref,dict) or ref.get("converged_same_case") is not True:
        raise ValueError("missing reviewed same-case declaration")
    medium_path = artifact(ref["medium_mesh"])
    medium_hash = ref["medium_mesh"]["sha256"]
    if medium_hash == mesh_hash:
        raise ValueError("identical medium and fine mesh")
    medium = read(medium_path)
    scales = _refinement(medium,fine_arrays,chord)
    del medium
    # A companion run record binds every raw artifact to its role. Matching a
    # filename or scalar coefficient alone cannot establish that association.
    record = json.loads(artifact(ref["refinement_and_convergence_record"]).read_text())
    if not isinstance(record,dict) or record.get("schema") != "gb2ap-grid-pair-v1":
        raise ValueError("missing structured grid-pair record")
    for field in ("reviewer","refinement_method"):
        if not isinstance(record.get(field),str) or not record[field].strip():
            raise ValueError(f"missing reviewed grid-pair field {field}")
    if record.get("geometry_id") != geometry_id or record.get("case_sha256") != case_hash:
        raise ValueError("grid-pair record geometry or case differs")
    if ref["medium_history"]["sha256"] == ref["fine_history"]["sha256"]:
        raise ValueError("identical medium and fine history artifacts")
    histories = {}
    for role, expected_mesh, name in (("medium",medium_hash,medium_path.name),("fine",mesh_hash,fine_name)):
        run = record[role]
        if not isinstance(run,dict):
            raise ValueError(f"{role} requires a structured run record")
        hist = ref[role+"_history"]
        cfg = ref[role+"_config"]
        if (run.get("mesh_sha256"),run.get("history_sha256"),run.get("config_sha256")) != (
                expected_mesh,hist["sha256"],cfg["sha256"]):
            raise ValueError(f"{role} mesh, history or configuration digest is unbound or mismatched")
        _run_config(artifact(cfg),case_text,name)
        histories[role] = _history(artifact(hist))
    fine,medium = histories["fine"],histories["medium"]
    dl,dd = (100*abs((fine[k]-medium[k])/fine[k]) for k in ("CL","CD"))
    counts = abs(fine["CD"]-medium["CD"])*10000
    limit = ref.get("drag_count_limit",2.)
    if limit is not None and (isinstance(limit,bool) or not math.isfinite(limit) or not 2<=limit<=3):
        raise ValueError("invalid drag-count limit")
    passed = dl<1 and counts<(limit or 2.)
    return result({"delta_CL":dl,"delta_CD":dd},passed,"%","medium-to-fine absolute change relative to fine; CL <1%, absolute drag change below selected count limit",
                  delta_drag_counts=counts,drag_count_limit=limit,convergence=histories,refinement=scales,
                  comparison_record=ref["refinement_and_convergence_record"]["sha256"])
