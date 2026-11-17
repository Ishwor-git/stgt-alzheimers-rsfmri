"""
Classification metrics (Tasks.md section 5)
--------------------------------------------
Accuracy, balanced accuracy, precision, recall (sensitivity), specificity,
F1, macro one-vs-rest AUC-ROC and the confusion matrix, plus per-class
values -- per-class recall/specificity matter most for early (MCI)
detection, where a good macro score can hide a weak class.
"""

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)

from stgt_common.constants.classes import CLASS_NAMES, NUM_CLASSES

LABELS = list(range(NUM_CLASSES))


def specificity_per_class(cm) -> np.ndarray:
    """One-vs-rest specificity TN / (TN + FP) for each class of a confusion matrix."""
    cm = np.asarray(cm, dtype=float)
    total = cm.sum()
    spec = []
    for k in range(cm.shape[0]):
        tp = cm[k, k]
        fn = cm[k].sum() - tp
        fp = cm[:, k].sum() - tp
        tn = total - tp - fn - fp
        spec.append(tn / (tn + fp) if tn + fp > 0 else float("nan"))
    return np.array(spec)


def compute_classification_metrics(y_true, y_pred, y_probs) -> dict:
    """
    Parameters
    ----------
    y_true, y_pred : (n,) class indices
    y_probs        : (n, C) predicted probabilities

    Returns
    -------
    dict of macro averages, confusion matrix and "per_class" values
    """
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    y_probs = np.asarray(y_probs, dtype=float)
    if y_true.size == 0:
        raise ValueError("No samples to evaluate")

    cm = confusion_matrix(y_true, y_pred, labels=LABELS)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=LABELS, zero_division=0
    )
    specificity = specificity_per_class(cm)
    try:
        auc = roc_auc_score(y_true, y_probs, multi_class="ovr", average="macro", labels=LABELS)
    except ValueError:  # a class absent from y_true
        auc = float("nan")

    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "balanced_accuracy": balanced_accuracy_score(y_true, y_pred),
        "precision": float(precision.mean()),
        "recall": float(recall.mean()),
        "specificity": float(np.nanmean(specificity)),
        "f1": float(f1.mean()),
        "auc_roc": auc,
        "confusion_matrix": cm.tolist(),
        "per_class": {
            name: {
                "precision": float(precision[k]),
                "recall": float(recall[k]),
                "specificity": float(specificity[k]),
                "f1": float(f1[k]),
                "support": int(support[k]),
            }
            for k, name in enumerate(CLASS_NAMES)
        },
    }
