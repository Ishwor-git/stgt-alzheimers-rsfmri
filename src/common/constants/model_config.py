"""Checkpoint format."""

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

# TrainConfig fields that define graph construction; inference must reuse them unchanged
GRAPH_CONFIG_KEYS = ("n_rois", "window_seconds", "stride_seconds", "target_tr", "top_k_edges")
