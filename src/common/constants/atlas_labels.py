"""Regexes that parse atlas label strings into hemisphere / network / region."""

import re

# e.g. 7Networks_LH_Default_pCunPCC_1 -> (LH, Default, pCunPCC)
SCHAEFER_LABEL_RE = re.compile(r"^\d+Networks_(LH|RH)_([A-Za-z]+)(?:_([A-Za-z]+))?_\d+$")

# e.g. HIP-rh -> (HIP, rh)
TIAN_LABEL_RE = re.compile(r"^([A-Za-z]+(?:-[A-Za-z]+)*)-(lh|rh)$")
