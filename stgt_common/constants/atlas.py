"""Atlas: Schaefer-200 7-network cortex + Tian S1 subcortex (shared by src/ and app/)."""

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

# Atlas resource files (in src/preprocessing/pipeline/resources/)
ATLAS_CORTEX_NIFTI = "Schaefer2018_200Parcels_7Networks_order_FSLMNI152_2mm.nii.gz"
ATLAS_CORTEX_LABELS = "Schaefer2018_200Parcels_7Networks_order.txt"
ATLAS_SUBCORTEX_NIFTI = "Tian_Subcortex_S1_3T.nii.gz"
ATLAS_SUBCORTEX_LABELS = "Tian_Subcortex_S1_3T_label.txt"
