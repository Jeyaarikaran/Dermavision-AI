from pathlib import Path
import pytest
from dermavision.config import load_data_config, ConfigurationError, DataConfig

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_load_data_config_valid():
    """Verifies that configs/data.yaml loads and validates cleanly."""
    config = load_data_config(PROJECT_ROOT / "configs" / "data.yaml")
    assert isinstance(config, DataConfig)
    assert config.dataset.name == "HAM10000_ISIC2019_Unified"
    assert config.classes.canonical_order == ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
    assert len(config.classes.mapping) == 7
    assert config.split.train_ratio + config.split.val_ratio + config.split.test_ratio == pytest.approx(1.0)

def test_load_data_config_missing_file():
    """Verifies clear error on nonexistent configuration file."""
    with pytest.raises(ConfigurationError) as exc_info:
        load_data_config("nonexistent/path/data.yaml")
    assert "Configuration file not found" in str(exc_info.value)

def test_invalid_split_ratios(tmp_path: Path):
    """Verifies rejection of split ratios that do not sum to 1.0."""
    invalid_yaml = tmp_path / "invalid_split.yaml"
    invalid_yaml.write_text("""
dataset:
  name: "HAM10000"
  raw_dir: "data/raw"
  metadata_filename: "meta.csv"
  image_dirs: ["data/raw/images"]
  processed_dir: "data/processed"
  manifest_dir: "data/processed/manifests"
  report_dir: "data/processed/reports"
schema:
  image_id_col: "image_id"
  lesion_id_col: "lesion_id"
  label_col: "dx"
classes:
  canonical_order: ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
  mapping: {akiec: 0, bcc: 1, bkl: 2, df: 3, mel: 4, nv: 5, vasc: 6}
split:
  train_ratio: 0.50
  val_ratio: 0.20
  test_ratio: 0.10  # Sum is 0.80, not 1.0
preprocessing:
  image_size: [224, 224]
""")
    with pytest.raises(ConfigurationError) as exc_info:
        load_data_config(invalid_yaml)
    assert "Split ratios must sum to 1.0" in str(exc_info.value)

def test_mismatched_class_order(tmp_path: Path):
    """Verifies rejection when canonical_order does not match mapping keys."""
    invalid_yaml = tmp_path / "invalid_classes.yaml"
    invalid_yaml.write_text("""
dataset:
  name: "HAM10000"
  raw_dir: "data/raw"
  metadata_filename: "meta.csv"
  image_dirs: ["data/raw/images"]
  processed_dir: "data/processed"
  manifest_dir: "data/processed/manifests"
  report_dir: "data/processed/reports"
schema:
  image_id_col: "image_id"
  lesion_id_col: "lesion_id"
  label_col: "dx"
classes:
  canonical_order: ["akiec", "bcc", "bkl"]
  mapping: {akiec: 0, bcc: 1, bkl: 2, df: 3, mel: 4, nv: 5, vasc: 6}
split:
  train_ratio: 0.70
  val_ratio: 0.15
  test_ratio: 0.15
preprocessing:
  image_size: [224, 224]
""")
    with pytest.raises(ConfigurationError) as exc_info:
        load_data_config(invalid_yaml)
    assert "Mismatch between canonical_order and mapping keys" in str(exc_info.value)


def test_permuted_class_mapping_indices_rejected(tmp_path: Path):
    """Verifies rejection when mapping indices disagree with canonical_order positions."""
    invalid_yaml = tmp_path / "permuted_classes.yaml"
    invalid_yaml.write_text("""
dataset:
  name: "HAM10000"
  raw_dir: "data/raw"
  metadata_filename: "meta.csv"
  image_dirs: ["data/raw/images"]
  processed_dir: "data/processed"
  manifest_dir: "data/processed/manifests"
  report_dir: "data/processed/reports"
schema:
  image_id_col: "image_id"
  lesion_id_col: "lesion_id"
  label_col: "dx"
classes:
  canonical_order: ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
  mapping: {akiec: 1, bcc: 0, bkl: 2, df: 3, mel: 4, nv: 5, vasc: 6}
split:
  train_ratio: 0.70
  val_ratio: 0.15
  test_ratio: 0.15
preprocessing:
  image_size: [224, 224]
""")
    with pytest.raises(ConfigurationError) as exc_info:
        load_data_config(invalid_yaml)
    assert "must match canonical_order positions" in str(exc_info.value)

