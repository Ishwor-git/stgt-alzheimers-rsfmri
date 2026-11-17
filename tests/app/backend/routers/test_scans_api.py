"""POST/GET /api/scans."""

from datetime import datetime, timedelta


def upload(client, data, filename="scan.npz", subject_label=None):
    form = {} if subject_label is None else {"subject_label": subject_label}
    return client.post("/api/scans", files={"file": (filename, data)}, data=form)


def test_valid_upload(client, make_npz, backend_settings):
    resp = upload(client, make_npz(), subject_label="130_S_4589")
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["subject_label"] == "130_S_4589"
    assert (body["n_rois"], body["n_volumes"], body["tr"], body["duration_s"]) == (216, 140, 3.0, 420.0)
    assert body["duplicate_scan_ids"] == []
    assert "file_path" not in body and "sha256" not in body
    assert datetime.fromisoformat(body["uploaded_at"]).utcoffset() == timedelta(0)
    assert len(list(backend_settings.uploads_dir.iterdir())) == 1


def test_bad_file_rejected_without_side_effects(client, make_npz, backend_settings):
    assert upload(client, make_npz(n_rois=200)).status_code == 422
    assert upload(client, b"x" * (backend_settings.max_upload_mb * 1024 * 1024 + 1)).status_code == 413
    assert client.get("/api/scans").json() == []
    assert list(backend_settings.uploads_dir.iterdir()) == []


def test_subject_label_must_be_pseudonymous(client, make_npz):
    resp = upload(client, make_npz(), subject_label="John Smith")
    assert resp.status_code == 422
    assert "pseudonymous" in resp.json()["detail"]


def test_duplicate_upload_reported(client, make_npz):
    first = upload(client, make_npz()).json()
    second = upload(client, make_npz()).json()
    assert second["duplicate_scan_ids"] == [first["id"]]


def test_list_newest_first_and_paginated(client, make_npz):
    ids = [upload(client, make_npz(seed=s)).json()["id"] for s in range(3)]
    assert [s["id"] for s in client.get("/api/scans").json()] == ids[::-1]
    page = client.get("/api/scans", params={"limit": 1, "offset": 1}).json()
    assert [s["id"] for s in page] == [ids[1]]


def test_get_scan(client, make_npz):
    sid = upload(client, make_npz()).json()["id"]
    assert client.get(f"/api/scans/{sid}").json()["id"] == sid
    assert client.get("/api/scans/999").status_code == 404
