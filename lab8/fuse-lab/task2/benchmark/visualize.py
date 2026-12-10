# генерация графиков
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")  # headless, для Codespaces
import matplotlib.pyplot as plt
import numpy as np

from .metrics import group_by_workload


COLORS = {
    "s3fs":      "#e74c3c",
    "goofys":    "#3498db",
    "native_s3": "#2ecc71",
}


def plot_throughput(results: list[dict], out_dir):
    grouped = group_by_workload(results)
    workloads = workloads = ["seq_write", "seq_read", "small_files", "random_read"]
    solutions = ["s3fs", "goofys", "native_s3"]

    x = np.arange(len(workloads))
    width = 0.25

    fig, ax = plt.subplots(figsize=(12, 6))
    for i, sol in enumerate(solutions):
        vals = [grouped.get(w, {}).get(sol, {}).get("throughput_mbps", 0.0) for w in workloads]
        bars = ax.bar(x + i * width, vals, width, label=sol, color=COLORS[sol])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5,
                    f"{v:.1f}", ha="center", va="bottom", fontsize=8)

    ax.set_xlabel("Workload")
    ax.set_ylabel("Throughput (MB/s)")
    ax.set_title("Throughput comparison: s3fs vs goofys vs native S3 API")
    ax.set_xticks(x + width)
    ax.set_xticklabels(workloads)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    path = out_dir / "throughput.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_latency(results: list[dict], out_dir):
    """Группированная гистограмма p50/p95/p99 по решениям и нагрузкам."""
    grouped = group_by_workload(results)
    workloads = ["seq_write", "seq_read", "small_files", "metadata", "random_read"]
    solutions = ["s3fs", "goofys", "native_s3"]
    percentiles = ["latency_avg_ms", "latency_p95_ms", "latency_p99_ms"]
    labels = ["avg", "p95", "p99"]

    n_w = len(workloads)
    n_p = len(percentiles)
    n_s = len(solutions)

    x = np.arange(n_w)
    width = 0.8 / (n_p * n_s)

    fig, ax = plt.subplots(figsize=(14, 6))
    for wi, w in enumerate(workloads):
        for pi, p in enumerate(percentiles):
            for si, s in enumerate(solutions):
                v = grouped.get(w, {}).get(s, {}).get(p, 0.0)
                pos = wi + (pi * n_s + si - (n_p * n_s - 1) / 2) * width
                ax.bar(pos, v, width, color=COLORS[s],
                       alpha=1.0 - pi * 0.3,
                       label=f"{s}-{labels[pi]}" if wi == 0 else None)

    ax.set_xticks(x)
    ax.set_xticklabels(workloads)
    ax.set_ylabel("Latency (ms)")
    ax.set_title("Latency percentiles (avg / p95 / p99)")
    ax.legend(ncol=3, fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    path = out_dir / "latency.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_iops(results: list[dict], out_dir):
    grouped = group_by_workload(results)
    workloads = ["random_read", "small_files", "metadata"]
    solutions = ["s3fs", "goofys", "native_s3"]
    x = np.arange(len(workloads))
    width = 0.25

    fig, ax = plt.subplots(figsize=(10, 5))
    for i, s in enumerate(solutions):
        vals = [grouped.get(w, {}).get(s, {}).get("iops", 0.0) for w in workloads]
        bars = ax.bar(x + i * width, vals, width, label=s, color=COLORS[s])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
                    f"{v:.0f}", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x + width)
    ax.set_xticklabels(workloads)
    ax.set_ylabel("IOPS")
    ax.set_title("IOPS comparison")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    path = out_dir / "iops.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_random_write(results: list[dict], out_dir):
    """random_write есть только у s3fs — отдельный график."""
    grouped = group_by_workload(results)
    row = grouped.get("random_write", {}).get("s3fs")
    if not row:
        return None
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(["s3fs"], [row["iops"]], color=COLORS["s3fs"])
    ax.set_ylabel("IOPS")
    ax.set_title("random_write (only s3fs; S3 API doesn't support partial write)")
    fig.tight_layout()
    path = out_dir / "random_write.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def make_all(results: list[dict], out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [
        plot_throughput(results, out_dir),
        plot_latency(results, out_dir),
        plot_iops(results, out_dir),
        plot_random_write(results, out_dir),
    ]
    return [p for p in paths if p is not None]