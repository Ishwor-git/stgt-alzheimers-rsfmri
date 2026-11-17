"""Prediction endpoints: queue, poll, explanation, error statuses."""

from app.backend.db.models import Prediction, Scan
from stgt_common.constants.disclaimer import DISCLAIMER


def upload(client, make_npz, **kw):
    resp = client.post("/api/scans", files={"file": ("scan.npz", make_npz(**kw))})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_full_lifecycle(client, make_npz):
    sid = upload(client, make_npz)
    resp = client.post(f"/api/scans/{sid}/predictions")
    assert resp.status_code == 202
    queued = resp.json()
    assert queued["status"] == "queued" and queued["disclaimer"] == DISCLAIMER

    done = client.get(f"/api/predictions/{queued['id']}").json()   # background task already ran
    assert done["status"] == "done", done["error"]
    assert set(done["class_probabilities"]) == {"NC", "MCI", "AD"}
    assert done["report_summary"]["roi_importance"]["top_rois"]
    assert done["disclaimer"] == DISCLAIMER

    exp = client.get(f"/api/predictions/{queued['id']}/explanation").json()
    n = exp["n_windows"]
    assert len(exp["roi_importance"]) == 216 and len(exp["roi_direction"]) == 216
    assert len(exp["window_importance"]) == n
    assert len(exp["roi_window_importance"]) == 216 and len(exp["roi_window_importance"][0]) == n
    assert exp["window_start_s"][:2] == [0.0, 15.0]
    assert exp["disclaimer"] == DISCLAIMER


def test_no_model_gives_503_but_uploads_work(client_no_model, make_npz):
    sid = upload(client_no_model, make_npz)
    assert client_no_model.get(f"/api/scans/{sid}").status_code == 200
    resp = client_no_model.post(f"/api/scans/{sid}/predictions")
    assert resp.status_code == 503
    assert "No trained model" in resp.json()["detail"]


def test_unknown_ids_404(client):
    assert client.post("/api/scans/999/predictions").status_code == 404
    assert client.get("/api/scans/999/predictions").status_code == 404
    assert client.get("/api/predictions/999").status_code == 404
    assert client.get("/api/predictions/999/explanation").status_code == 404


def _insert_queued(client, scan_id):
    with client.app.state.session_factory() as db:
        pred = Prediction(scan_id=scan_id, model_version="v")
        db.add(pred)
        db.commit()
        return pred.id


def test_explanation_409_until_done(client, make_npz):
    pid = _insert_queued(client, upload(client, make_npz))
    resp = client.get(f"/api/predictions/{pid}/explanation")
    assert resp.status_code == 409 and "queued" in resp.json()["detail"]


def test_active_prediction_is_reused(client, make_npz):
    sid = upload(client, make_npz)
    pid = _insert_queued(client, sid)
    assert client.post(f"/api/scans/{sid}/predictions").json()["id"] == pid


def test_roi_mismatch_409(client):
    with client.app.state.session_factory() as db:
        scan = Scan(file_path="uploads/x.npz", sha256="0" * 64, n_rois=200,
                    n_volumes=140, tr=3.0, duration_s=420.0)
        db.add(scan)
        db.commit()
        sid = scan.id
    resp = client.post(f"/api/scans/{sid}/predictions")
    assert resp.status_code == 409 and "200 ROIs" in resp.json()["detail"]


def test_history_newest_first(client, make_npz):
    sid = upload(client, make_npz)
    first = client.post(f"/api/scans/{sid}/predictions").json()["id"]    # runs to done
    second = client.post(f"/api/scans/{sid}/predictions").json()["id"]   # re-run allowed
    assert second != first
    history = client.get(f"/api/scans/{sid}/predictions").json()
    assert [p["id"] for p in history] == [second, first]


def test_report_pdf(client, make_npz):
    sid = upload(client, make_npz)
    pid = client.post(f"/api/scans/{sid}/predictions").json()["id"]
    resp = client.get(f"/api/predictions/{pid}/report.pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert f"stgt_prediction_{pid}.pdf" in resp.headers["content-disposition"]
    assert resp.content.startswith(b"%PDF")


def test_report_pdf_errors(client, make_npz):
    pid = _insert_queued(client, upload(client, make_npz))
    assert client.get(f"/api/predictions/{pid}/report.pdf").status_code == 409
    assert client.get("/api/predictions/999/report.pdf").status_code == 404
