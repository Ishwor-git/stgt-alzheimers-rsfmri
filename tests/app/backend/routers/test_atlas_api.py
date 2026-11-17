"""GET /api/atlas."""


def test_atlas_lists_all_rois_in_order(client):
    resp = client.get("/api/atlas")
    assert resp.status_code == 200
    rois = resp.json()
    assert [r["index"] for r in rois] == list(range(216))
    assert all(isinstance(r[k], float) for r in rois for k in ("mni_x", "mni_y", "mni_z"))


def test_atlas_names_and_networks(client):
    rois = client.get("/api/atlas").json()
    assert rois[200]["label"] == "HIP-rh"
    assert rois[200]["network_full_name"] == "Subcortex"
    default = next(r for r in rois if r["network"] == "Default")
    assert default["network_full_name"] == "Default Mode"
