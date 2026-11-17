"""Upload response: the new scan plus earlier scans with identical content."""

from .scan_out import ScanOut


class ScanUploadOut(ScanOut):
    duplicate_scan_ids: list[int]
