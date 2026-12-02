"""Reproducible performance benchmark for ActuGlyph v1.0.0-rc.2.

Measures median and p95 latency + BOTH Python tracemalloc peak AND actual OS process RSS
(via resource.getrusage) across geometry solvers, planner, rendering, dataset factory,
verification, and FastAPI TestClient routes.
"""

from __future__ import annotations

import json
import platform
import resource
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph import __version__
from actuglyph.api.app import app
from actuglyph.datasets import generate_dataset, verify_dataset
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.mutations import build_opening_width_atlas
from actuglyph.planner import plan_disassembly
from actuglyph.render import render_public_png
from actuglyph.verifier import verify_action
from actuglyph.worlds import generate_battery_bay, generate_service_assembly, generate_tool_station


def _process_rss_mb() -> float:
    """Return actual OS peak resident set size in MB (macOS ru_maxrss is in bytes; Linux in KB)."""
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return round(rss / (1024 * 1024), 2)
    return round(rss / 1024.0, 2)


def _bench(fn, n: int = 25) -> dict:
    samples_ms = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        samples_ms.append((time.perf_counter() - t0) * 1000.0)
    samples_ms.sort()
    p95_idx = min(n - 1, int(0.95 * n))
    med = statistics.median(samples_ms)
    return {
        "samples": n,
        "median_ms": round(med, 4),
        "p95_ms": round(samples_ms[p95_idx], 4),
        "ops_per_sec": round(1000.0 / med, 1) if med > 0 else 0.0,
    }


def main() -> None:
    w_bb, q_bb = generate_battery_bay(seed=42, target_margin_mm=6.0)
    w_ts, _ = generate_tool_station(seed=43, target_margin_mm=6.0)
    w_sa, _ = generate_service_assembly(seed=44, bracket_blocks=True)
    client = TestClient(app)

    tracemalloc.start()
    with tempfile.TemporaryDirectory() as td:
        tmp_png = Path(td) / "bench.png"
        results = {
            "actuglyph_version": __version__,
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "benchmarks": {
                "primary_translation": _bench(lambda: solve_action(w_bb, "extract_up"), n=50),
                "independent_translation": _bench(lambda: verify_action(w_bb, "extract_up"), n=50),
                "primary_rotation": _bench(lambda: solve_action(w_ts, "sweep_wrench"), n=25),
                "independent_rotation": _bench(lambda: verify_action(w_ts, "sweep_wrench"), n=50),
                "disassembly_planning": _bench(lambda: plan_disassembly(w_sa, motion_checker=verify_action), n=25),
                "render_and_vision_guard": _bench(
                    lambda: (render_public_png(w_bb, q_bb, tmp_png), validate_visual_evidence(w_bb, q_bb, tmp_png, signed_margin_mm=6.0)),
                    n=10,
                ),
                "boundary_atlas_binary_search": _bench(lambda: build_opening_width_atlas(seed=42, out_dir=None), n=10),
                "api_health_route": _bench(lambda: client.get("/health"), n=25),
                "api_create_scene_route": _bench(
                    lambda: client.post("/v1/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0}),
                    n=10,
                ),
            },
        }
        t0 = time.perf_counter()
        ds_dir = Path(td) / "ds12"
        m = generate_dataset(ds_dir, master_seed=42, num_families=12)
        gen_s = time.perf_counter() - t0

        t1 = time.perf_counter()
        v = verify_dataset(ds_dir)
        ver_s = time.perf_counter() - t1

        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        results["dataset_throughput"] = {
            "accepted_tasks": m.accepted_tasks,
            "generation_seconds": round(gen_s, 3),
            "tasks_per_sec_generate": round(m.accepted_tasks / gen_s, 2) if gen_s > 0 else 0.0,
            "verification_seconds": round(ver_s, 3),
            "tasks_per_sec_verify": round(v.checked_tasks / ver_s, 2) if ver_s > 0 else 0.0,
            "peak_python_tracemalloc_mb": round(peak_bytes / (1024 * 1024), 2),
            "peak_os_process_rss_mb": _process_rss_mb(),
            "memory_note": "peak_python_tracemalloc_mb measures Python heap allocations only; peak_os_process_rss_mb measures full OS process RSS including native libraries (Shapely/GEOS, NumPy, Pillow).",
        }

    out = Path("verification/performance-v1.0.0-rc.2.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
