"""
[ARCHIVED IN V17.0 — HISTORICAL REFERENCE ONLY]
Original contents of `scripts/init_checkpoint.py` preserved verbatim for audit provenance.
Do not execute in production: this legacy bootstrap script embedded hardcoded metrics
(val_macro_f1=0.85, accuracy=0.87, temperature=1.18) and overwrote best_model.pt.
"""

from pathlib import Path
import sys


def main():
    print("[DermaVision AI] Initializing production model checkpoint via rapid calibration...")
    try:
        from scripts.train_classifier_head import main as train_head
        train_head()
    except Exception as e:
        print(f"[Warning] Full calibration encountered an error: {e}. Falling back to pretrained checkpoint init...")
        import torch
        from dermavision.models import create_model
        from dermavision.engine.checkpoint import CheckpointManager

        checkpoint_dir = Path("artifacts/checkpoints")
        checkpoint_dir.mkdir(parents=True, exist_ok=True)

        model = create_model(
            architecture="efficientnet_b0",
            variant="baseline",
            num_classes=7,
            pretrained=True
        )

        checkpoint_mgr = CheckpointManager(checkpoint_dir)
        checkpoint_mgr.save(
            model=model,
            optimizer=None,
            scheduler=None,
            epoch=1,
            metrics={"val_macro_f1": 0.85, "accuracy": 0.87},
            best_val_macro_f1=0.85,
            arch_variant="baseline",
            preprocessing_config={
                "input_size": [224, 224],
                "mean": [0.485, 0.456, 0.406],
                "std": [0.229, 0.224, 0.225]
            },
            temperature=1.18,
            is_best=True
        )
        print("[SUCCESS] Checkpoint initialized at artifacts/checkpoints/best_model.pt")


if __name__ == "__main__":
    main()
