"""
PDF report
-----------
Builds the downloadable report for a finished prediction (reportlab). The
DISCLAIMER appears in a box on page 1 and in the footer of every page; the
wording never presents the output as a diagnosis (AGENTS.md guardrail).
"""

import html
import os
import uuid

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.exc import IntegrityError

from app.common.constants.report_text import ATLAS_CITATIONS, METHOD_NOTE, REPORT_TITLE
from stgt_common.constants.classes import CLASS_NAMES
from stgt_common.constants.disclaimer import DISCLAIMER

from ..db.models import Report
from ..schemas.time_utils import as_utc

MARGIN = 18 * mm
FOOTER_FONT, FOOTER_SIZE = "Helvetica", 7
TABLE_STYLE = TableStyle([
    ("FONT", (0, 0), (-1, -1), "Helvetica", 8),
    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECF2")),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B0B8C4")),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
])


def esc(value):
    """Escape text for reportlab's Paragraph mini-markup."""
    return html.escape(str(value))


def footer_lines(width=A4[0] - 2 * MARGIN):
    return simpleSplit(DISCLAIMER, FOOTER_FONT, FOOTER_SIZE, width)


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FOOTER_FONT, FOOTER_SIZE)
    y = 10 * mm
    for line in reversed(footer_lines()):
        canvas.drawString(MARGIN, y, line)
        y += FOOTER_SIZE + 2
    canvas.drawRightString(A4[0] - MARGIN, 6 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _table(rows, col_widths=None):
    t = Table(rows, colWidths=col_widths, hAlign="LEFT")
    t.setStyle(TABLE_STYLE)
    return t


def _disclaimer_box(styles):
    box = Table([[Paragraph(f"<b>{esc(DISCLAIMER)}</b>", styles["BodyText"])]],
                colWidths=[A4[0] - 2 * MARGIN])
    box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF4D6")),
        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#C99A2E")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return box


def _section(title, flowables, styles):
    return [Spacer(1, 6), Paragraph(esc(title), styles["Heading2"]), *flowables]


def _scan_table(scan):
    uploaded = as_utc(scan.uploaded_at).strftime("%Y-%m-%d %H:%M")
    return _table([
        ["Field", "Value"],
        ["Subject label (pseudonymous)", scan.subject_label or "-"],
        ["Volumes / TR", f"{scan.n_volumes} / {scan.tr:g} s ({scan.duration_s:.0f} s)"],
        ["Uploaded (UTC)", uploaded],
    ], [60 * mm, 100 * mm])


def _output_flowables(pred):
    rows = [["Class", "Probability", ""]]
    for name in CLASS_NAMES:
        mark = "predicted class" if name == pred.predicted_class else ""
        rows.append([name, f"{pred.probabilities[name]:.3f}", mark])
    details = _table([
        ["Detail", "Value"],
        ["Explained class (GB-IG target)", pred.explained_class],
        ["GB-IG completeness error", f"{pred.completeness_error:.2e}"],
        ["Model version (checkpoint sha256)", pred.model_version],
    ], [60 * mm, 100 * mm])
    return [_table(rows, [30 * mm, 30 * mm, 40 * mm]), Spacer(1, 4), details]


def _roi_table(top_rois):
    rows = [["ROI", "Hemi", "Network", "Importance", "Direction"]]
    rows += [[r["label"], r["hemisphere"] or "-", r["network"], f"{r['importance']:.3f}",
              r["direction"]] for r in top_rois]
    return _table(rows, [62 * mm, 14 * mm, 46 * mm, 20 * mm, 20 * mm])


def _window_table(windows):
    rows = [["Window", "Start (s)", "End (s)", "Score"]]
    rows += [[w["window"], w.get("start_s", "-"), w.get("end_s", "-"), f"{w['score']:.3f}"]
             for w in windows]
    return _table(rows, [20 * mm, 25 * mm, 25 * mm, 20 * mm])


def _window_chart(values):
    drawing = Drawing(A4[0] - 2 * MARGIN, 45 * mm)
    chart = VerticalBarChart()
    chart.x, chart.y = 10 * mm, 6 * mm
    chart.width, chart.height = A4[0] - 2 * MARGIN - 15 * mm, 35 * mm
    chart.data = [list(values)]
    chart.valueAxis.valueMin, chart.valueAxis.valueMax = 0, 1
    chart.valueAxis.labels.fontSize = 6
    chart.categoryAxis.categoryNames = [str(i) for i in range(len(values))]
    chart.categoryAxis.labels.fontSize = 5
    chart.bars[0].fillColor = colors.HexColor("#4A6FA5")
    drawing.add(chart)
    return drawing


def _edge_table(edges):
    rows = [["ROI 1", "ROI 2", "Importance"]]
    rows += [[e["roi1"], e["roi2"], f"{e['importance']:.3f}"] for e in edges]
    return _table(rows, [70 * mm, 70 * mm, 22 * mm])


def build_pdf(path, scan, pred):
    """Write the report for a finished prediction to `path`."""
    exp = pred.explanation
    report = exp["report"]
    styles = getSampleStyleSheet()
    body = styles["BodyText"]

    story = [Paragraph(esc(REPORT_TITLE), styles["Title"]), _disclaimer_box(styles)]
    story += _section("Scan", [_scan_table(scan)], styles)
    story += _section("Model output (research use only)", _output_flowables(pred), styles)
    story += _section("Key regions", [_roi_table(report["roi_importance"]["top_rois"])], styles)
    story += _section("Key time windows", [
        _window_table(report["temporal_importance"]["important_time_windows"]),
        Spacer(1, 4),
        Paragraph("Importance of every window (index on the x-axis):", body),
        _window_chart(exp["maps"]["window_importance"]),
    ], styles)
    story += _section("Key connections",
                      [_edge_table(report["connectivity_importance"]["top_connections"])], styles)
    story += _section("Method", [Paragraph(esc(METHOD_NOTE), body)], styles)
    story += _section("Atlas citations", [Paragraph(esc(c), body) for c in ATLAS_CITATIONS], styles)

    bottom = 14 * mm + len(footer_lines()) * (FOOTER_SIZE + 2)
    doc = SimpleDocTemplate(str(path), pagesize=A4, title=REPORT_TITLE,
                            leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=16 * mm, bottomMargin=bottom)
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)


def get_or_create_report(db, settings, pred):
    """Path of the PDF for a finished prediction, building it at most once."""
    if pred.report and (settings.storage_dir / pred.report.pdf_path).exists():
        return settings.storage_dir / pred.report.pdf_path

    rel = f"reports/{pred.id}-{uuid.uuid4().hex}.pdf"
    final = settings.storage_dir / rel
    tmp = final.with_name(final.stem + ".tmp.pdf")
    build_pdf(tmp, pred.scan, pred)
    os.replace(tmp, final)
    try:
        if pred.report:
            pred.report.pdf_path = rel           # row existed, file was missing
        else:
            db.add(Report(prediction_id=pred.id, pdf_path=rel))
        db.commit()
    except IntegrityError:                       # a concurrent first request won
        db.rollback()
        final.unlink(missing_ok=True)
        db.refresh(pred)
        return settings.storage_dir / pred.report.pdf_path
    return final
