"""Local text worker. Only scoped demo or reviewed public terms cross this pipe."""

from pathlib import Path
import os
import sys
import subprocess
import threading
import time
import json
import selectors
from .service import ROOT


def interpreter():
    """Use the running application’s Python for every local model worker."""
    from importlib.util import find_spec

    if find_spec("torch") and find_spec("transformers"):
        return Path(sys.executable)
    return None


class LocalModel:
    """Serialize requests to a reusable subprocess and bound the response time."""

    worker_module = "lab.live_worker"

    def __init__(self):
        """Keep the worker lazy so the rules path starts without model dependencies."""
        self.proc = None
        self.lock = threading.Lock()

    def close(self):
        """Release the child process when the application stops."""
        with self.lock:
            self._stop()

    def _stop(self):
        """Terminate the worker and close both pipes before a restart."""
        p, self.proc = self.proc, None
        if p:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
            p.stdin.close()
            p.stdout.close()

    def extract(self, ref, term, version, timeout=40):
        """Send one request and discard the worker if the reply times out."""
        if not self.lock.acquire(timeout=2):
            raise TimeoutError("Busy worker")
        try:
            start = time.perf_counter()
            cold = self.proc is None or self.proc.poll() is not None
            if cold:
                self._stop()
                exe = interpreter()
                if not exe or not exe.is_file():
                    raise RuntimeError("Model interpreter unavailable")
                self.proc = subprocess.Popen(
                    [str(exe), "-u", "-m", self.worker_module],
                    cwd=ROOT,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    env=dict(
                        os.environ,
                        HF_HUB_OFFLINE="1",
                        TOKENIZERS_PARALLELISM="false",
                        PYTHONPATH=os.pathsep.join((str(ROOT / "src"), str(ROOT))),
                    ),
                )
            p = self.proc
            p.stdin.write((json.dumps([ref, term, version]) + "\n").encode())
            p.stdin.flush()
            with selectors.DefaultSelector() as sel:
                sel.register(p.stdout, selectors.EVENT_READ)
                if not sel.select(timeout):
                    raise TimeoutError("Model timeout")
                line = p.stdout.readline(8192)
            if not line:
                raise RuntimeError("No local model")
            result = json.loads(line)
            if "error" in result:
                raise RuntimeError("Inference failed")
            result.update(cold=cold, total_ms=round((time.perf_counter() - start) * 1000))
            return result
        except Exception:
            self._stop()
            raise
        finally:
            self.lock.release()


class HybridWorker(LocalModel):
    """Run hybrid search outside the Streamlit process."""

    worker_module = "lab.hybrid_worker"


class ScopeWorker(LocalModel):
    """Delegate scoped clause selection to the dedicated reader process."""

    worker_module = "lab.scope_worker"

    def choose(self, options, q):
        """Ask the worker to choose between the supplied candidate phrases."""
        request = [dict(metric=r["metric"], phrase=r["phrase"]) for r in options]
        scope = {key: q[key] for key in ("entity", "bank", "metric")}
        result = self.extract(request, scope, "scope", timeout=100)
        return result["raw"], result["ms"]
