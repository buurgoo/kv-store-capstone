import os
import time
import random
import statistics
import httpx

BASE_URL = os.getenv("COORDINATOR_URL", "http://127.0.0.1:8000")
TABLE = "ycsb"
RECORD_COUNT = 500
OPS_COUNT = 2000


def run_benchmark():
    limits = httpx.Limits(max_keepalive_connections=20, max_connections=50)
    with httpx.Client(timeout=10.0, limits=limits) as client:
        client.post(f"{BASE_URL}/tables", json={"table_name": TABLE, "partition_key": "ycsb_key"})

        print(f"Loading {RECORD_COUNT} records into {BASE_URL}...")
        for i in range(RECORD_COUNT):
            client.post(f"{BASE_URL}/tables/{TABLE}/items", json={"key": f"user{i}", "value": "x" * 256})

        print(f"Running {OPS_COUNT} Workload A ops (50% READ / 50% UPDATE)...")
        op_latencies = []
        t_start = time.perf_counter()
        for i in range(1, OPS_COUNT + 1):
            k = f"user{random.randint(0, RECORD_COUNT - 1)}"
            t0 = time.perf_counter()
            if random.random() < 0.5:
                resp = client.get(f"{BASE_URL}/tables/{TABLE}/items/{k}")
            else:
                resp = client.post(f"{BASE_URL}/tables/{TABLE}/items", json={"key": k, "value": "y" * 256})
            resp.raise_for_status()
            op_latencies.append((time.perf_counter() - t0) * 1000)
            if i % 500 == 0:
                print(f"  Completed {i}/{OPS_COUNT} ops...")
        total_sec = time.perf_counter() - t_start

    op_latencies.sort()
    p50 = statistics.median(op_latencies)
    p95 = op_latencies[int(0.95 * len(op_latencies))]
    p99 = op_latencies[int(0.99 * len(op_latencies))]
    print(f"\nTarget: {BASE_URL}")
    print(f"Workload A Throughput: {OPS_COUNT / total_sec:.2f} ops/sec")
    print(f"Latency (ms) -> p50: {p50:.2f} | p95: {p95:.2f} | p99: {p99:.2f}")


if __name__ == "__main__":
    run_benchmark()
