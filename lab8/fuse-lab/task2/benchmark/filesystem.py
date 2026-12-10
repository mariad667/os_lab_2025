# бенчмарки для смонтированных файловых систем
from __future__ import annotations
import time

import os
import random
import uuid

from .base import BenchmarkBase
from .workloads import WorkloadSpec

_BLOCK = b"\xab" * (1024 * 1024)  # шаблон 1 MB, нарезаем


def _make_payload(n: int) -> bytes:
    if n <= len(_BLOCK):
        return _BLOCK[:n]
    reps = (n + len(_BLOCK) - 1) // len(_BLOCK)
    return (_BLOCK * reps)[:n]


class FSSequentialWrite(BenchmarkBase):
    def __init__(self, fs_name: str, root: str, spec: WorkloadSpec):
        super().__init__(name=fs_name, workload=spec.name)
        self.root = root
        self.spec = spec
        self.payload = _make_payload(spec.block_size)

    def setup(self) -> None:
        os.makedirs(self.root, exist_ok=True)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        path = os.path.join(self.root, f"w_{uuid.uuid4().hex}.bin")
        with open(path, "wb") as f:
            f.write(self.payload)
        return len(self.payload)

    def cleanup(self) -> None:
        for f in os.listdir(self.root):
            if f.startswith("w_"):
                try:
                    os.unlink(os.path.join(self.root, f))
                except OSError:
                    pass


class FSSequentialRead(BenchmarkBase):
    def __init__(self, fs_name: str, root: str, spec: WorkloadSpec):
        super().__init__(name=fs_name, workload=spec.name, drop_cache=True)
        self.root = root
        self.spec = spec
        self.files: list[str] = []
        self.payload = _make_payload(spec.block_size)

    def setup(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        for _ in range(self.spec.iterations):
            p = os.path.join(self.root, f"r_{uuid.uuid4().hex}.bin")
            with open(p, "wb") as f:
                f.write(self.payload)
            self.files.append(p)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        p = self.files.pop()
        with open(p, "rb") as f:
            data = f.read()
        return len(data)

    def cleanup(self) -> None:
        for p in self.files:
            try:
                os.unlink(p)
            except OSError:
                pass
        self.files = []


class FSRandomRead(BenchmarkBase):
    """Только случайные чтения 4 KB из файла 16 MB."""
    def __init__(self, fs_name: str, root: str, spec: WorkloadSpec,
                 file_size: int = 16 * 1024 * 1024):
        super().__init__(name=fs_name, workload="random_read", drop_cache=False)
        self.root = root
        self.spec = spec
        self.file_size = file_size
        self.path = ""
        self.rng = random.Random(42)
        self.payload = _make_payload(spec.block_size)

    def setup(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        self.path = os.path.join(self.root, "rand_read.bin")
        with open(self.path, "wb") as f:
            f.write(b"\x00" * self.file_size)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        off = self.rng.randrange(0, self.file_size - len(self.payload))
        with open(self.path, "rb") as f:
            f.seek(off)
            return len(f.read(len(self.payload)))

    def cleanup(self) -> None:
        try:
            os.unlink(self.path)
        except OSError:
            pass


class FSRandomWrite(BenchmarkBase):
    """Только случайные записи 4 KB в файл 16 MB (частичная запись)."""
    def __init__(self, fs_name: str, root: str, spec: WorkloadSpec,
                 file_size: int = 16 * 1024 * 1024):
        super().__init__(name=fs_name, workload="random_write", drop_cache=False)
        self.root = root
        self.spec = spec
        self.file_size = file_size
        self.path = ""
        self.rng = random.Random(42)
        self.payload = _make_payload(spec.block_size)

    def setup(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        self.path = os.path.join(self.root, "rand_write.bin")
        with open(self.path, "wb") as f:
            f.write(b"\x00" * self.file_size)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        off = self.rng.randrange(0, self.file_size - len(self.payload))
        with open(self.path, "r+b") as f:
            f.seek(off)
            f.write(self.payload)
        return len(self.payload)

    def cleanup(self) -> None:
        try:
            os.unlink(self.path)
        except OSError:
            pass


class FSSmallFiles(BenchmarkBase):
    def __init__(self, fs_name: str, root: str, spec: WorkloadSpec):
        super().__init__(name=fs_name, workload=spec.name)
        self.root = root
        self.spec = spec
        self.payload = _make_payload(spec.block_size)

    def setup(self) -> None:
        os.makedirs(self.root, exist_ok=True)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        p = os.path.join(self.root, f"s_{uuid.uuid4().hex}.bin")
        with open(p, "wb") as f:
            f.write(self.payload)
        return len(self.payload)

    def cleanup(self) -> None:
        for f in os.listdir(self.root):
            if f.startswith("s_"):
                try:
                    os.unlink(os.path.join(self.root, f))
                except OSError:
                    pass


class FSMetadataOps(BenchmarkBase):
    """Только метаданные: create + stat + delete."""

    def __init__(self, fs_name: str, root: str, spec: WorkloadSpec):
        super().__init__(name=fs_name, workload=spec.name)
        self.root = root
        self.spec = spec

    def setup(self) -> None:
        os.makedirs(self.root, exist_ok=True)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        p = os.path.join(self.root, f"m_{uuid.uuid4().hex}.tmp")
        with open(p, "wb"):
            pass
        os.stat(p)
        os.unlink(p)
        return 0

    def cleanup(self) -> None:
        for f in os.listdir(self.root):
            try:
                os.unlink(os.path.join(self.root, f))
            except OSError:
                pass