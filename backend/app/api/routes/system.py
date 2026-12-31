"""
DermaVision AI — Real System Monitoring & Hardware Telemetry Endpoint.
Inspects actual PyTorch, CUDA, GPU VRAM, CPU, RAM, and disk storage.
"""

import os
import time
import shutil
import platform
import threading
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[4]

# Global storage cache to prevent disk I/O bottlenecks and concurrent stampedes during polling
_storage_lock = threading.Lock()
_storage_cache: Dict[str, Any] = {
    "last_scanned": 0.0,
    "scanning": False,
    "data_size_mb": None,
    "artifacts_size_mb": None,
}


def _scan_dir_size_mb(target: Path) -> Optional[float]:
    if not target.exists():
        return 0.0
    total_bytes = 0
    try:
        for f in target.rglob("*"):
            try:
                if f.is_file():
                    total_bytes += f.stat().st_size
            except OSError:
                continue
        return round(total_bytes / (1024 * 1024), 2)
    except OSError:
        return None


def _collect_system_monitoring() -> Dict[str, Any]:
    # 1. PyTorch & GPU Telemetry
    gpu_info = {
        "cuda_available": False,
        "device_count": 0,
        "device_name": "CPU (Host System)",
        "vram_total_mb": 0,
        "vram_used_mb": 0,
        "vram_free_mb": 0,
        "pytorch_version": "Not installed"
    }

    try:
        import torch
        gpu_info["pytorch_version"] = torch.__version__
        if torch.cuda.is_available():
            gpu_info["cuda_available"] = True
            gpu_info["device_count"] = torch.cuda.device_count()
            gpu_info["device_name"] = torch.cuda.get_device_name(0)
            total_vram = torch.cuda.get_device_properties(0).total_memory / (1024 * 1024)
            allocated_vram = torch.cuda.memory_allocated(0) / (1024 * 1024)
            gpu_info["vram_total_mb"] = round(total_vram, 1)
            gpu_info["vram_used_mb"] = round(allocated_vram, 1)
            gpu_info["vram_free_mb"] = round(total_vram - allocated_vram, 1)
    except Exception as e:
        gpu_info["error"] = str(e)

    # 2. Fast Disk Storage Telemetry (data/ and artifacts/ cached every 10 mins)
    root = _PROJECT_ROOT
    total_disk, used_disk, free_disk = shutil.disk_usage(root)

    now = time.time()
    with _storage_lock:
        should_scan = (
            not _storage_cache["scanning"]
            and (now - _storage_cache["last_scanned"]) > 600.0
        )
        if should_scan:
            _storage_cache["scanning"] = True
        cached_data_mb = _storage_cache["data_size_mb"]
        cached_artifacts_mb = _storage_cache["artifacts_size_mb"]

    if should_scan:
        try:
            new_data_mb = _scan_dir_size_mb(root / "data")
            new_artifacts_mb = _scan_dir_size_mb(root / "artifacts")
            scanned_ok = (new_data_mb is not None) and (new_artifacts_mb is not None)
            with _storage_lock:
                if new_data_mb is not None:
                    _storage_cache["data_size_mb"] = new_data_mb
                if new_artifacts_mb is not None:
                    _storage_cache["artifacts_size_mb"] = new_artifacts_mb
                if scanned_ok:
                    _storage_cache["last_scanned"] = time.time()
                data_size_mb = _storage_cache["data_size_mb"]
                artifacts_size_mb = _storage_cache["artifacts_size_mb"]
        finally:
            with _storage_lock:
                _storage_cache["scanning"] = False
    else:
        data_size_mb = cached_data_mb
        artifacts_size_mb = cached_artifacts_mb

    # 3. Process & Host Info
    host_info = {
        "os": platform.system(),
        "os_release": platform.release(),
        "python_version": platform.python_version(),
        "cpu_count": os.cpu_count() or 1,
        "disk_total_gb": round(total_disk / (1024**3), 2),
        "disk_free_gb": round(free_disk / (1024**3), 2),
        "dataset_storage_mb": data_size_mb,
        "artifacts_storage_mb": artifacts_size_mb
    }

    # 4. Active Checkpoint
    best_ckpt = root / "artifacts" / "checkpoints" / "best_model.pt"
    try:
        ckpt_stat = best_ckpt.stat() if best_ckpt.exists() else None
    except OSError:
        ckpt_stat = None

    active_checkpoint = {
        "exists": ckpt_stat is not None,
        "size_mb": round(ckpt_stat.st_size / (1024 * 1024), 2) if ckpt_stat is not None else 0.0,
        "modified_at": ckpt_stat.st_mtime if ckpt_stat is not None else None
    }

    return {
        "status": "online",
        "gpu": gpu_info,
        "host": host_info,
        "active_checkpoint": active_checkpoint
    }


@router.get("/system/monitoring")
async def get_system_monitoring():
    return await run_in_threadpool(_collect_system_monitoring)

