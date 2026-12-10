# сбор и расчет метрик
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .base import BenchmarkResult


def save_results(results: Iterable[BenchmarkResult], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = [r.to_dict(include_latencies=True) for r in results]
    path = out_dir / "raw_results.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return path


def load_results(path: Path) -> list[dict]:
    return json.loads(Path(path).read_text())


def group_by_workload(results: list[dict]) -> dict[str, dict[str, dict]]:
    """{workload: {fs_name: result}}"""
    out: dict[str, dict[str, dict]] = {}
    for r in results:
        out.setdefault(r["workload"], {})[r["name"]] = r
    return out