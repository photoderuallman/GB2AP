"""Supervise the complete numerical worker, including native Gmsh allocations."""
import ctypes
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

GIB=1<<30
POLL_SECONDS=.1
if sys.platform=="darwin":
    _lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
    _lib.proc_pid_rusage.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
    _lib.proc_pid_rusage.restype=ctypes.c_int


def physical_bytes():
    if sys.platform=="darwin":
        return int(subprocess.check_output(["/usr/sbin/sysctl","-n","hw.memsize"],text=True))
    if sys.platform.startswith("linux"):
        ram=os.sysconf("SC_PAGE_SIZE")*os.sysconf("SC_PHYS_PAGES")
        limit=Path("/sys/fs/cgroup/memory.max")
        if limit.exists() and (value:=limit.read_text().strip()).isdigit():
            return min(ram,int(value))
        return ram
    raise ValueError("the worker memory monitor supports macOS and Linux")


def footprint(pid):
    if sys.platform=="darwin":
        # Darwin SDK sys/resource.h, rusage_info_v0: 16-byte UUID followed
        # by uint64 words. ri_phys_footprint is word 9 (offset 72 bytes).
        words=(ctypes.c_uint64*12)()
        if _lib.proc_pid_rusage(pid,0,ctypes.byref(words))!=0:
            raise OSError(ctypes.get_errno(),"cannot measure process physical footprint")
        return int(words[9])
    stats={}
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith(("VmRSS:","VmSwap:")):
            key,size,*_=line.split()
            stats[key]=int(size)*1024
    if "VmRSS:" not in stats:
        raise OSError("no process RSS measurement")
    return sum(stats.values())


def require_allocation(bytes_needed,label):
    """Reject known large buffers before allocating them in the worker."""
    raw=os.environ.get("_GB2AP_WORKER_MEMORY_BYTES")
    if raw is not None:
        current=footprint(os.getpid())+footprint(os.getppid())
        if current+int(bytes_needed)>int(raw):
            raise MemoryError(f"{label} would require {int(bytes_needed)} additional bytes; current combined footprint {current} bytes")


def critical_host_pressure():
    if sys.platform!="darwin":
        return False
    value=ctypes.c_int()
    length=ctypes.c_size_t(ctypes.sizeof(value))
    sysctl=ctypes.CDLL(None).sysctlbyname
    ok=sysctl(b"kern.memorystatus_vm_pressure_level",ctypes.byref(value),ctypes.byref(length),None,0)==0
    return ok and bool(value.value & 4)


def transact(scratch,files):
    installed=[]
    try:
        for path in files:
            os.link(scratch/path.name,path)
            installed.append(path)
    except BaseException:
        for path in installed:
            path.unlink()
        raise


def supervise(script,args,scratch):
    ram=physical_bytes()
    limit=ram*2//3
    if args.memory_gib is not None:
        if not math.isfinite(args.memory_gib) or args.memory_gib<=0:
            raise ValueError("--memory-gib must be finite and positive")
        limit=min(limit,int(args.memory_gib*GIB))
    own=footprint(os.getpid())
    print(f"[mesh] memory budget {limit/GIB:.2f} GiB of {ram/GIB:.2f} GiB physical; monitoring combined worker and supervisor",file=sys.stderr,flush=True)
    # The supervisor owns the scratch and final hard links. The worker can
    # never partially publish a mesh while the guard is stopping it.
    code=("import sys; sys.path.insert(0,sys.argv.pop(1)); "
          "from pathlib import Path; tmp=Path(sys.argv.pop(1)); "
          "import avl_to_su2 as m; sys.exit(m.worker(tmp))")
    cmd=[sys.executable,"-c",code,str(script.parent.resolve()),str(scratch.resolve()),*sys.argv[1:]]
    env=dict(os.environ,_GB2AP_WORKER_MEMORY_BYTES=str(limit))
    for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
        env[name]="1"
    output=scratch/"stdout"
    peak=own
    peak_phase=last_phase="Startup"
    reason=None
    with output.open("wb") as stream:
        proc=subprocess.Popen(cmd,stdout=stream,env=env)
        try:
            while proc.poll() is None:
                phase=scratch/"phase"
                if phase.exists():
                    last_phase=phase.read_text()
                try:
                    current=footprint(proc.pid)+footprint(os.getpid())
                except OSError:
                    if proc.poll() is not None:
                        break
                    reason="process memory accounting unavailable"
                    break
                if current>=peak:
                    peak,peak_phase=current,last_phase
                if critical_host_pressure():
                    reason="macOS reported critical system memory pressure"
                    break
                if current>=limit:
                    reason="worker reached the machine-derived memory budget"
                    break
                time.sleep(POLL_SECONDS)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    meta=dict(available_physical_bytes=ram,budget_bytes=limit,
              sampled_peak_bytes=peak,sampling_interval_s=POLL_SECONDS,
              peak_phase=peak_phase,last_phase=last_phase,
              accounting="Darwin physical footprint" if sys.platform=="darwin" else "Linux RSS + swap")
    print(f"[mesh] sampled peak {peak/GIB:.3f} GiB during {peak_phase}",file=sys.stderr,flush=True)
    if (scratch/"memory-error").is_file():
        reason=(scratch/"memory-error").read_text()
    if proc.returncode<0 and not reason:
        reason=f"worker terminated by signal {-proc.returncode}; cause unknown"
    if reason:
        from mesh_schema import NAMES,result
        report={"status":"UNVERIFIED","solver_executed":False,"errors":[reason],"memory":meta,
                "quality":{name:result(None,None,None,"audit did not complete") for name in NAMES}}
        if args.output or not args.validate_only:
            out=args.output or args.input.with_suffix(".su2")
            target=out.with_suffix(".mesh.json")
            (scratch/target.name).write_text(json.dumps(report,indent=2)+"\n")
            transact(scratch,[target])
            print(json.dumps({"status":"UNVERIFIED","report":str(target),"reason":reason,"memory":meta}))
        else:
            print(json.dumps(report,indent=2))
        return 2
    if proc.returncode not in (0,2):
        return proc.returncode
    publication=scratch/"publish.json"
    if publication.exists():
        files=list(map(Path,json.loads(publication.read_text())))
        for target in files:
            if target.name.endswith(".mesh.json"):
                staged=scratch/target.name
                report=json.loads(staged.read_text())
                report["memory"]=meta
                staged.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        transact(scratch,files)
        sys.stdout.write(output.read_text())
    elif args.validate_only and not args.output:
        report=json.loads(output.read_text())
        report["memory"]=meta
        print(json.dumps(report,indent=2,allow_nan=False))
    else:
        raise ValueError("worker exited without a publication record")
    return proc.returncode
