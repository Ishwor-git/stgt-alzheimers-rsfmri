"""ADNI diagnosis strings -> class index (training data only)."""

# ADNIMERGE uses CN / MCI / Dementia; older tables EMCI / LMCI / AD
LABEL_MAP = {"CN": 0, "NC": 0, "MCI": 1, "EMCI": 1, "LMCI": 1, "AD": 2, "Dementia": 2}
