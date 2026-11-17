from dataclasses import replace

import pytest

from src.training.config import TrainConfig
from src.training.scan_record import ScanRecord
from src.training.split import load_or_create_split, make_subject_split, records_for


def make_records(n=30, visits=2):
    return [ScanRecord(f"S{i}_v{v}", f"S{i}", i % 3, 3.0) for i in range(n) for v in range(visits)]


def test_partitions_disjoint_and_complete():
    records = make_records()
    split = make_subject_split(records, 0.15, 0.15, seed=0)
    train, val, test = (set(split[k]) for k in ("train", "val", "test"))
    assert not (train & val or train & test or val & test)
    assert train | val | test == {r.rid for r in records}


def test_split_is_deterministic():
    records = make_records()
    assert make_subject_split(records, 0.15, 0.15, 0) == make_subject_split(records, 0.15, 0.15, 0)


def test_all_visits_of_a_participant_stay_together():
    records = make_records(visits=3)
    split = make_subject_split(records, 0.15, 0.15, seed=0)
    for part in ("train", "val", "test"):
        recs = records_for(records, split[part])
        assert len(recs) == 3 * len(split[part])


def test_saved_split_is_reused(tmp_path):
    records = make_records()
    cfg = TrainConfig(split_path=str(tmp_path / "split.json"))
    first = load_or_create_split(records, cfg)
    assert (tmp_path / "split.json").exists()
    assert load_or_create_split(records, replace(cfg, seed=99)) == first


def test_unknown_participant_raises(tmp_path):
    cfg = TrainConfig(split_path=str(tmp_path / "split.json"))
    load_or_create_split(make_records(), cfg)
    extra = make_records() + [ScanRecord("NEW_v0", "NEW", 0, 3.0)]
    with pytest.raises(ValueError):
        load_or_create_split(extra, cfg)
