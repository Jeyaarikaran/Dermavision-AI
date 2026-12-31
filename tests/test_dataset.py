from dermavision.data.dataset import HAM10000Dataset
from dermavision.data.transforms import get_eval_transforms

def test_dataset_initialization(mock_data_config, synthetic_images, synthetic_metadata):
    """Verifies that HAM10000Dataset loads samples and maps integer targets."""
    img_dir, image_ids = synthetic_images
    meta_path, df = synthetic_metadata

    dataset = HAM10000Dataset(
        df=df,
        config=mock_data_config
    )

    # All 30 synthetic images should be indexed
    assert len(dataset) == 30

    # Retrieve first sample
    img, target, meta = dataset[0]
    assert isinstance(target, int)
    assert 0 <= target < 7
    assert "image_id" in meta
    assert "lesion_id" in meta
    assert meta["image_id"] in image_ids

def test_dataset_with_transforms(mock_data_config, synthetic_metadata):
    """Verifies that dataset applies evaluation transforms cleanly."""
    _, df = synthetic_metadata
    transform = get_eval_transforms(mock_data_config.preprocessing)

    dataset = HAM10000Dataset(
        df=df,
        config=mock_data_config,
        transform=transform
    )

    img, target, meta = dataset[0]
    assert img is not None
    if hasattr(img, "shape"):
        assert tuple(img.shape) == (3, 224, 224)

