"""
Container for one subject's GB-IG attribution (see gbig.py).
"""

from dataclasses import dataclass

import numpy as np


@dataclass
class GBIGResult:
    target_class: int
    node_ig: np.ndarray          # (T', N) signed IG, summed over each ROI's features
    node_importance: np.ndarray  # (T', N) sum of |IG| over features
    edge_ig: list                # per window: (E_t,) signed IG, aligned with that window's edge_index
    edge_importance: list        # per window: (E_t,) |IG|
    f_input: float               # p(target | input)
    f_baseline: float            # p(target | baseline)
    attribution_sum: float       # sum of all signed IG (nodes + edges)
    probabilities: np.ndarray    # (C,) softmax of the input (same forward pass as f_input)

    @property
    def completeness_error(self) -> float:
        """|sum(IG) - (f_input - f_baseline)|; should be near 0 if the integral converged."""
        return abs(self.attribution_sum - (self.f_input - self.f_baseline))
