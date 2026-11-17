# Pipeline resources

Fixed reference files used by the preprocessing pipeline and the model. They are
committed (not downloaded at run time) so that every run uses exactly these bytes
(AGENTS.md: fixed atlas, reproducibility). Verify with:

```
sha256sum -c <<'EOF'
474accdd951ecf80624cd445a1cb07a3caf93bb581bf55588da6f6e63189f2e7  Schaefer2018_200Parcels_7Networks_order_FSLMNI152_2mm.nii.gz
42927810db2d272189c63c08927f8b2b4c9eac402f26e08e80d5ce70e7dd29f9  Schaefer2018_200Parcels_7Networks_order.txt
10944802164eacfad3fe58276b2d0e952721412319e127cf8acdc470d9c8f346  Tian_Subcortex_S1_3T.nii.gz
f8dc7acae3483952d41d49b9145b4d13c5bc28da1c410114a561a5efda55db8c  Tian_Subcortex_S1_3T_label.txt
752a7f673b78ea6335f2a95aeaec11267b6d0a9f8bb2e783c73226fd81829d22  EPI.nii
EOF
```

## Atlas: Schaefer-200 + Tian S1 = 216 ROIs

`PARCELLATE` merges the two volumes: Schaefer labels 1–200 → ROI 0–199, Tian
labels 1–16 → ROI 200–215. The volumes share 74 voxels, which are assigned to
the cortex. Both are FSL MNI152 (MNI152NLin6Asym), 2 mm, 91×109×91, identical
affines.

| File | Used by | Source |
|---|---|---|
| `Schaefer2018_200Parcels_7Networks_order_FSLMNI152_2mm.nii.gz` | `PARCELLATE` (`params.atlas`) | CBIG, `stable_projects/brain_parcellation/Schaefer2018_LocalGlobal/Parcellations/MNI/`, commit `c4034588d99b80c5cabf7fc1071c5766e4688ce9`. Byte-identical to upstream. |
| `Schaefer2018_200Parcels_7Networks_order.txt` | report labels (`TrainConfig.cortex_labels`) | CBIG, same folder `/freeview_lut/`, commit `a54c9c4c38568081b6efa5a6a0da5c9f5a73e314`. Unmodified. 200 labels. |
| `Tian_Subcortex_S1_3T.nii.gz` | `PARCELLATE` (`params.subcortex_atlas`) | Tian `subcortex` repo, `Group-Parcellation/3T/Subcortex-Only/Tian_Subcortex_S1_3T.nii`, commit `660ba570fef99e69507fc8c9beac24fbd8aa54d0`. **Compressed here** with `gzip -9 -n`; voxel data and affine verified identical to the upstream `.nii` (upstream sha256 `a6f2e6ac166d1c2a960d193e9d91ca7d5de8b8382db7702c304ac89e3760e212`). 16 labels. |
| `Tian_Subcortex_S1_3T_label.txt` | report labels (`TrainConfig.subcortex_labels`) | Tian `subcortex` repo, same folder, commit `660ba570fef99e69507fc8c9beac24fbd8aa54d0`. Unmodified. Order: HIP, AMY, pTHA, aTHA, NAc, GP, PUT, CAU (right, then left). |

Upstream repositories:
- CBIG: https://github.com/ThomasYeoLab/CBIG
- Tian subcortex: https://github.com/yetianmed/subcortex

## Normalisation template

| File | Used by | Source |
|---|---|---|
| `EPI.nii` | `NORMALIZE` (`params.spm_template`) | SPM12 EPI template (OldNorm). Upstream checksum not recorded. |

## Licences and required citations

- **Schaefer atlas**: CBIG repository, MIT licence. Cite: Schaefer, A., et al.
  *Local-Global Parcellation of the Human Cerebral Cortex from Intrinsic
  Functional Connectivity MRI.* Cerebral Cortex 28(9), 3095–3114 (2018).
- **Tian S1 (Melbourne Subcortex Atlas)**: free to use, copy, modify and
  redistribute, on the condition that **any publication using the atlas cites**:
  Tian, Y., Margulies, D.S., Breakspear, M., Zalesky, A. *Topographic
  organization of the human subcortex unveiled with functional connectivity
  gradients.* Nat Neurosci (2020). https://doi.org/10.1038/s41593-020-00711-6
- **EPI template**: part of SPM12 (GPL-2.0).

Both atlas citations must appear in the project report.
