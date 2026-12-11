# ппределения нагрузок
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkloadSpec:
    name: str
    iterations: int
    block_size: int       # размер одного блока в байтах
    num_files: int = 1    # сколько файлов создается в setup


WORKLOADS: dict[str, WorkloadSpec] = {
    "seq_write":    WorkloadSpec("seq_write",    iterations=100,  block_size=1 * 1024 * 1024),
    "seq_read":     WorkloadSpec("seq_read",     iterations=100,  block_size=1 * 1024 * 1024),
    "random_read":  WorkloadSpec("random_read",  iterations=500,  block_size=4 * 1024),
    "random_write": WorkloadSpec("random_write", iterations=500,  block_size=4 * 1024),
    "small_files":  WorkloadSpec("small_files",  iterations=1000, block_size=4 * 1024),
    "metadata":     WorkloadSpec("metadata",     iterations=1000, block_size=0),
}