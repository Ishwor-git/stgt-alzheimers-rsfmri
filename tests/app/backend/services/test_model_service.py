"""ModelService: settings from the checkpoint, end-to-end predict_and_explain."""

import json

import numpy as np
import pytest
import torch

from app.backend.services.model_service import ModelService
from app.backend.settings import Settings
from stgt_common.constants.disclaimer import DISCLAIMER

RESOURCES = Settings().resources_dir


@pytest.fixture
def service(tiny_checkpoint):
    return ModelService(tiny_checkpoint, RESOURCES, device="cpu", gbig_steps=4, gbig_batch_steps=4)


def test_settings_come_from_checkpoint(service):
    assert service.graph_settings == {"n_rois": 216, "window_seconds": 30.0, "stride_seconds": 15.0,
                                      "target_tr": 3.0, "top_k_edges": 4}
    assert len(service.version) == 12 and int(service.version, 16) >= 0
    assert not service.model.training


def test_predict_and_explain(service):
    ts = np.random.default_rng(0).standard_normal((216, 60))
    out = service.predict_and_explain(ts, 3.0)

    pred = out["prediction"]
    assert set(pred["class_probabilities"]) == {"NC", "MCI", "AD"}
    assert abs(sum(pred["class_probabilities"].values()) - 1) < 1e-3
    assert pred["disclaimer"] == DISCLAIMER
    assert out["explained_class"] == pred["predicted_class"]
    assert np.isfinite(out["completeness_error"])

    exp = out["explanation"]
    n_windows = exp["n_windows"]
    assert n_windows == (60 - 10) // 5 + 1
    assert len(exp["maps"]["roi_importance"]) == 216
    assert len(exp["maps"]["window_importance"]) == n_windows
    assert exp["report"]["disclaimer"] == DISCLAIMER
    assert exp["report"]["explanation_summary"]["atlas_labels"] == "atlas"
    json.dumps(out)


def test_tr_is_resampled(service):
    # 60 volumes at 3 s span 177 s; 293 at 0.607 s span 177.2 s -> both resample to 60 volumes
    rng = np.random.default_rng(1)
    a = service.predict_and_explain(rng.standard_normal((216, 60)), 3.0)
    b = service.predict_and_explain(rng.standard_normal((216, 293)), 0.607)
    assert a["explanation"]["n_windows"] == b["explanation"]["n_windows"]


def test_inconsistent_checkpoint_rejected(tiny_checkpoint):
    ckpt = torch.load(tiny_checkpoint, weights_only=False)
    ckpt["config"]["window_seconds"] = 90.0
    torch.save(ckpt, tiny_checkpoint)
    with pytest.raises(ValueError, match="window_size"):
        ModelService(tiny_checkpoint, RESOURCES, device="cpu")
