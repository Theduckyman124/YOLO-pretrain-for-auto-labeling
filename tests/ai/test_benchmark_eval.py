import pytest

from training.evaluate_checkpoint import evaluate


def test_benchmark_rejects_train_split_before_loading_files():
    with pytest.raises(ValueError, match="val or test"):
        evaluate("missing.pt", "missing.yaml", split="train")
