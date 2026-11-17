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
