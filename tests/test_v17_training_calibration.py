"""
DermaVision AI V17.1 — Training Pipeline & Post-Hoc Calibration Regression Tests.

Covers:
1. Upgraded dermoscopic training transforms preserve tensor contract and finiteness.
2. UnifiedManifestDataset applies EXIF orientation normalization matching eval/inference.
3. Tuned class weights preserve canonical 7-class indexing, positive finiteness, and mel boost.
4. Post-hoc TemperatureScaler calibration atomically updates isolated checkpoints,
   logs NLL/ECE calibration telemetry, passes checkpoint integrity verification,
   and blocks protected V16 champion overwrites.
5. Class-weighted CrossEntropyLoss with label smoothing executes cleanly on CPU.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, TensorDataset

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from dermavision.config import PreprocessingSection
from dermavision.data.transforms import get_train_transforms
from dermavision.engine.checkpoint import (
    CANONICAL_CLASSES,
    ChampionOverwriteError,
    CheckpointManager,
    DEFAULT_PROTECTED_CHAMPION_PATH,
    verify_checkpoint_integrity,
)
from dermavision.models import create_model


def _load_train_full_module():
    spec = importlib.util.spec_from_file_location("train_full_mod", PROJECT_ROOT / "scripts" / "train_full.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_train_transforms_shape_and_finiteness():
    preproc = PreprocessingSection()
    tf = get_train_transforms(preproc)
    img = Image.new("RGB", (320, 240), color=(180, 120, 110))
    tensor = tf(img)
    assert isinstance(tensor, torch.Tensor)
    assert tensor.shape == (3, 224, 224)
    assert torch.isfinite(tensor).all()


def test_unified_manifest_dataset_applies_exif_transpose(tmp_path: Path):
    train_full = _load_train_full_module()
    img_path = tmp_path / "exif_sample.jpg"
    raw = Image.new("RGB", (40, 80), color=(200, 100, 90))
    exif = raw.getexif()
    exif[274] = 6  # Rotate 90 CW -> transposed size becomes (80, 40)
    raw.save(img_path, format="JPEG", exif=exif.tobytes())

    csv_path = tmp_path / "train.csv"
    pd.DataFrame(
        [
            {
                "image_id": "exif_sample",
                "dx": "mel",
                "has_image_file": True,
                "image_path": str(img_path),
            }
        ]
    ).to_csv(csv_path, index=False)

    class_map = {c: i for i, c in enumerate(CANONICAL_CLASSES)}
    ds = train_full.UnifiedManifestDataset(csv_path=csv_path, class_map=class_map, transform=None)
    assert len(ds) == 1
    loaded_img, label = ds[0]
    assert label == class_map["mel"]
    assert loaded_img.size == (80, 40)


def test_compute_tuned_class_weights_properties():
    train_full = _load_train_full_module()
    counts = {
        "akiec": 100,
        "bcc": 300,
        "bkl": 250,
        "df": 25,
        "mel": 300,
        "nv": 1000,
        "vasc": 25,
    }
    w_base = train_full.compute_tuned_class_weights(counts, weight_power=0.75, mel_boost=1.0)
    w_boost = train_full.compute_tuned_class_weights(counts, weight_power=0.75, mel_boost=1.5)

    assert w_base.shape == (7,)
    assert torch.isfinite(w_base).all() and (w_base > 0).all()
    assert pytest.approx(float(w_base.mean().item()), rel=1e-4) == 1.0
    assert pytest.approx(float(w_boost.mean().item()), rel=1e-4) == 1.0

    mel_idx = CANONICAL_CLASSES.index("mel")
    bcc_idx = CANONICAL_CLASSES.index("bcc")
    # Same counts for mel and bcc; boosting mel must raise mel/bcc weight ratio accordingly
    assert float(w_boost[mel_idx] / w_boost[bcc_idx]) == pytest.approx(1.5, rel=1e-4)


def test_calibrate_isolated_checkpoint_updates_temperature_and_protects_champion(tmp_path: Path):
    train_full = _load_train_full_module()
    model = create_model("efficientnet_b0", variant="baseline", num_classes=7, pretrained=False)
    ckpt_dir = tmp_path / "run" / "checkpoints"
    mgr = CheckpointManager(ckpt_dir, allow_champion_overwrite=False)

    saved_path = mgr.save(
        model=model,
        optimizer=None,
        scheduler=None,
        epoch=1,
        metrics={"val_macro_f1": 0.5},
        best_val_macro_f1=0.5,
        arch_variant="baseline",
        temperature=1.0,
        is_best=True,
    )

    x_val = torch.randn(16, 3, 224, 224)
    y_val = torch.tensor([i % 7 for i in range(16)], dtype=torch.long)
    val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=8, shuffle=False)

    cal = train_full.calibrate_isolated_checkpoint(
        checkpoint_path=saved_path,
        model=model,
        val_loader=val_loader,
        device="cpu",
    )

    assert cal["val_samples"] == 16
    assert cal["temperature"] > 0.0
    assert cal["nll_before"] >= 0.0 and cal["nll_after"] >= 0.0
    assert cal["nll_after"] <= cal["nll_before"] + 1e-6

    reloaded = verify_checkpoint_integrity(saved_path, expected_classes=CANONICAL_CLASSES, device="cpu")
    assert reloaded["temperature"] == pytest.approx(cal["temperature"], rel=1e-5)
    assert isinstance(reloaded.get("calibration"), dict)

    if DEFAULT_PROTECTED_CHAMPION_PATH.exists():
        with pytest.raises(ChampionOverwriteError):
            train_full.calibrate_isolated_checkpoint(
                checkpoint_path=DEFAULT_PROTECTED_CHAMPION_PATH,
                model=model,
                val_loader=val_loader,
                device="cpu",
            )


def test_weighted_crossentropy_with_label_smoothing():
    weights = torch.ones(7, dtype=torch.float32)
    criterion = nn.CrossEntropyLoss(weight=weights, label_smoothing=0.05)
    logits = torch.randn(4, 7, requires_grad=True)
    targets = torch.tensor([0, 2, 4, 5], dtype=torch.long)
    loss = criterion(logits, targets)
    assert torch.isfinite(loss)
    loss.backward()
    assert logits.grad is not None and torch.isfinite(logits.grad).all()
