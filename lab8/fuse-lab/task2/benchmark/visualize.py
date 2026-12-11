# генерация графиков
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

from .metrics import group_by_workload

COLORS = {
    "s3fs": "#1f77b4",      # синий
    "goofys": "#1f77b4",    # синий
    "native_s3": "#1f77b4", # синий
}

LABELS = {
    "s3fs": "s3fs",
    "goofys": "goofys",
    "native_s3": "boto3",
}

def plot_all(results: list[dict], out_path: Path):
    grouped = group_by_workload(results)
    
    workloads = ["seq_write", "seq_read", "random_read", "small_files"]
    solutions = ["s3fs", "goofys", "native_s3"]
    
    fig, axes = plt.subplots(len(workloads), 3, figsize=(16, 18))
    fig.suptitle("Local MinIO; client caches retained; 1 MB/s = 1,000,000 B/s", fontsize=14)

    for row, w in enumerate(workloads):
        # Данные для текущей нагрузки
        data_for_w = grouped.get(w, {})
        
        # --- 1. Throughput (MB/s) ---
        ax_thr = axes[row, 0]
        vals_thr = [data_for_w.get(s, {}).get("throughput_mbps", 0.0) for s in solutions]
        bars = ax_thr.bar(solutions, vals_thr, color=[COLORS[s] for s in solutions])
        ax_thr.set_title(f"{w}: MB/s", fontsize=11)
        ax_thr.set_xticks(range(len(solutions)))
        ax_thr.set_xticklabels([LABELS[s] for s in solutions])
        # Подписи под графиком: errors
        errs = [data_for_w.get(s, {}).get("errors", 0) for s in solutions]
        ax_thr.set_xlabel(f"s3fs: {errs[0]} errors; goofys: {errs[1]} errors; boto3: {errs[2]} errors", fontsize=8)
        
        # --- 2. IOPS ---
        ax_iops = axes[row, 1]
        vals_iops = [data_for_w.get(s, {}).get("iops", 0.0) for s in solutions]
        bars = ax_iops.bar(solutions, vals_iops, color=[COLORS[s] for s in solutions])
        ax_iops.set_title(f"{w}: IOPS", fontsize=11)
        ax_iops.set_xticks(range(len(solutions)))
        ax_iops.set_xticklabels([LABELS[s] for s in solutions])
        ax_iops.set_xlabel(f"s3fs: {errs[0]} errors; goofys: {errs[1]} errors; boto3: {errs[2]} errors", fontsize=8)
        
        # --- 3. Latency (ms) ---
        ax_lat = axes[row, 2]
        percentiles = ["latency_avg_ms", "latency_p95_ms", "latency_p99_ms"]
        labels_p = ["avg", "p95", "p99"]
        colors_p = ["#1f77b4", "#ff7f0e", "#2ca02c"] # синий, оранжевый, зелёный
        
        x = np.arange(len(solutions))
        width = 0.25
        
        for i, (p, lbl, col) in enumerate(zip(percentiles, labels_p, colors_p)):
            vals_lat = [data_for_w.get(s, {}).get(p, 0.0) for s in solutions]
            ax_lat.bar(x + i*width, vals_lat, width, label=lbl, color=col)
            
        ax_lat.set_title(f"{w}: latency (ms), successful ops", fontsize=11)
        ax_lat.set_xticks(x + width)
        ax_lat.set_xticklabels([LABELS[s] for s in solutions])
        ax_lat.set_xlabel(f"s3fs: {errs[0]} errors; goofys: {errs[1]} errors; boto3: {errs[2]} errors", fontsize=8)
        ax_lat.legend()

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path

# находит свободное имя для следующего файла
def get_next_filename(out_dir: Path, base_name: str = "benchmark_grid") -> Path:
    path = out_dir / f"{base_name}.png"
    if not path.exists():
        return path
    
    idx = 1
    while True:
        path = out_dir / f"{base_name}_{idx}.png"
        if not path.exists():
            return path
        idx += 1

def make_all(results: list[dict], out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    
    grid_path = get_next_filename(out_dir, "benchmark_grid")
    
    path = plot_all(results, grid_path)
    return [path]