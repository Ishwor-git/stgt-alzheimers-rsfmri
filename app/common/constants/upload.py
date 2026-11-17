"""Upload validation limits (backend only). Size cap in MB is a setting (max_upload_mb)."""

import re

UPLOAD_EXTENSION = ".npz"
MAX_UNCOMPRESSED_MB = 100     # npz is a zip: guards against decompression bombs
MAX_VOLUMES = 4000            # ADNI-3 multiband ~ 1000 volumes; bounds compute
MIN_TR_S = 0.3                # plausible fMRI repetition time range (seconds)
MAX_TR_S = 10.0
# Pseudonymous IDs only (e.g. ADNI RID "0123" or "130_S_4589"); no spaces, so no free-text names
SUBJECT_LABEL_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
