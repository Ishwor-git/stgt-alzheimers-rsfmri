"""Tests for isolating subjects with Enhanced multi-frame MR DICOMs (synthetic files only)."""

import csv
import struct

import pytest

from src.preprocessing.screening.isolate_enhanced_dicom import (
    ENHANCED_SOP_CLASSES,
    LOG_NAME,
    MR_IMAGE_STORAGE,
    classify,
    isolate,
    main,
    read_sop_class_uid,
)

ENHANCED = "1.2.840.10008.5.1.4.1.1.4.1"


def _element(group, element, vr, value):
    if len(value) % 2:
        value += b"\x00"
    if vr in (b"OB", b"UN", b"SQ"):
        return struct.pack("<HH", group, element) + vr + b"\x00\x00" + struct.pack("<I", len(value)) + value
    return struct.pack("<HH", group, element) + vr + struct.pack("<H", len(value)) + value


def write_dicom(path, sop_class_uid):
    """Preamble + DICM + a minimal file meta group, then one dataset element."""
    meta = (
        _element(0x0002, 0x0001, b"OB", b"\x00\x01")
        + _element(0x0002, 0x0002, b"UI", sop_class_uid.encode())
        + _element(0x0002, 0x0003, b"UI", b"1.2.3.4")
        + _element(0x0002, 0x0010, b"UI", b"1.2.840.10008.1.2.1")
    )
    group_length = _element(0x0002, 0x0000, b"UL", struct.pack("<I", len(meta)))
    body = _element(0x0008, 0x0060, b"CS", b"MR")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x00" * 128 + b"DICM" + group_length + meta + body)


def _implicit(group, element, value):
    if len(value) % 2:
        value += b"\x00"
    return struct.pack("<HHI", group, element, len(value)) + value


def write_minimal_meta_dicom(path, sop_class_uid):
    """Like some Philips exports: file meta has only the transfer syntax (implicit VR LE)."""
    meta = _element(0x0002, 0x0010, b"UI", b"1.2.840.10008.1.2")
    group_length = _element(0x0002, 0x0000, b"UL", struct.pack("<I", len(meta)))
    body = (_implicit(0x0008, 0x0005, b"ISO_IR 100")
            + _implicit(0x0008, 0x0008, b"ORIGINAL\\PRIMARY")
            + _implicit(0x0008, 0x0016, sop_class_uid.encode())
            + _implicit(0x0008, 0x0018, b"1.2.3.4"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x00" * 128 + b"DICM" + group_length + meta + body)


def test_falls_back_to_dataset_sop_class(tmp_path):
    write_minimal_meta_dicom(tmp_path / "m.dcm", MR_IMAGE_STORAGE)
    write_minimal_meta_dicom(tmp_path / "me.dcm", ENHANCED)
    assert read_sop_class_uid(tmp_path / "m.dcm") == MR_IMAGE_STORAGE
    assert read_sop_class_uid(tmp_path / "me.dcm") == ENHANCED


def make_scan(root, subject, date, image, sop_class_uid, n_files=2):
    scan_dir = root / subject / "Resting_State_fMRI" / date / image
    for i in range(n_files):
        write_dicom(scan_dir / f"slice_{i}.dcm", sop_class_uid)
    return scan_dir


@pytest.fixture
def cohort(tmp_path):
    """A: two classic visits; B: one classic + one enhanced visit; C: unreadable .dcm."""
    inp = tmp_path / "ADNI"
    make_scan(inp, "002_S_0001", "2011-01-01", "I1", MR_IMAGE_STORAGE)
    make_scan(inp, "002_S_0001", "2012-01-01", "I2", MR_IMAGE_STORAGE)
    make_scan(inp, "006_S_0002", "2011-02-01", "I3", MR_IMAGE_STORAGE)
    make_scan(inp, "006_S_0002", "2012-02-01", "I4", ENHANCED, n_files=1)
    bad = inp / "010_S_0003" / "Resting_State_fMRI" / "2011-03-01" / "I5" / "x.dcm"
    bad.parent.mkdir(parents=True)
    bad.write_bytes(b"not a dicom")
    return inp, tmp_path / "ADNI_enhanced"


def test_reads_sop_class_uid(tmp_path):
    write_dicom(tmp_path / "e.dcm", ENHANCED)
    write_dicom(tmp_path / "c.dcm", MR_IMAGE_STORAGE)
    assert read_sop_class_uid(tmp_path / "e.dcm") == ENHANCED
    assert read_sop_class_uid(tmp_path / "c.dcm") == MR_IMAGE_STORAGE


def test_unreadable_files_return_none(tmp_path):
    (tmp_path / "short.dcm").write_bytes(b"\x00" * 10)
    (tmp_path / "nomagic.dcm").write_bytes(b"\x00" * 200)
    assert read_sop_class_uid(tmp_path / "short.dcm") is None
    assert read_sop_class_uid(tmp_path / "nomagic.dcm") is None
    assert read_sop_class_uid(tmp_path / "missing.dcm") is None


def test_classify():
    assert all(classify(uid) == "enhanced" for uid in ENHANCED_SOP_CLASSES)
    assert classify(MR_IMAGE_STORAGE) == "classic"
    assert classify("1.2.840.10008.5.1.4.1.1.7") == "other"
    assert classify(None) == "unknown"


def test_dry_run_flags_subject_and_moves_nothing(cohort):
    inp, quar = cohort
    records, flagged, moved, conflicts = isolate(inp, quar, apply=False)
    assert len(records) == 5
    assert [d.name for d in flagged] == ["006_S_0002"]
    assert moved == [] and conflicts == []
    assert (inp / "006_S_0002").is_dir() and not quar.exists()
    kinds = {r["scan_dir"].name: r["kind"] for r in records}
    assert kinds == {"I1": "classic", "I2": "classic", "I3": "classic", "I4": "enhanced", "I5": "unknown"}


def test_apply_moves_whole_subject_and_logs(cohort):
    inp, quar = cohort
    _, _, moved, conflicts = isolate(inp, quar, apply=True)
    assert conflicts == [] and len(moved) == 1
    assert not (inp / "006_S_0002").exists()
    # both visits moved, the classic one included
    assert (quar / "006_S_0002" / "Resting_State_fMRI" / "2011-02-01" / "I3").is_dir()
    assert (quar / "006_S_0002" / "Resting_State_fMRI" / "2012-02-01" / "I4").is_dir()
    # untouched subjects, including the unreadable one
    assert (inp / "002_S_0001").is_dir() and (inp / "010_S_0003").is_dir()
    with open(quar / LOG_NAME, newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["subject"] == "006_S_0002"
    assert rows[0]["enhanced_scans"] == "Resting_State_fMRI/2012-02-01/I4"
    assert rows[0]["sop_classes"] == ENHANCED


def test_refuses_quarantine_inside_input(cohort):
    inp, _ = cohort
    with pytest.raises(ValueError):
        isolate(inp, inp / "quarantine", apply=True)
    assert main(["--input", str(inp), "--quarantine", str(inp / "q"), "--apply"]) == 2
    assert (inp / "006_S_0002").is_dir()


def test_existing_destination_is_a_conflict(cohort):
    inp, quar = cohort
    (quar / "006_S_0002").mkdir(parents=True)
    _, _, moved, conflicts = isolate(inp, quar, apply=True)
    assert moved == [] and len(conflicts) == 1
    assert (inp / "006_S_0002").is_dir()
    assert main(["--input", str(inp), "--quarantine", str(quar), "--apply"]) == 1


def test_symlinked_subject_moves_the_link_not_the_data(tmp_path):
    real = tmp_path / "ADNI_data"
    make_scan(real, "006_S_0002", "2012-02-01", "I4", ENHANCED, n_files=1)
    farm = tmp_path / "farm"
    farm.mkdir()
    (farm / "006_S_0002").symlink_to(real / "006_S_0002")
    quar = tmp_path / "quarantine"
    _, flagged, moved, _ = isolate(farm, quar, apply=True)
    assert len(flagged) == 1 and len(moved) == 1
    assert (quar / "006_S_0002").is_symlink()
    assert not (farm / "006_S_0002").exists()
    assert (real / "006_S_0002" / "Resting_State_fMRI").is_dir()  # data untouched


def test_cli_dry_run(cohort, capsys):
    inp, quar = cohort
    assert main(["--input", str(inp), "--quarantine", str(quar)]) == 0
    out = capsys.readouterr().out
    assert "enhanced: 006_S_0002" in out and "dry run" in out
    assert not quar.exists()
