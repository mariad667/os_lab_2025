# базовый класс BenchmarkBase
from __future__ import annotations

import subprocess
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict, field
from typing import List


@dataclass
class BenchmarkResult:
    name: str
    workload: str
    iterations: int
    total_bytes: int
    total_time_s: float
    throughput_mbps: float
    iops: float
    latency_avg_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    errors: int = 0
    latencies_ms: List[float] = field(default_factory=list, repr=False)

    def to_dict(self, include_latencies: bool = False) -> dict:
        d = asdict(self)
        if not include_latencies:
            d.pop("latencies_ms", None)
        return d


class BenchmarkBase(ABC):
    """Все бенчмарки наследуются от этого класса."""

    def __init__(self, name: str, workload: str, drop_cache: bool = False):
        self.name = name
        self.workload = workload
        self.drop_cache = drop_cache
        self.latencies: List[float] = []
        self.errors: int = 0

    @abstractmethod
    def setup(self) -> None:
        """Подготовка перед запуском (создать файлы/папки)."""

    @abstractmethod
    def run_iteration(self) -> int:
        """Одна итерация; возвращает число обработанных байт."""

    @abstractmethod
    def cleanup(self) -> None:
        """Очистка после запуска."""

    def _drop_caches(self) -> None:
        """Сбросить page cache (требует sudo). Без sync — чтобы не зависать."""
        if not self.drop_cache:
            return
        try:
            subprocess.run(
                ["sudo", "sh", "-c", "echo 3 > /proc/sys/vm/drop_caches"],
                check=True, capture_output=True, timeout=5,
            )
        except Exception as e:
            print(f"[!] drop_caches failed: {e}")

    def run(self, iterations: int = 100) -> BenchmarkResult:
        self.setup()
        self.latencies = []
        self.errors = 0
        total_bytes = 0

        t_start = time.perf_counter()
        for _ in range(iterations):
            self._drop_caches()   # перед каждой итерацией (если drop_cache=True)
            t0 = time.perf_counter()
            try:
                n = self.run_iteration()
                total_bytes += n
            except Exception:
                self.errors += 1
                n = 0
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            self.latencies.append(elapsed_ms)

        total_time = time.perf_counter() - t_start
        self.cleanup()
        return self._calculate_results(total_bytes, total_time)

    def _calculate_results(self, total_bytes: int, total_time: float) -> BenchmarkResult:
        lat = sorted(self.latencies) or [0.0]
        n = len(lat)

        def pct(p: float) -> float:
            k = max(0, min(n - 1, int(round((p / 100.0) * (n - 1)))))
            return lat[k]

        throughput = (total_bytes / (1024 * 1024)) / total_time if total_time > 0 else 0.0
        iops = n / total_time if total_time > 0 else 0.0

        return BenchmarkResult(
            name=self.name,
            workload=self.workload,
            iterations=n,
            total_bytes=total_bytes,
            total_time_s=total_time,
            throughput_mbps=throughput,
            iops=iops,
            latency_avg_ms=sum(lat) / n,
            latency_p95_ms=pct(95),
            latency_p99_ms=pct(99),
            errors=self.errors,
            latencies_ms=self.latencies,
        )