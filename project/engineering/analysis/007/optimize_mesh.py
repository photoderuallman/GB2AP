#!/usr/bin/env python3
"""Take a bounded continuous adjoint shape step from an external SU2 flow solution."""
import argparse
import csv
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile


def fail(message):
    raise ValueError(message)


def config(path):
    options = {}
    for number, line in enumerate(path.read_text().splitlines(), 1):
        content = line.partition("%")[0].strip()
        if not content:
            continue
        key, sep, value = content.partition("=")
        key = key.strip().upper()
        if not sep or not value.strip() or key in options:
            fail(f"{path}:{number}: expected one unique KEY=VALUE on each line")
        options[key] = value.strip()
    return options


def tokens(value):
    return [s for s in re.split(r"[,()\s]+", value) if s]


def mesh_header(file, key):
    for line in file:
        name, _, value = line.partition("=")
        if name.strip() == key:
            return int(value.split()[0])
    fail(f"Missing mesh header {key}")


def check_deformed(original, trial):
    with original.open() as old, trial.open() as new:
        dim = mesh_header(old, "NDIME")
        count = mesh_header(old, "NPOIN")
        if mesh_header(new, "NDIME") != dim or mesh_header(new, "NPOIN") != count:
            fail("Deformed mesh has a different dimension or point count")
        moved = False
        for _ in range(count):
            a = list(map(float, old.readline().split()[:dim]))
            b = list(map(float, new.readline().split()[:dim]))
            if len(b) != dim or not all(map(math.isfinite, b)):
                fail("Invalid coordinates in deformed mesh")
            moved |= any(not math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-14)
                         for x, y in zip(a, b))
        if not moved:
            fail("Mesh coordinates did not change above roundoff")


def check_restart(mesh, sol):
    with mesh.open() as m, sol.open("rb") as f:
        dim = mesh_header(m, "NDIME")
        count = mesh_header(m, "NPOIN")
        magic, nf, points, _, _ = struct.unpack("=5i", f.read(20))
        if dim not in (2, 3) or magic != 535532 or not dim < nf < 1024 or points != count:
            fail("Expected a matching native binary SU2 restart and a single-zone ASCII mesh")
        names = [f.read(33).split(b"\0")[0].decode("ascii") for _ in range(nf)]
        if names[:dim] != list("xyz"[:dim]) or "Density" not in names:
            fail("Restart must contain coordinates and the compressible direct flow state")
        record = struct.Struct(f"={nf}d")
        for i in range(count):
            coords = list(map(float, m.readline().split()[:dim]))
            row = record.unpack(f.read(record.size))
            if len(coords) != dim or not all(math.isfinite(x) for x in row) or any(
                not math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12)
                for x, y in zip(coords, row)
            ):
                fail(f"Invalid flow state or restart coordinate mismatch at point {i}")


def last_history(path):
    row = None
    with path.open(newline="") as stream:
        for record in csv.DictReader(stream, skipinitialspace=True):
            row = record
    if not row:
        fail(f"Missing history rows in {path}")
    return {k.strip().strip('"'): float(v) for k, v in row.items()}


def density_check(row, threshold):
    rms = row.get("rms[Rho]", math.nan)
    if not math.isfinite(rms) or rms > threshold:
        fail(f"Flow history rms[Rho]={rms} exceeds the requested log10 residual limit {threshold}")


def progress(done, total, stage):
    width = 24
    n = width * done // total
    print(f"[{'#' * n}{'.' * (width-n)}] {done}/{total}  {stage}", file=sys.stderr, flush=True)


def run(binary, options, wd, stage):
    cfg = wd / "case.cfg"
    cfg.write_text("".join(f"{k}= {v}\n" for k, v in options.items()))
    log = wd / "solver.log"
    with log.open("w") as stream:
        status = subprocess.run([binary, cfg.name], cwd=wd, stdout=stream, stderr=subprocess.STDOUT)
    content = log.read_text(errors="replace")
    if status.returncode or "Exit Success" not in content:
        fail(f"{stage} failed (exit {status.returncode})\n{content[-3000:]}")
    return content


def update(args):
    opts = config(args.config)
    if opts.get("SOLVER") not in {"EULER", "NAVIER_STOKES", "RANS"} or opts.get("TIME_DOMAIN", "NO") != "NO":
        fail("Supported cases are steady, single-zone, compressible EULER, NAVIER_STOKES or RANS")
    if opts.get("FIXED_CL_MODE", "NO") != "NO" or opts.get("GRID_MOVEMENT", "NONE") != "NONE":
        fail("This fixed-condition optimizer requires a stationary mesh and fixed angle of attack")
    if args.design:
        design = config(args.design)
        if any(not k.startswith(("DV_", "FFD_", "DEFORM_")) for k in design):
            fail("Design overlay accepts only DV_, FFD_ and DEFORM_ options")
        opts.update(design)
    kinds = tokens(opts.get("DV_KIND", ""))
    markers = tokens(opts.get("DV_MARKER", ""))
    if not kinds or not markers or "DV_PARAM" not in opts:
        fail("Supply DV_KIND, DV_MARKER and DV_PARAM through --design or the case config")
    allowed = {"HICKS_HENNE", "FFD_CONTROL_POINT", "FFD_CONTROL_POINT_2D", "FFD_CAMBER",
               "FFD_THICKNESS", "ROTATION", "TRANSLATION", "FFD_TWIST"}
    if set(kinds) - allowed:
        fail(f"Unsupported design variables: {set(kinds) - allowed}")
    if len(args.step) != len(kinds) or any(not math.isfinite(r) or r <= 0 for r in args.step):
        fail("Give one positive finite --step bound per scalar design variable, in native DV units")
    if args.cycles < 0 or args.adj_iter < 1 or not all(map(math.isfinite, (args.adj_residual, args.flow_residual))):
        fail("Invalid cycle count, iteration limit or residual tolerance")
    output = args.output.absolute()
    if output.suffix.lower() != ".su2" or os.path.lexists(output) or not output.parent.is_dir():
        fail("Output must be a new .su2 file in an existing directory")
    obj = args.objective
    objectives = {"DRAG": "CD", "LIFT": "CL", "MOMENT_Y": "CMy"}
    row = last_history(args.history)
    density_check(row, args.flow_residual)
    if args.cycles and (objectives[obj] not in row or not math.isfinite(row[objectives[obj]])):
        fail(f"Verified mode requires {objectives[obj]} in the baseline history")
    check_restart(args.mesh, args.restart)
    executables = {}
    for name in ("SU2_CFD", "SU2_DOT", "SU2_DEF"):
        binary = shutil.which(name, path=str(args.su2_bin) if args.su2_bin else None)
        if not binary:
            fail(f"Cannot find {name}; pass --su2-bin or set SU2_RUN/PATH")
        executables[name] = str(Path(binary).resolve())
    if "MARKER_MONITORING" not in opts:
        fail("Set MARKER_MONITORING to the objective integration surfaces")
    # All SU2-managed filenames are local to the private working directory.
    local_files = set("""MESH_FILENAME MESH_OUT_FILENAME SOLUTION_FILENAME SOLUTION_ADJ_FILENAME
        RESTART_FILENAME RESTART_ADJ_FILENAME VOLUME_FILENAME VOLUME_ADJ_FILENAME SURFACE_FILENAME
        SURFACE_ADJ_FILENAME GRAD_OBJFUNC_FILENAME CONV_FILENAME BREAKDOWN_FILENAME""".split())
    for key in list(opts):
        if ("FILENAME" in key or "FILE_NAME" in key or key == "CONFIG_LIST") and key not in local_files:
            fail(f"Standalone case required: unsupported auxiliary file option {key}")
        if key in local_files or key.startswith("OPT_") or key == "DEFINITION_DV":
            del opts[key]
    opts.update(MESH_FORMAT="SU2", MESH_FILENAME="current.su2", MESH_OUT_FILENAME="trial.su2",
                SOLUTION_FILENAME="flow", SURFACE_ADJ_FILENAME="sens", GRAD_OBJFUNC_FILENAME="gradient",
                MARKER_PLOTTING=", ".join(markers), MARKER_DESIGNING=", ".join(markers),
                WRT_FORCES_BREAKDOWN="NO", TABULAR_FORMAT="CSV", READ_BINARY_RESTART="YES",
                WRT_RESTART_OVERWRITE="YES", OUTPUT_PRECISION="15", OBJECTIVE_FUNCTION=obj,
                DEFORM_CONSOLE_OUTPUT="YES", HISTORY_OUTPUT="(ITER, RMS_RES, AERO_COEFF)",
                RESTART_FILENAME="updated", CONV_FILENAME="history")
    sign = -1 if args.maximize else 1
    best = sign * row.get(objectives[obj], 0)
    cycles = args.cycles or 1
    stages = 4 if args.cycles else 3
    with tempfile.TemporaryDirectory(prefix=".adjoint-", dir=output.parent) as temp:
        wd = Path(temp)
        mesh, flow, trial = wd/"current.su2", wd/"flow.dat", wd/"trial.su2"
        mesh.symlink_to(args.mesh.resolve())
        flow.symlink_to(args.restart.resolve())
        accepted = 0
        for cycle in range(cycles):
            start = cycle * stages
            for name in ("sens.csv", "gradient", "trial.su2", "history.csv"):
                (wd/name).unlink(missing_ok=True)
            progress(start, cycles * stages, "Continuous adjoint on current flow")
            adj = dict(opts, MATH_PROBLEM="CONTINUOUS_ADJOINT", RESTART_SOL="NO",
                       ITER=str(args.adj_iter), HISTORY_WRT_FREQ_INNER="1", CONV_FIELD="RMS_ADJ_DENSITY",
                       CONV_RESIDUAL_MINVAL=str(args.adj_residual), OUTPUT_FILES="(SURFACE_CSV)",
                       VOLUME_OUTPUT="(COORDINATES, SOLUTION, SENSITIVITY)",
                       SCREEN_OUTPUT="(INNER_ITER, RMS_ADJ_DENSITY)", DV_VALUE=", ".join("0.001" for _ in kinds))
            # SU2 8.6 has no usable implicit default for adjoint convection.
            adj.setdefault("CONV_NUM_METHOD_ADJFLOW", "JST")
            if "CFL_NUMBER" in opts and "CFL_REDUCTION_ADJFLOW" not in opts:
                direct_cfl = float(opts["CFL_NUMBER"])
                if not math.isfinite(direct_cfl) or direct_cfl <= 0:
                    fail("CFL_NUMBER must be finite and positive")
                # Cap the initial adjoint CFL at the installed QuickStart value.
                adj["CFL_REDUCTION_ADJFLOW"] = str(min(0.8, 10.0 / direct_cfl))
            log = run(executables["SU2_CFD"], adj, wd, "Continuous adjoint")
            if "All convergence criteria satisfied." not in log or not (last_history(wd/"history.csv").get("rms[A_Rho]", math.inf) <= args.adj_residual):
                fail("Continuous adjoint exhausted its budget before meeting RMS_ADJ_DENSITY")
            if not (wd/"sens.csv").is_file():
                fail("Missing SU2 surface sensitivity output")
            progress(start+1, cycles*stages, "Projecting surface sensitivity onto design variables")
            run(executables["SU2_DOT"], adj, wd, "Gradient projection")
            grad = list(map(float, (wd/"gradient").read_text().splitlines()[1:]))
            if len(grad) != len(kinds) or not all(map(math.isfinite, grad)):
                fail("Expected one finite gradient per scalar design variable")
            scaled = [g*r for g, r in zip(grad, args.step)]
            norm = math.hypot(*scaled)
            if not math.isfinite(norm) or norm == 0:
                if accepted and norm == 0:
                    break
                fail("No finite nonzero descent direction in specified design variables")
            delta = [-sign*r*(v/norm) for r, v in zip(args.step, scaled)]
            progress(start+2, cycles*stages, "Deforming surface and volume mesh")
            deformation = dict(opts, MATH_PROBLEM="DIRECT", DV_VALUE=", ".join(map(str, delta)))
            log = run(executables["SU2_DEF"], deformation, wd, "Mesh deformation")
            minima = re.findall(r"Min\. (?:volume|area): ([+\-\d.eE]+)", log)
            if not minima or any(not float(x.rstrip(".")) > 0 for x in minima) or re.search(r"[1-9]\d* elements with negative volume", log):
                fail("SU2_DEF did not report a positive minimum cell volume/area")
            if not trial.is_file() or trial.stat().st_size == 0:
                fail("SU2_DEF produced no mesh")
            check_deformed(mesh, trial)
            if not args.cycles:
                result = trial
                break
            progress(start+3, cycles*stages, "Checking trial objective with warm-started direct CFD")
            direct = dict(opts, MESH_FILENAME=trial.name, RESTART_SOL="YES", MATH_PROBLEM="DIRECT",
                          CONV_FIELD="RMS_DENSITY", CONV_RESIDUAL_MINVAL=str(args.flow_residual),
                          OUTPUT_FILES="(RESTART)", SCREEN_OUTPUT="(INNER_ITER, RMS_DENSITY, DRAG)")
            (wd/"history.csv").unlink(missing_ok=True)
            run(executables["SU2_CFD"], direct, wd, "Warm-started trial flow")
            row = last_history(wd/"history.csv")
            density_check(row, args.flow_residual)
            score = sign*row[objectives[obj]]
            print(f"{obj}: {sign*best:.10g} -> {sign*score:.10g}", file=sys.stderr)
            if not math.isfinite(score) or score >= best:
                if not accepted:
                    fail("Trial failed to improve the objective; reduce the step bounds")
                break
            best = score
            trial.replace(mesh)
            (wd/"updated.dat").replace(flow)
            accepted += 1
        if args.cycles:
            result = mesh
        os.link(result, output)
        progress(cycles*stages, cycles*stages, "Published verified mesh" if args.cycles else "Published first-order candidate; external CFD needed to verify")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "mesh", "restart", "history", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--design", type=Path, help="SU2 design-variable and deformation settings")
    parser.add_argument("--step", type=float, nargs="+", required=True, help="Per-variable maximum increments in SU2 native design units")
    parser.add_argument("--objective", choices=["DRAG","LIFT","MOMENT_Y"], default="DRAG")
    parser.add_argument("--maximize", action="store_true")
    parser.add_argument("--cycles", type=int, default=0, help="Opt into warm-started direct verification for up to N shape updates")
    parser.add_argument("--adj-iter", type=int, default=3000)
    parser.add_argument("--adj-residual", type=float, default=-8, help="Log10 adjoint density residual threshold")
    parser.add_argument("--flow-residual", type=float, default=-8, help="Log10 baseline/trial density residual threshold")
    parser.add_argument("--su2-bin", type=Path, default=os.getenv("SU2_RUN"))
    try:
        update(parser.parse_args())
    except (ValueError, KeyError, OSError, struct.error) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
