"""Fixed text for the PDF report (backend only)."""

REPORT_TITLE = "STGT Research Output: rs-fMRI Classification and Explanation"

# Required by the atlas licences (see src/preprocessing/pipeline/resources/README.md)
ATLAS_CITATIONS = (
    "Schaefer, A., et al. Local-Global Parcellation of the Human Cerebral Cortex from "
    "Intrinsic Functional Connectivity MRI. Cerebral Cortex 28(9), 3095-3114 (2018).",
    "Tian, Y., Margulies, D.S., Breakspear, M., Zalesky, A. Topographic organization of "
    "the human subcortex unveiled with functional connectivity gradients. "
    "Nat Neurosci (2020). https://doi.org/10.1038/s41593-020-00711-6",
)

METHOD_NOTE = (
    "Class probabilities come from a spatiotemporal graph transformer applied to dynamic "
    "functional connectivity graphs (Schaefer-200 + Tian S1, 216 ROIs). Importances are "
    "Graph-Based Integrated Gradients (GB-IG) for the explained class, normalised to [0, 1]; "
    "'supports' / 'opposes' give the sign of the attribution. The completeness error "
    "|sum(IG) - (f(input) - f(baseline))| checks that the attributions add up."
)
