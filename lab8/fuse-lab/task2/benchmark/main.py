# точка входа
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .base import BenchmarkBase, BenchmarkResult
from .filesystem import (
    FSSequentialWrite, FSSequentialRead,
    FSRandomRead, FSRandomWrite,
    FSSmallFiles, FSMetadataOps,
)
from .native_s3 import (
    S3SequentialWrite, S3SequentialRead,
    S3RandomRead,
    S3SmallFiles, S3MetadataOps,
)
from .workloads import WORKLOADS
from .metrics import save_results, load_results
from .visualize import make_all

BUCKET = "benchmark"


def build_fs_benchmarks(root: str) -> dict[str, list[BenchmarkBase]]:
    """Собирает все FS-бенчмарки (s3fs и goofys)."""
    out: dict[str, list[BenchmarkBase]] = {}
    for sol, sub in (("s3fs", os.path.join(root, "s3fs")),
                     ("goofys", os.path.join(root, "goofys"))):
        benchmarks: list[BenchmarkBase] = []
        benchmarks.append(FSSequentialWrite(sol, sub, WORKLOADS["seq_write"]))
        benchmarks.append(FSSequentialRead(sol, sub, WORKLOADS["seq_read"]))
        benchmarks.append(FSRandomRead(sol, sub, WORKLOADS["random_read"]))
        # goofys не поддерживает частичную запись — random_write только для s3fs
        if sol == "s3fs":
            benchmarks.append(FSRandomWrite(sol, sub, WORKLOADS["random_write"]))
        benchmarks.append(FSSmallFiles(sol, sub, WORKLOADS["small_files"]))
        benchmarks.append(FSMetadataOps(sol, sub, WORKLOADS["metadata"]))
        out[sol] = benchmarks
    return out


def build_native_benchmarks() -> list[BenchmarkBase]:
    return [
        S3SequentialWrite(BUCKET, WORKLOADS["seq_write"]),
        S3SequentialRead(BUCKET, WORKLOADS["seq_read"]),
        S3RandomRead(BUCKET, WORKLOADS["random_read"]),
        # random_write для native S3 не делаем: S3 API не поддерживает
        # частичную запись в середину объекта без multipart upload.
        S3SmallFiles(BUCKET, WORKLOADS["small_files"]),
        S3MetadataOps(BUCKET, WORKLOADS["metadata"]),
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="results", help="куда сохранять результаты")
    parser.add_argument("--iterations", type=int, default=None,
                        help="переопределить число итераций (для быстрого теста)")
    parser.add_argument("--only", choices=["s3fs", "goofys", "native_s3"],
                        default=None, help="запустить только одно решение")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Проверка монтирования
    fs_root = os.path.expanduser("~/mnt")
    need_fs = args.only != "native_s3"
    if need_fs:
        for m in ("s3fs", "goofys"):
            p = os.path.join(fs_root, m)
            if not os.path.ismount(p):
                print(f"[!] {p} не смонтирован. Запустите scripts/mount_{m}.sh", file=sys.stderr)
                sys.exit(1)

    all_benchmarks: list[BenchmarkBase] = []

    if args.only != "native_s3":
        fs_bm = build_fs_benchmarks(fs_root)
        if args.only:
            all_benchmarks.extend(fs_bm[args.only])
        else:
            for lst in fs_bm.values():
                all_benchmarks.extend(lst)

    if args.only in (None, "native_s3"):
        all_benchmarks.extend(build_native_benchmarks())

    results: list[BenchmarkResult] = []
    for bm in all_benchmarks:
        spec = WORKLOADS[bm.workload]
        iters = args.iterations if args.iterations is not None else spec.iterations
        print(f"\n>>> {bm.name:10s} | {bm.workload:12s} | iterations={iters}")
        try:
            res = bm.run(iterations=iters)
            results.append(res)
            print(f"    throughput={res.throughput_mbps:8.2f} MB/s  "
                  f"iops={res.iops:8.1f}  avg={res.latency_avg_ms:7.2f} ms  "
                  f"p95={res.latency_p95_ms:7.2f}  p99={res.latency_p99_ms:7.2f}  "
                  f"errors={res.errors}")
        except Exception as e:
            print(f"    [!] FAILED: {e}")

    # Сохранение
    raw_path = save_results(results, out_dir)
    print(f"\nRaw results: {raw_path}")

    # Загружаем обратно (чтобы графики работали и с прошлых запусков)
    data = load_results(raw_path)
    plots = make_all(data, out_dir)
    for p in plots:
        print(f"Plot: {p}")

    # Сводная таблица для отчёта
    summary = [{k: v for k, v in r.items() if k != "latencies_ms"} for r in data]
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False)
    )
    print(f"Summary: {out_dir / 'summary.json'}")


if __name__ == "__main__":
    main()