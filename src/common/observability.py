import json
import logging
import time
import uuid
from fastapi import Request
from prometheus_client import Counter, Histogram, Gauge

logger = logging.getLogger("kv-store")
logging.basicConfig(level=logging.INFO, format="%(message)s")

REQUEST_COUNT = Counter(
    "kv_http_requests_total",
    "Total HTTP requests",
    ["service", "method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "kv_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["service", "endpoint"],
    buckets=[0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0],
)
REPLICATION_LAG = Gauge(
    "kv_replication_lag_offsets",
    "Replication offset lag behind shard leader",
    ["shard_id", "node_id"],
)
SHARD_KEY_COUNT = Gauge(
    "kv_shard_keys_total",
    "Number of active keys stored on shard node",
    ["shard_id", "node_id"],
)


def log_event(service: str, trace_id: str, event: str, **fields):
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "service": service,
        "trace_id": trace_id,
        "event": event,
        **fields,
    }
    logger.info(json.dumps(payload))


def install_observability(app, service_name: str):
    @app.middleware("http")
    async def trace_and_metrics_middleware(request: Request, call_next):
        if request.url.path == "/metrics":
            return await call_next(request)
        trace_id = request.headers.get("X-Trace-ID", str(uuid.uuid4()))
        request.state.trace_id = trace_id
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - t0

        endpoint = request.url.path
        REQUEST_COUNT.labels(
            service=service_name,
            method=request.method,
            endpoint=endpoint,
            status=str(response.status_code),
        ).inc()
        REQUEST_LATENCY.labels(service=service_name, endpoint=endpoint).observe(elapsed)
        response.headers["X-Trace-ID"] = trace_id
        log_event(
            service_name,
            trace_id,
            "http_request",
            method=request.method,
            path=endpoint,
            status=response.status_code,
            latency_ms=round(elapsed * 1000, 2),
        )
        return response