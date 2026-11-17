import numpy as np
import pytest

from src.evaluation.metrics import compute_classification_metrics, specificity_per_class


def test_specificity_hand_computed():
    cm = np.array([[5, 1, 0],
                   [2, 6, 2],
                   [0, 1, 3]])  # 20 samples
    # class 0: TN 12, FP 2 | class 1: TN 8, FP 2 | class 2: TN 14, FP 2
    np.testing.assert_allclose(specificity_per_class(cm), [12 / 14, 8 / 10, 14 / 16])


def test_perfect_predictions():
    y = [0, 1, 2, 0, 1, 2]
    probs = np.eye(3)[y]
    m = compute_classification_metrics(y, y, probs)
    assert m["accuracy"] == 1.0
    assert m["balanced_accuracy"] == 1.0
    assert m["specificity"] == 1.0
    assert m["auc_roc"] == 1.0
    assert m["per_class"]["MCI"]["recall"] == 1.0
    assert m["per_class"]["AD"]["support"] == 2


def test_empty_input_raises():
    with pytest.raises(ValueError):
        compute_classification_metrics([], [], np.zeros((0, 3)))
