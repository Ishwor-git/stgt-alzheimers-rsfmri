"""
Isolate subjects with Enhanced (multi-frame) MR DICOMs
------------------------------------------------------
Some ADNI rs-fMRI scans (Philips Ingenia / Achieva) are stored as a single
Enhanced MR DICOM holding every frame. DETECT_SLICE_ORDER only reads
top-level tags, so these scans fail ("RepetitionTime missing") and, with the
pipeline's retry strategy, abort the whole Nextflow run.

Until multi-frame support exists, this script finds every subject with at
least one such scan and moves the whole subject folder (all visits) out of
the pipeline input into a quarantine folder:

    python3 src/preprocessing/screening/isolate_enhanced_dicom.py \
        --input data/ADNI_data --quarantine data/ADNI_enhanced           # dry run
    python3 src/preprocessing/screening/isolate_enhanced_dicom.py \
        --input data/ADNI_data --quarantine data/ADNI_enhanced --apply   # move

Standard library only (no pydicom), so it runs with any python3. Detection
reads the SOP Class UID of one file per scan directory: the Media Storage
SOP Class UID (0002,0002) from the file meta group, or, when a scanner leaves
it out, the dataset's (0008,0016).

Layout assumptions match main.nf: a scan directory is a folder containing
*.dcm files, and the subject folder is three levels above it.
Every move is appended to <quarantine>/isolated_subjects.csv.
"""

import argparse
import csv
import os
import shutil
import struct
import sys
from datetime import datetime, timezone
from pathlib import Path

MR_IMAGE_STORAGE = "1.2.840.10008.5.1.4.1.1.4"
ENHANCED_SOP_CLASSES = {
    "1.2.840.10008.5.1.4.1.1.4.1": "Enhanced MR Image Storage",
    "1.2.840.10008.5.1.4.1.1.4.3": "Enhanced MR Color Image Storage",
    "1.2.840.10008.5.1.4.1.1.4.4": "Legacy Converted Enhanced MR Image Storage",
}

IMPLICIT_LITTLE_ENDIAN = "1.2.840.10008.1.2"
BIG_ENDIAN_SYNTAX = "1.2.840.10008.1.2.2"
DEFLATED_SYNTAX = "1.2.840.10008.1.2.1.99"

# Explicit-VR elements whose length is a 4-byte field after 2 reserved bytes.
_LONG_VRS = {b"OB", b"OD", b"OF", b"OL", b"OV", b"OW", b"SQ", b"UC", b"UN", b"UR", b"UT"}
_MAX_META_ELEMENTS = 64
_MAX_META_VALUE = 1 << 16

LOG_NAME = "isolated_subjects.csv"
LOG_FIELDS = ["timestamp", "subject", "original_path", "quarantine_path",
              "enhanced_scans", "sop_classes"]


def _uid(value):
    return value.rstrip(b"\x00 ").decode("ascii", errors="replace")


def _read_element(fh, implicit):
    """(group, element, value) of the next little-endian element, or None at EOF / undefined length."""
    header = fh.read(8)
    if len(header) < 8:
        return None
    group, element = struct.unpack("<HH", header[:4])
    if implicit:
        length = struct.unpack("<I", header[4:8])[0]
    elif header[4:6] in _LONG_VRS:
        extra = fh.read(4)
        if len(extra) < 4:
            return None
        length = struct.unpack("<I", extra)[0]
    else:
        length = struct.unpack("<H", header[6:8])[0]
    if length > _MAX_META_VALUE:  # also rejects undefined length (0xFFFFFFFF)
        return None
    value = fh.read(length)
    if len(value) < length:
        return None
    return group, element, value


def read_sop_class_uid(path):
    """
    SOP Class UID of a DICOM file, or None if it cannot be read. Uses the
    Media Storage SOP Class UID (0002,0002) when present; some scanners write
    a minimal file meta without it, so the dataset's (0008,0016) is the
    fallback (implicit or explicit VR little endian).
    """
    try:
        with open(path, "rb") as fh:
            head = fh.read(132)
            if len(head) < 132 or head[128:132] != b"DICM":
                return None
            transfer_syntax = None
            for _ in range(_MAX_META_ELEMENTS):
                start = fh.tell()
                item = _read_element(fh, implicit=False)
                if item is None:
                    return None
                group, element, value = item
                if group != 0x0002:
                    fh.seek(start)  # first dataset element: re-read it below
                    break
                if element == 0x0002:
                    return _uid(value)
                if element == 0x0010:
                    transfer_syntax = _uid(value)
            else:
                return None

            if transfer_syntax in (BIG_ENDIAN_SYNTAX, DEFLATED_SYNTAX):
                return None
            implicit = transfer_syntax == IMPLICIT_LITTLE_ENDIAN
            for _ in range(_MAX_META_ELEMENTS):
                item = _read_element(fh, implicit)
                if item is None:
                    return None
                group, element, value = item
                if (group, element) == (0x0008, 0x0016):
                    return _uid(value)
                if group > 0x0008 or (group == 0x0008 and element > 0x0016):
                    return None
    except OSError:
        return None
    return None


def classify(uid):
    """'enhanced', 'classic', 'unknown' (not readable) or 'other' (any other SOP class)."""
    if uid is None:
        return "unknown"
    if uid in ENHANCED_SOP_CLASSES:
        return "enhanced"
    if uid == MR_IMAGE_STORAGE:
        return "classic"
    return "other"


def find_scan_dirs(input_dir):
    """Folders containing *.dcm files (symlinks followed), sorted."""
    scan_dirs = []
    for root, _dirs, files in os.walk(input_dir, followlinks=True):
        if any(name.endswith(".dcm") for name in files):
            scan_dirs.append(Path(root))
    return sorted(scan_dirs)


def scan_inventory(input_dir):
    """One record per scan directory: subject, its folder, file count, SOP class and kind."""
    records = []
    for scan_dir in find_scan_dirs(input_dir):
        dcm_files = sorted(p for p in scan_dir.iterdir() if p.name.endswith(".dcm"))
        uid = read_sop_class_uid(dcm_files[0])
        subject_dir = scan_dir.parent.parent.parent
        records.append({
            "scan_dir": scan_dir,
            "subject": subject_dir.name,
            "subject_dir": subject_dir,
            "n_files": len(dcm_files),
            "sop_class_uid": uid,
            "kind": classify(uid),
        })
    return records


def enhanced_subjects(records):
    """{subject_dir: [records of its enhanced scans]} for subjects with any enhanced scan."""
    flagged = {}
    for rec in records:
        if rec["kind"] == "enhanced":
            flagged.setdefault(rec["subject_dir"], []).append(rec)
    return flagged


def check_quarantine(input_dir, quarantine_dir):
    """Refuse a quarantine folder inside (or equal to) the input, where the pipeline still sees it."""
    inp = Path(input_dir).resolve()
    quar = Path(quarantine_dir).resolve()
    if quar == inp or inp in quar.parents:
        raise ValueError(f"quarantine {quar} must not be inside the input folder {inp}")


def _append_log(quarantine_dir, rows):
    log_path = Path(quarantine_dir) / LOG_NAME
    new_file = not log_path.exists()
    with open(log_path, "a", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=LOG_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)


def isolate(input_dir, quarantine_dir, apply=False):
    """
    Find subjects with enhanced scans and, when apply is True, move each subject
    folder to <quarantine>/<path relative to input>. Returns (records, flagged, moved, conflicts).
    """
    check_quarantine(input_dir, quarantine_dir)
    input_dir = Path(input_dir)
    records = scan_inventory(input_dir)
    flagged = enhanced_subjects(records)
    moved, conflicts, log_rows = [], [], []
    if not apply:
        return records, flagged, moved, conflicts

    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for subject_dir, scans in sorted(flagged.items()):
        dest = Path(quarantine_dir) / subject_dir.relative_to(input_dir)
        if dest.exists() or dest.is_symlink():
            conflicts.append((subject_dir, dest))
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(subject_dir), str(dest))  # moves a symlink itself, not its target
        moved.append((subject_dir, dest))
        log_rows.append({
            "timestamp": stamp,
            "subject": subject_dir.name,
            "original_path": os.path.abspath(subject_dir),
            "quarantine_path": os.path.abspath(dest),
            "enhanced_scans": ";".join(str(r["scan_dir"].relative_to(subject_dir)) for r in scans),
            "sop_classes": ";".join(sorted({r["sop_class_uid"] for r in scans})),
        })
    if log_rows:
        _append_log(quarantine_dir, log_rows)
    return records, flagged, moved, conflicts


def _print_report(records, flagged, moved, conflicts, apply):
    print(f"{'kind':<9} {'subject':<14} {'files':>6}  scan dir")
    for rec in records:
        print(f"{rec['kind']:<9} {rec['subject']:<14} {rec['n_files']:>6}  {rec['scan_dir']}")
    subjects = {rec["subject_dir"] for rec in records}
    unknown = [rec for rec in records if rec["kind"] in ("unknown", "other")]
    print()
    print(f"scans: {len(records)}  subjects: {len(subjects)}  "
          f"subjects with enhanced scans: {len(flagged)}  unknown/other scans: {len(unknown)}")
    for subject_dir in sorted(flagged):
        print(f"  enhanced: {subject_dir.name}")
    if not apply:
        print("dry run: nothing moved (add --apply to move these subjects)")
        return
    for src, dest in moved:
        print(f"  moved {src} -> {dest}")
    for src, dest in conflicts:
        print(f"  NOT moved (destination exists): {src} -> {dest}", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Move subjects with Enhanced multi-frame MR DICOMs out of the pipeline input.")
    parser.add_argument("--input", required=True, help="pipeline input folder, e.g. data/ADNI_data")
    parser.add_argument("--quarantine", required=True,
                        help="folder outside the input to move subjects into, e.g. data/ADNI_enhanced")
    parser.add_argument("--apply", action="store_true", help="actually move (default: dry run)")
    args = parser.parse_args(argv)

    try:
        records, flagged, moved, conflicts = isolate(args.input, args.quarantine, args.apply)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    _print_report(records, flagged, moved, conflicts, args.apply)
    return 1 if conflicts else 0


if __name__ == "__main__":
    sys.exit(main())
