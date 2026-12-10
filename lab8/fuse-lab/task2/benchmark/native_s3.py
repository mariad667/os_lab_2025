# бенчмарки для boto3
from __future__ import annotations
import time

import os
import random
import uuid

import boto3
from botocore.config import Config

from .base import BenchmarkBase
from .workloads import WorkloadSpec

_BLOCK = b"\xab" * (1024 * 1024)


def _make_payload(n: int) -> bytes:
    if n <= len(_BLOCK):
        return _BLOCK[:n]
    reps = (n + len(_BLOCK) - 1) // len(_BLOCK)
    return (_BLOCK * reps)[:n]


def make_client():
    return boto3.client(
        "s3",
        endpoint_url="http://127.0.0.1:9000",
        aws_access_key_id="minioadmin",
        aws_secret_access_key="minioadmin123",
        region_name="us-east-1",
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            retries={"max_attempts": 1},
        ),
    )


class S3SequentialWrite(BenchmarkBase):
    def __init__(self, bucket: str, spec: WorkloadSpec):
        super().__init__(name="native_s3", workload=spec.name)
        self.bucket = bucket
        self.spec = spec
        self.client = make_client()
        self.payload = _make_payload(spec.block_size)
        self.keys: list[str] = []

    def setup(self) -> None:
        pass

    def run_iteration(self) -> int:
        time.sleep(0.05)
        key = f"seqw/{uuid.uuid4().hex}.bin"
        self.client.put_object(Bucket=self.bucket, Key=key, Body=self.payload)
        self.keys.append(key)
        return len(self.payload)

    def cleanup(self) -> None:
        for k in self.keys:
            try:
                self.client.delete_object(Bucket=self.bucket, Key=k)
            except Exception:
                pass
        self.keys = []


class S3SequentialRead(BenchmarkBase):
    def __init__(self, bucket: str, spec: WorkloadSpec):
        super().__init__(name="native_s3", workload=spec.name, drop_cache=True)
        self.bucket = bucket
        self.spec = spec
        self.client = make_client()
        self.payload = _make_payload(spec.block_size)
        self.keys: list[str] = []

    def setup(self) -> None:
        for _ in range(self.spec.iterations):
            k = f"seqr/{uuid.uuid4().hex}.bin"
            self.client.put_object(Bucket=self.bucket, Key=k, Body=self.payload)
            self.keys.append(k)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        k = self.keys.pop()
        obj = self.client.get_object(Bucket=self.bucket, Key=k)
        return len(obj["Body"].read())

    def cleanup(self) -> None:
        for k in self.keys:
            try:
                self.client.delete_object(Bucket=self.bucket, Key=k)
            except Exception:
                pass
        self.keys = []


class S3RandomRead(BenchmarkBase):
    """Только случайные чтения 4 KB (range GET)."""
    def __init__(self, bucket: str, spec: WorkloadSpec,
                 file_size: int = 16 * 1024 * 1024):
        super().__init__(name="native_s3", workload="random_read", drop_cache=False)
        self.bucket = bucket
        self.spec = spec
        self.file_size = file_size
        self.client = make_client()
        self.key = ""
        self.payload = _make_payload(spec.block_size)
        self.rng = random.Random(42)

    def setup(self) -> None:
        self.key = f"rand_read/{uuid.uuid4().hex}.bin"
        self.client.put_object(Bucket=self.bucket, Key=self.key,
                               Body=b"\x00" * self.file_size)

    def run_iteration(self) -> int:
        time.sleep(0.05)
        off = self.rng.randrange(0, self.file_size - len(self.payload))
        end = off + len(self.payload) - 1
        resp = self.client.get_object(Bucket=self.bucket, Key=self.key,
                                      Range=f"bytes={off}-{end}")
        return len(resp["Body"].read())

    def cleanup(self) -> None:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=self.key)
        except Exception:
            pass


class S3RandomWrite(BenchmarkBase):
    """Случайная запись 4 KB через multipart upload (S3 API не умеет иначе)."""
    def __init__(self, bucket: str, spec: WorkloadSpec,
                 file_size: int = 16 * 1024 * 1024):
        super().__init__(name="native_s3", workload="random_write", drop_cache=False)
        self.bucket = bucket
        self.spec = spec
        self.file_size = file_size
        self.client = make_client()
        self.key = ""
        self.upload_id = ""
        self.part_number = 0
        self.payload = _make_payload(spec.block_size)
        self.rng = random.Random(42)

    def setup(self) -> None:
        # Создать multipart upload
        self.key = f"rand_write/{uuid.uuid4().hex}.bin"
        resp = self.client.create_multipart_upload(Bucket=self.bucket, Key=self.key)
        self.upload_id = resp["UploadId"]
        self.part_number = 0

    def run_iteration(self) -> int:
        time.sleep(0.05)
        # Загрузить одну часть (4 KB) — единственный способ "частичной" записи
        self.part_number += 1
        self.client.upload_part(
            Bucket=self.bucket, Key=self.key,
            PartNumber=self.part_number,
            UploadId=self.upload_id,
            Body=self.payload,
        )
        return len(self.payload)

    def cleanup(self) -> None:
        # Завершить multipart upload (или отменить)
        try:
            parts = [{"PartNumber": i + 1, "ETag": f'"{i+1}"'} for i in range(self.part_number)]
            # В реальности нужно получить ETags от каждого upload_part;
            # для лабы можно просто abort, чтобы не возиться
            self.client.abort_multipart_upload(
                Bucket=self.bucket, Key=self.key, UploadId=self.upload_id
            )
        except Exception:
            pass

class S3SmallFiles(BenchmarkBase):
    def __init__(self, bucket: str, spec: WorkloadSpec):
        super().__init__(name="native_s3", workload=spec.name)
        self.bucket = bucket
        self.spec = spec
        self.client = make_client()
        self.payload = _make_payload(spec.block_size)
        self.keys: list[str] = []

    def setup(self) -> None:
        pass

    def run_iteration(self) -> int:
        time.sleep(0.05)
        k = f"small/{uuid.uuid4().hex}.bin"
        self.client.put_object(Bucket=self.bucket, Key=k, Body=self.payload)
        self.keys.append(k)
        return len(self.payload)

    def cleanup(self) -> None:
        for k in self.keys:
            try:
                self.client.delete_object(Bucket=self.bucket, Key=k)
            except Exception:
                pass
        self.keys = []


class S3MetadataOps(BenchmarkBase):
    def __init__(self, bucket: str, spec: WorkloadSpec):
        super().__init__(name="native_s3", workload=spec.name)
        self.bucket = bucket
        self.spec = spec
        self.client = make_client()

    def setup(self) -> None:
        pass

    def run_iteration(self) -> int:
        time.sleep(0.05)
        k = f"meta/{uuid.uuid4().hex}.tmp"
        self.client.put_object(Bucket=self.bucket, Key=k, Body=b"")
        self.client.head_object(Bucket=self.bucket, Key=k)
        self.client.delete_object(Bucket=self.bucket, Key=k)
        return 0

    def cleanup(self) -> None:
        pass