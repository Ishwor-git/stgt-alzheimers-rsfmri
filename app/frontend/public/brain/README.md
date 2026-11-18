# Brain template for the 3D view

`tpl-MNI152NLin2009cAsym_res-01_desc-brain_T1w.nii.gz`: the ICBM 152 Nonlinear
Asymmetrical template, version 2009c, 1 mm, brain-extracted T1w, as distributed by
TemplateFlow. Shown translucent behind the ROI nodes (MNI centroids from `/api/atlas`)
in the prediction page's brain view. Display only: it is never used for analysis.

| | |
|---|---|
| Source | https://templateflow.s3.amazonaws.com/tpl-MNI152NLin2009cAsym/tpl-MNI152NLin2009cAsym_res-01_desc-brain_T1w.nii.gz |
| Downloaded | 2026-11-18 |
| sha256 | `97cee2cf7f51388d76d7b3632c8375d688d0fa171e1bede81fcef23726bb3d73` |
| Shape / voxel | 193 × 229 × 193, 1 mm, int16 |
| Licence | McGill permissive licence, see `LICENSE` (copyright notice must stay with the file) |

Citation: Fonov V, Evans AC, Botteron K, Almli CR, McKinstry RC, Collins DL. Unbiased
average age-appropriate atlases for pediatric studies. NeuroImage 54(1), 2011.
doi:10.1016/j.neuroimage.2010.07.033. Fonov V, Evans AC, McKinstry RC, Almli CR,
Collins DL. Unbiased nonlinear average age-appropriate brain templates from birth to
adulthood. NeuroImage 47(S1), 2009. doi:10.1016/S1053-8119(09)70884-5.

The Schaefer-200 atlas is defined on FSL's MNI152 template, a close but not identical
MNI space; for a visual overview of ROI centroids the difference is negligible.

To swap the template, put another file here and change `templateUrl` in
`src/config/brain.ts`.
