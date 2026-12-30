"""Measure process-to-health and HTTP round trip on loopback with a separate worker."""

import json
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx


@contextmanager
def worker():
    """Run a benchmark request in the selected execution context."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    start = time.perf_counter()
    p = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "credit_review.api:app",
            "--port",
            str(port),
            "--host",
            "127.0.0.1",
            "--app-dir",
            "src",
            "--log-level",
            "error",
        ]
    )
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=5) as c:
            for _ in range(150):
                try:
                    if c.get("/health").status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.04)
            else:
                raise RuntimeError("Cold launch failed")
            cold = round((time.perf_counter() - start) * 1000, 2)
            assert c.get("/ready").json()["mode"] == "rules"
            yield c, cold
    finally:
        p.terminate()
        p.wait(timeout=10)


requests = [
    ("A", "ND-1", 50, "continue"),
    ("B", "MP-1", 0, "escalate"),
    ("C", "SC-1", 0, "request"),
    ("B", "MP-2", 0, "continue"),
]


def measure(c, i, mode="rules"):
    """Measure latency for repeated review calls."""
    case, facility, bp, expected = requests[i % 4]
    t = time.perf_counter()
    r = c.post("/api/analyze", json=dict(case=case, facility=facility, bp=bp, mode=mode))
    ms = round((time.perf_counter() - t) * 1000, 3)
    body = r.raise_for_status().json()
    assert body["result"]["action"] == expected and body["actual_mode"] == "rules"
    assert bool(body["fallback"]) == (mode == "outage_drill")
    return dict(
        ms=ms,
        mode=body["actual_mode"],
        status=r.status_code,
        attempt=i + 1,
        release=body["version"],
    )


cold = []
for i in range(3):
    with worker() as (c, ms):
        cold.append(ms)
        if i < 2:
            continue
        rows = [measure(c, j) for j in range(30)]
        measure(c, 0, "outage_drill")
        t = time.perf_counter()
        for j in range(4):
            measure(c, j)
        recovery = round(1000 * (time.perf_counter() - t), 3)
ts = sorted(r["ms"] for r in rows)
record = dict(
    cold_ms=cold,
    p50_ms=ts[14],
    p95_ms=ts[28],
    failures=0,
    post_drill_four_checks_ms=recovery,
    warm=rows,
)
Path("reports/http.json").write_text(json.dumps(record, indent=2) + "\n")
print({k: v for k, v in record.items() if k != "warm"})
