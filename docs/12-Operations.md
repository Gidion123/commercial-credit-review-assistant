# Local verification and recovery

> Historical baseline through v1.1. See [v1.2 live extraction](14-Live-LLM.md) for the current Streamlit workflow, additional tests and release limits.

Tests ran on the project Mac, Apple silicon, with synthetic records. Streamlit and the API use the same service in separate processes. The browser does not call the API to populate the review. Do not add the latency figures together.

| Workload | Attempts | p50 | p95 | Scope |
|---|---:|---:|---:|---|
| [Local HTTP](../reports/http.json) | 30 | 1.243 ms | 2.295 ms | Warm rules API round trip, alternating four facility views, zero HTTP failures |
| [Chrome](../reports/browser.json) | 30 | 106.30 ms | 120.22 ms | Automated click to visible update between +48 and +50 bp, including polling |
| [Model E1](../reports/metrics.json) | 30 | 4.434 s | 5.726 s | CPU tokenization and generation with weights loaded, including rejected responses |

Three process-to-health checks took 304.19, 321.56 and 333.67 ms. Restoring normal selection after an outage drill and checking four views took 4.869 ms total over loopback. This measures a simulated switch, not recovery from an external provider outage. These are single-user, nearest-rank measurements with no throughput claim. A transient connection failure during container startup cleared on a bounded readiness retry.

## Release controls

The demo binds only to loopback in the supplied commands. A digest check rejects unreviewed evidence. The build contains the application, three packets and aggregate presentation material. The source documents, research case keys and model are outside the runtime. No paid model endpoint is active.

If evidence changes unexpectedly, stop the service, restore a reviewed package and verify readiness. Check both lenders, the missing statement and the +48/+50 bp boundary. Re-run the automated tests before allowing use. Do not change the digest solely to clear the error.

## Remaining operational work

Any bank pilot requires permission for data access, independent analyst adjudication, audit and retention controls, monitoring, a cost ceiling and accountable escalation. A real provider integration needs a bounded timeout, failure telemetry and a verified fallback. A real A/B study needs randomized assignment, power analysis and measured review time. These remain proposals.
