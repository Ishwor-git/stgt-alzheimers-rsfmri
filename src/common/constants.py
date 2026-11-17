"""Shared constants for the STGT project."""

import re

# ---------------------------------------------------------------------
# Classes
# ---------------------------------------------------------------------
CLASS_NAMES = ["NC", "MCI", "AD"]
NUM_CLASSES = len(CLASS_NAMES)

# ADNI diagnosis strings -> class index
# (ADNIMERGE uses CN / MCI / Dementia; older tables EMCI / LMCI / AD)
LABEL_MAP = {"CN": 0, "NC": 0, "MCI": 1, "EMCI": 1, "LMCI": 1, "AD": 2, "Dementia": 2}

# Attached to every prediction / explanation output (AGENTS.md guardrail:
# outputs must never be presented as a medical diagnosis).
DISCLAIMER = (
    "Research prototype output for academic study only. This is NOT a medical "
    "diagnosis and must not be used for clinical decision-making."
)

# ---------------------------------------------------------------------
# Atlas labels (Schaefer-200 7-network cortex + Tian S1 subcortex)
# ---------------------------------------------------------------------
NETWORK_FULL_NAMES = {
    "Vis": "Visual",
    "SomMot": "Somatomotor",
    "DorsAttn": "Dorsal Attention",
    "SalVentAttn": "Salience / Ventral Attention",
    "Limbic": "Limbic",
    "Cont": "Frontoparietal Control",
    "Default": "Default Mode",
    "Subcortex": "Subcortex",
}

# e.g. 7Networks_LH_Default_pCunPCC_1 -> (LH, Default, pCunPCC)
SCHAEFER_LABEL_RE = re.compile(r"^\d+Networks_(LH|RH)_([A-Za-z]+)(?:_([A-Za-z]+))?_\d+$")

# e.g. HIP-rh -> (HIP, rh)
TIAN_LABEL_RE = re.compile(r"^([A-Za-z]+(?:-[A-Za-z]+)*)-(lh|rh)$")

# TrainConfig fields that define the STGTModel architecture (used to rebuild it from a checkpoint)
MODEL_CONFIG_KEYS = (
    "gat_hidden",
    "d_model",
    "gat_heads",
    "transformer_heads",
    "transformer_layers",
    "transformer_ff",
    "classifier_hidden",
    "dropout",
    "proj_dim",
)

# Lifecycle of a prediction job (backend)
PREDICTION_STATUS_QUEUED = "queued"
PREDICTION_STATUS_RUNNING = "running"
PREDICTION_STATUS_DONE = "done"
PREDICTION_STATUS_FAILED = "failed"
PREDICTION_STATUSES = (
    PREDICTION_STATUS_QUEUED,
    PREDICTION_STATUS_RUNNING,
    PREDICTION_STATUS_DONE,
    PREDICTION_STATUS_FAILED,
)

# Atlas resource files (in src/preprocessing/pipeline/resources/)
ATLAS_CORTEX_NIFTI = "Schaefer2018_200Parcels_7Networks_order_FSLMNI152_2mm.nii.gz"
ATLAS_CORTEX_LABELS = "Schaefer2018_200Parcels_7Networks_order.txt"
ATLAS_SUBCORTEX_NIFTI = "Tian_Subcortex_S1_3T.nii.gz"
ATLAS_SUBCORTEX_LABELS = "Tian_Subcortex_S1_3T_label.txt"
