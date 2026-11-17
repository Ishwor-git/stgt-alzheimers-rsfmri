from pathlib import Path

import pytest

from src.explainability.atlas import RoiAtlas, parse_label
from src.training.config import TrainConfig


def test_parse_schaefer_label_with_region():
    info = parse_label(5, "7Networks_LH_Default_pCunPCC_1")
    assert (info.hemisphere, info.network, info.region) == ("LH", "Default", "pCunPCC")
    assert info.network_full_name == "Default Mode"


def test_parse_schaefer_label_without_region():
    info = parse_label(0, "7Networks_RH_Vis_3")
    assert (info.hemisphere, info.network, info.region) == ("RH", "Vis", None)


def test_parse_tian_labels():
    hip = parse_label(200, "HIP-rh")
    tha = parse_label(201, "pTHA-lh")
    assert (hip.hemisphere, hip.network, hip.region) == ("RH", "Subcortex", "HIP")
    assert (tha.hemisphere, tha.region) == ("LH", "pTHA")


def test_unknown_label():
    assert parse_label(0, "something_else").network == "Unknown"


def test_from_files_orders_cortex_then_subcortex(tmp_path):
    cortex = tmp_path / "cortex.txt"
    cortex.write_text(
        "1\t7Networks_LH_Vis_1\t120\t18\t131\t0\n"
        "2\t7Networks_LH_Default_PCC_1\t1\t2\t3\t0\n"
    )
    sub = tmp_path / "subcortex.txt"
    sub.write_text("HIP-rh\nAMY-rh\n")
    atlas = RoiAtlas.from_files(cortex, sub)
    assert len(atlas) == 4
    assert atlas[2].label == "HIP-rh"
    assert atlas.networks() == ["Vis", "Default", "Subcortex", "Subcortex"]
    assert not atlas.is_placeholder


def test_real_label_files_give_216_rois():
    root = Path(__file__).resolve().parents[1]
    cfg = TrainConfig()
    atlas = RoiAtlas.from_files(root / cfg.cortex_labels, root / cfg.subcortex_labels)
    assert len(atlas) == cfg.n_rois == 216
    assert atlas[0].label == "7Networks_LH_Vis_1"
    assert atlas[199].label == "7Networks_RH_Default_pCunPCC_3"
    assert (atlas[200].region, atlas[200].hemisphere) == ("HIP", "RH")
    assert (atlas[208].region, atlas[208].hemisphere) == ("HIP", "LH")
    assert "Unknown" not in atlas.networks()


def test_placeholder_warns_and_is_flagged():
    with pytest.warns(UserWarning):
        atlas = RoiAtlas.placeholder(3)
    assert atlas.is_placeholder
    assert atlas[0].label == "ROI_0"
