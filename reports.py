from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from pathlib import Path
import re

def clean(s):
    return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def create_pdf_report(result, status, remarks, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    filename = f"CYBERSHIELD_{result['assessment_id']}.pdf"
    path = output_dir / filename
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="SmallGrey", parent=styles["BodyText"], textColor=colors.grey, fontSize=8))
    story = [
        Paragraph("CYBERSHIELD AI", styles["Title"]),
        Paragraph("Cybercrime Website Intelligence Assessment", styles["Heading2"]),
        Paragraph("Student hackathon prototype • Decision-support only", styles["SmallGrey"]),
        Spacer(1, 8*mm),
        Paragraph("Assessment details", styles["Heading2"]),
    ]
    data = [
        ["Assessment ID", clean(result["assessment_id"])],
        ["URL", clean(result["url"])],
        ["Domain", clean(result["domain"])],
        ["Assessment time (UTC)", clean(result["created_at"])],
        ["Risk score", f"{result['risk_score']} / 100"],
        ["Risk level", clean(result["risk_level"])],
        ["Method", clean(result["method"])],
        ["Human verification", clean(status)],
        ["Reviewer remarks", clean(remarks or "None supplied")],
    ]
    t=Table(data, colWidths=[48*mm, 120*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(0,-1),colors.HexColor("#E8EEF5")),
        ("GRID",(0,0),(-1,-1),0.4,colors.grey),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("PADDING",(0,0),(-1,-1),7),
    ]))
    story += [t, Spacer(1,6*mm), Paragraph("Detected indicators", styles["Heading2"])]
    if result["flags"]:
        for f in result["flags"]:
            story.append(Paragraph(f"• <b>{clean(f['name'])}</b> (+{f['points']}): {clean(f['reason'])}", styles["BodyText"]))
            story.append(Spacer(1,2*mm))
    else:
        story.append(Paragraph("No configured URL-structure indicators were detected.", styles["BodyText"]))
    story += [
        Spacer(1,5*mm),
        Paragraph("Extracted indicators", styles["Heading2"]),
        Paragraph(clean(str(result["indicators"])), styles["BodyText"]),
        Spacer(1,7*mm),
        Paragraph("<b>Important limitation:</b> This report is an automated triage aid. A risk score is not proof of fraud or identity. Findings require independent human verification. Offline mode did not access the live website, DNS, IP, SSL or external threat-intelligence sources.", styles["SmallGrey"])
    ]
    doc.build(story)
    return path
