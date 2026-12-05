import os
import sys
import httpx

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
COORDINATOR_URL = os.getenv("COORDINATOR_URL", "http://localhost:8000")
P99_THRESHOLD_SEC = float(os.getenv("P99_THRESHOLD_SEC", "0.05"))  # 50 ms SLO


def prom_query(expr: str):
    resp = httpx.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": expr}, timeout=5.0)
    resp.raise_for_status()
    return resp.json()["data"]["result"]


def evaluate_cluster():
    proposals = []

    # 1. Check for downed nodes
    down_nodes = prom_query('up{job="kv-cluster"} == 0')
    for item in down_nodes:
        inst = item["metric"].get("instance", "unknown")
        proposals.append({
            "priority": "CRITICAL",
            "action": "restart_or_replace_node",
            "target": inst,
            "reason": f"Node {inst} failed Prometheus health scrape (up == 0).",
            "command": f"docker compose restart {inst.split(':')[0]}",
        })

    # 2. Check Coordinator p99 latency against 50ms SLO
    p99_res = prom_query(
        'histogram_quantile(0.99, sum by (le) (rate(kv_http_request_duration_seconds_bucket{service="coordinator",endpoint=~"/tables.*"}[1m])))'
    )
    p99_val = float(p99_res[0]["value"][1]) if p99_res and p99_res[0]["value"][1] != "NaN" else 0.0

    health = httpx.get(f"{COORDINATOR_URL}/health", timeout=5.0).json()
    shard_count = len(health.get("shards", {}))

    if p99_val > P99_THRESHOLD_SEC and shard_count < 3:
        proposals.append({
            "priority": "HIGH",
            "action": "scale_out_add_shard_3",
            "target": "shard-3 (N=3 replica set)",
            "reason": f"Coordinator p99 latency ({p99_val*1000:.2f} ms) exceeds {P99_THRESHOLD_SEC*1000:.0f} ms SLO on {shard_count} shards.",
            "command": "docker compose --profile scale-out up -d && curl -X POST http://localhost:8000/cluster/rebalance",
        })

    # 3. Check shard key skew (e.g., shard-3 joined with 0 keys)
    key_metrics = prom_query('kv_shard_keys_total{node_id=~".*-leader"}')
    counts = {m["metric"]["shard_id"]: float(m["value"][1]) for m in key_metrics}
    if len(counts) >= 3 and min(counts.values()) == 0 and max(counts.values()) > 0:
        proposals.append({
            "priority": "MEDIUM",
            "action": "trigger_background_rebalance",
            "target": "cluster-ring",
            "reason": f"Shard key skew detected across leaders {counts}; new shard holds 0 keys.",
            "command": "POST http://localhost:8000/cluster/rebalance",
        })

    return {"p99_ms": round(p99_val * 1000, 2), "active_shards": shard_count, "key_counts": counts, "proposals": proposals}


if __name__ == "__main__":
    report = evaluate_cluster()
    print("=== Ops Agent Diagnostic Report ===")
    print(f"Active Shards: {report['active_shards']} | Coordinator p99: {report['p99_ms']} ms | Leader Keys: {report['key_counts']}")
    if not report["proposals"]:
        print("Status: HEALTHY — No scaling or remediation actions required.")
    else:
        for idx, p in enumerate(report["proposals"], 1):
            print(f"\n[{idx}] [{p['priority']}] {p['action']} -> {p['target']}")
            print(f"    Reason:  {p['reason']}")
            print(f"    Command: {p['command']}")

        if "--approve" in sys.argv:
            for p in report["proposals"]:
                if p["action"] == "trigger_background_rebalance":
                    res = httpx.post(f"{COORDINATOR_URL}/cluster/rebalance", timeout=5.0)
                    print("\n[APPROVED] Triggered live background rebalance:", res.json())
