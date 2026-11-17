"""
ROI label lookup
-----------------
Replaces the old hard-coded placeholder names in GB-IG (which labelled
arbitrary indices as "Hippocampus", "PCC", ...). Labels are read from the
official atlas label files, cortex first, then subcortex -- the same order
the parcellation step uses:

    Schaefer-200 7-network : 7Networks_LH_Default_pCunPCC_1 -> LH / Default / pCunPCC
    Tian S1 subcortex      : HIP-rh                         -> RH / Subcortex / HIP

Without label files, `RoiAtlas.placeholder` gives generic ROI_<i> names and
warns; it never invents clinical names.
"""

import warnings
from pathlib import Path

from ..common.constants.atlas_labels import SCHAEFER_LABEL_RE, TIAN_LABEL_RE
from .roi_info import RoiInfo


def parse_label(index: int, label: str) -> RoiInfo:
    m = SCHAEFER_LABEL_RE.match(label)
    if m:
        hemi, network, region = m.groups()
        return RoiInfo(index, label, hemi, network, region)
    m = TIAN_LABEL_RE.match(label)
    if m:
        region, hemi = m.groups()
        return RoiInfo(index, label, hemi.upper(), "Subcortex", region)
    return RoiInfo(index, label, None, "Unknown", None)


def read_label_file(path) -> list:
    """
    One label per line. Picks the Schaefer token ('*Networks_*') or, for
    plain label lists such as Tian's, the first non-numeric token.
    """
    labels = []
    for line in Path(path).read_text().splitlines():
        tokens = line.split()
        if not tokens:
            continue
        label = next((t for t in tokens if "Networks_" in t), None)
        if label is None:
            label = next((t for t in tokens if not t.replace(".", "").isdigit()), None)
        if label is not None:
            labels.append(label)
    if not labels:
        raise ValueError(f"No labels found in {path}")
    return labels


class RoiAtlas:
    """Index -> RoiInfo. Order: cortical labels first, then subcortical."""

    def __init__(self, labels, is_placeholder: bool = False):
        self.rois = [parse_label(i, lab) for i, lab in enumerate(labels)]
        self.is_placeholder = is_placeholder

    @classmethod
    def from_files(cls, cortex_labels, subcortex_labels=None):
        labels = read_label_file(cortex_labels)
        if subcortex_labels is not None:
            labels += read_label_file(subcortex_labels)
        return cls(labels)

    @classmethod
    def placeholder(cls, n_rois: int):
        warnings.warn(
            "No atlas labels provided; using generic ROI_<i> names. "
            "Explanations cannot be checked against AD biomarkers.",
            stacklevel=2,
        )
        return cls([f"ROI_{i}" for i in range(n_rois)], is_placeholder=True)

    def __len__(self):
        return len(self.rois)

    def __getitem__(self, idx) -> RoiInfo:
        return self.rois[idx]

    def networks(self):
        return [r.network for r in self.rois]
