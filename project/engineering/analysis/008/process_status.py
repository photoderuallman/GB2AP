"""Human-readable status on stderr; stdout remains machine-readable JSON."""
from contextlib import contextmanager
import sys
import threading
import time


def status(message):
    print(f"[mesh] {message}",file=sys.stderr,flush=True)


@contextmanager
def phase(label):
    """Report elapsed work indefinitely, without a time or memory ceiling."""
    if _work_directory is not None:
        pending=_work_directory/"phase.next"
        pending.write_text(label)
        pending.replace(_work_directory/"phase")
    started=time.monotonic()
    finished=threading.Event()
    status(f"{label}: started")
    def heartbeat():
        while not finished.wait(10):
            status(f"{label}: running ({time.monotonic()-started:.1f} s elapsed)")
    thread=threading.Thread(target=heartbeat,daemon=True)
    thread.start()
    try:
        yield
    except BaseException:
        status(f"{label}: interrupted or failed ({time.monotonic()-started:.1f} s elapsed)")
        raise
    else:
        status(f"{label}: finished ({time.monotonic()-started:.1f} s elapsed)")
    finally:
        finished.set()
        thread.join()


def progress(label,completed,total):
    """Show a count-based bar; it is not an estimate of overall runtime."""
    width=24
    filled=width*completed//total
    bar="#"*filled+"-"*(width-filled)
    text=f"[mesh] {label}: [{bar}] {completed}/{total} ({100*completed/total:.0f}%)"
    if sys.stderr.isatty():
        print("\r"+text,end="\n" if completed==total else "",file=sys.stderr,flush=True)
    else:
        print(text,file=sys.stderr,flush=True)

_work_directory=None

def set_scratch(path):
    global _work_directory
    _work_directory=path

def scratch_directory():
    return _work_directory
