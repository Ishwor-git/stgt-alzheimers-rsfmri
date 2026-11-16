"""
Participant-level train / val / test split
-------------------------------------------
Splits on ADNI participant IDs (RID), never on scans, so all visits of a
participant land in the same partition (no identity leakage). Stratified
by class where possible. The split is saved to JSON and reused unchanged,
including for the ADMGCN benchmark (AGENTS.md: identical splits).

Stratification label: each RID's FIRST visit listed in the manifest, so
the manifest should be ordered by visit date.
"""

import json
from pathlib import Path

from sklearn.model_selection import train_test_split


def _rid_labels(records):
    """RID -> label of its first listed visit."""
    labels = {}
    for r in records:
        labels.setdefault(r.rid, r.label)
    return labels


def _split(ids, labels, frac, seed):
    try:
        return train_test_split(ids, labels, test_size=frac, stratify=labels, random_state=seed)
    except ValueError:  # a class too small to stratify
        return train_test_split(ids, labels, test_size=frac, random_state=seed)


def make_subject_split(records, val_frac, test_frac, seed):
    rid_label = _rid_labels(records)
    rids = sorted(rid_label)
    y = [rid_label[r] for r in rids]
    trainval, test, y_trainval, _ = _split(rids, y, test_frac, seed)
    train, val, _, _ = _split(trainval, y_trainval, val_frac / (1 - test_frac), seed)
    return {
        "seed": seed,
        "val_frac": val_frac,
        "test_frac": test_frac,
        "train": sorted(train),
        "val": sorted(val),
        "test": sorted(test),
    }


def load_or_create_split(records, cfg):
    path = Path(cfg.split_path)
    if path.exists():
        split = json.loads(path.read_text())
    else:
        split = make_subject_split(records, cfg.val_frac, cfg.test_frac, cfg.seed)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(split, indent=2))

    parts = [set(split[k]) for k in ("train", "val", "test")]
    if parts[0] & parts[1] or parts[0] & parts[2] or parts[1] & parts[2]:
        raise ValueError(f"{path}: a participant appears in more than one split")
    unknown = {r.rid for r in records} - set().union(*parts)
    if unknown:
        raise ValueError(
            f"{len(unknown)} participants are not in {path}; "
            "delete it to regenerate (this changes the benchmark split)"
        )
    return split


def records_for(records, rids):
    rids = set(rids)
    return [r for r in records if r.rid in rids]
