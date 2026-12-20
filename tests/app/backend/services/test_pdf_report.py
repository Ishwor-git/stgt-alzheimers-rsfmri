"""PDF report: content, guardrail wording, build-once, rebuild when missing."""

import re

import numpy as np
import pytest
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth

from app.backend.db.models import Prediction
from app.backend.db.session import init_db
from app.backend.services import pdf_report
from app.backend.services.pdf_report import FOOTER_FONT, FOOTER_SIZE, MARGIN, footer_lines, get_or_create_report
from app.backend.services.prediction_runner import queue_prediction, run_prediction
from app.backend.services.scan_storage import store_scan
from app.common.constants.report_text import ATLAS_CITATIONS
from stgt_common.constants.disclaimer import DISCLAIMER


def _norm(text):
    return re.sub(r"\s+", " ", text)


@pytest.fixture
def done(backend_settings, tiny_service):
    """(session_factory, prediction id) of a finished prediction."""
    factory = init_db(backend_settings)
    ts = np.random.default_rng(0).standard_normal((216, 60))
    with factory() as db:
        scan, _ = store_scan(db, backend_settings, ts, 3.0, "000_S_0008")
        pid = queue_prediction(db, scan.id, "v").id
    run_prediction(pid, factory, tiny_service, backend_settings.storage_dir)
    return factory, pid


def test_pdf_content(done, backend_settings):
    factory, pid = done
    with factory() as db:
        pred = db.get(Prediction, pid)
        path = get_or_create_report(db, backend_settings, pred)
        top_roi = pred.explanation["report"]["roi_importance"]["top_rois"][0]["label"]
        predicted = pred.predicted_class

    assert path.read_bytes().startswith(b"%PDF")
    reader = PdfReader(path)
    text = _norm(" ".join(page.extract_text() for page in reader.pages))
    first_page = _norm(reader.pages[0].extract_text())

    assert DISCLAIMER in first_page
    assert all(_norm(DISCLAIMER) in _norm(p.extract_text()) for p in reader.pages)  # footer
    assert top_roi in text and predicted in text and "000_S_0008" in text
    for citation in ATLAS_CITATIONS:
        assert _norm(citation)[:60] in text
    # "diagnosis" only ever appears inside the disclaimer
    assert text.lower().count("diagnosis") == text.count(DISCLAIMER) * DISCLAIMER.lower().count("diagnosis")


def test_built_once_and_rebuilt_if_missing(done, backend_settings, monkeypatch):
    factory, pid = done
    with factory() as db:
        first = get_or_create_report(db, backend_settings, db.get(Prediction, pid))

    calls = []
    real_build = pdf_report.build_pdf
    monkeypatch.setattr(pdf_report, "build_pdf", lambda *a: (calls.append(1), real_build(*a)))
    with factory() as db:
        assert get_or_create_report(db, backend_settings, db.get(Prediction, pid)) == first
    assert calls == []

    first.unlink()
    with factory() as db:
        pred = db.get(Prediction, pid)
        second = get_or_create_report(db, backend_settings, pred)
        report_id = pred.report.id
    assert second.exists() and second != first and calls == [1]
    with factory() as db:
        pred = db.get(Prediction, pid)
        assert pred.report.id == report_id and pred.report.pdf_path.endswith(second.name)
    assert not list(backend_settings.reports_dir.glob("*.tmp.pdf"))


def test_footer_fits_page_width():
    width = A4[0] - 2 * MARGIN
    assert all(stringWidth(line, FOOTER_FONT, FOOTER_SIZE) <= width for line in footer_lines())
    assert " ".join(footer_lines()) == DISCLAIMER
