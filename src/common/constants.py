"""Shared constants for the STGT model package."""

CLASS_NAMES = ["NC", "MCI", "AD"]
NUM_CLASSES = len(CLASS_NAMES)

# Attached to every prediction / explanation output (AGENTS.md guardrail:
# outputs must never be presented as a medical diagnosis).
DISCLAIMER = (
    "Research prototype output for academic study only. This is NOT a medical "
    "diagnosis and must not be used for clinical decision-making."
)
