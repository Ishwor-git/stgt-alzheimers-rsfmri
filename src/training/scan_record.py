"""
One rs-fMRI scan (one ADNI visit) and its metadata.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScanRecord:
    scan_id: str   # folder name under data_dir
    rid: str       # ADNI participant ID -- splits are made on this
    label: int     # 0=NC, 1=MCI, 2=AD at this visit
    tr: float      # repetition time in seconds
