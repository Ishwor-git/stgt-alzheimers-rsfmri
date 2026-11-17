"""Preprocessed scan file written by the pipeline (bandpass.nf) and read by src/ and app/."""

SCAN_FILENAME = "roi_timeseries_filtered.npz"
NPZ_TIMESERIES_KEY = "roi_timeseries"   # (n_rois, T) float
NPZ_TR_KEY = "tr"                       # seconds, from the DICOM headers
