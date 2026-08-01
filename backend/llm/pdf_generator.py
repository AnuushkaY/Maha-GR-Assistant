"""
Official Government Resolution PDF Generator for Maharashtra Government.
Converts Government Resolution content into professional PDF format matching
official Gazette standards using Chromium HTML-to-PDF rendering via Playwright
for pixel-perfect Devanagari complex script shaping (GSUB/GPOS ligatures, matras),
with ReportLab as a fallback engine.
"""

import base64
import glob
import html
import os
import re
from typing import Dict, Any, List, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def _get_base64_font(font_path: str) -> str:
    """Reads a font file and returns its base64 encoded string."""
    if os.path.exists(font_path):
        try:
            with open(font_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            return ""
    return ""


def _parse_markdown_table_to_html(table_lines: List[str]) -> str:
    """Converts markdown table lines into clean HTML table markup."""
    rows_data = []
    for line in table_lines:
        line_str = line.strip()
        if set(line_str.replace("|", "").strip()) <= {"-", ":", " ", "+"}:
            continue
        cells = [c.strip() for c in line_str.strip("|").split("|")]
        if any(cells):
            rows_data.append(cells)

    if not rows_data:
        return ""

    html_rows = []
    for r_idx, row in enumerate(rows_data):
        is_header = (r_idx == 0)
        tag = "th" if is_header else "td"
        cells_html = []
        for cell in row:
            escaped = html.escape(cell).replace("\n", "<br>")
            cells_html.append(f"<{tag}>{escaped}</{tag}>")
        row_str = "<tr>" + "".join(cells_html) + "</tr>"
        html_rows.append(row_str)

    return "<table class='gr-table'>" + "".join(html_rows) + "</table>"


def _build_gr_html(full_content: str, metadata: Optional[Dict[str, Any]] = None) -> str:
    """
    Builds a complete, styled HTML document for Maharashtra Government Resolutions
    using Noto Sans Devanagari and official Gazette layout styling.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_backend = os.path.abspath(os.path.join(base_dir, ".."))

    reg_font_path = os.path.join(project_backend, "fonts", "NotoSansDevanagari-Regular.ttf")
    bold_font_path = os.path.join(project_backend, "fonts", "NotoSansDevanagari-Bold.ttf")

    reg_b64 = _get_base64_font(reg_font_path)
    bold_b64 = _get_base64_font(bold_font_path)

    font_face_style = ""
    if reg_b64 and bold_b64:
        font_face_style = f"""
        @font-face {{
            font-family: 'NotoSansDevanagari';
            src: url('data:font/ttf;base64,{reg_b64}') format('truetype');
            font-weight: normal;
            font-style: normal;
        }}
        @font-face {{
            font-family: 'NotoSansDevanagari';
            src: url('data:font/ttf;base64,{bold_b64}') format('truetype');
            font-weight: bold;
            font-style: normal;
        }}
        """

    lines = [l.strip() for l in full_content.splitlines()]
    i = 0
    num_lines = len(lines)

    html_body_elements = []
    header_rendered = False
    in_copy_section = False

    while i < num_lines:
        line = lines[i]

        if not line:
            i += 1
            continue

        # Check for markdown tables
        if "|" in line and not line.startswith("विषय") and not line.startswith("संदर्भ"):
            table_lines = []
            while i < num_lines and ("|" in lines[i] or set(lines[i].strip()) <= {"-", ":", " ", "+"}):
                if lines[i].strip():
                    table_lines.append(lines[i])
                i += 1
            table_html = _parse_markdown_table_to_html(table_lines)
            if table_html:
                html_body_elements.append(table_html)
            continue

        escaped_line = html.escape(line)

        # 1. Header Block Parsing (First few lines)
        if not header_rendered and i < 8:
            if "महाराष्ट्र शासन" in line or "GOVERNMENT OF MAHARASHTRA" in line:
                html_body_elements.append(f"<div class='gr-title'>{escaped_line}</div>")
                i += 1
                continue
            elif any(dept_kw in line for dept_kw in ["विभाग", "Department", "मंत्रालय"]):
                html_body_elements.append(f"<div class='gr-dept'>{escaped_line}</div>")
                i += 1
                continue
            elif "क्रमांक" in line or "No." in line or "Ref:" in line:
                html_body_elements.append(f"<div class='gr-ref-num'>{escaped_line}</div>")
                i += 1
                continue
            elif "दिनांक" in line or "Date:" in line or "मुंबई" in line:
                html_body_elements.append(f"<div class='gr-addr-date'>{escaped_line}</div>")
                i += 1
                continue

        # Insert separator line after header block if top header items were processed
        if not header_rendered and len(html_body_elements) >= 3:
            html_body_elements.append("<hr class='gr-hr'>")
            header_rendered = True

        # 2. Section Headings
        is_heading = False
        heading_keywords = [
            "विषय:", "विषय :-", "Subject:",
            "संदर्भ:", "संदर्भ :-", "Reference:", "References:",
            "प्रस्तावना:", "प्रस्तावना :-", "ज्ञापन:", "ज्ञापन :-", "Preamble:",
            "शासन निर्णय:", "शासन निर्णय :-", "Government Resolution:", "निर्णय:",
            "अटी व शर्ती:", "अटी व शर्ती :-", "Terms & Conditions:",
            "वित्तीय तरतूद:", "वित्तीय तरतूद व निधी विवरण:", "Financial Allocation:"
        ]

        for hk in heading_keywords:
            if line.startswith(hk) or (hk in line and len(line) < 40):
                is_heading = True
                break

        if is_heading:
            if line.startswith("विषय:") or line.startswith("विषय :-") or line.startswith("Subject:"):
                # Bold subject prefix
                parts = line.split(":", 1)
                prefix = parts[0] + ":"
                content_text = parts[1] if len(parts) > 1 else ""
                html_body_elements.append(f"<div class='gr-subject-box'><b>{html.escape(prefix)}</b>{html.escape(content_text)}</div>")
            elif line.startswith("संदर्भ:") or line.startswith("संदर्भ :-") or line.startswith("Reference:"):
                parts = line.split(":", 1)
                prefix = parts[0] + ":"
                content_text = parts[1] if len(parts) > 1 else ""
                html_body_elements.append(f"<div class='gr-subject-box'><b>{html.escape(prefix)}</b>{html.escape(content_text)}</div>")
            else:
                html_body_elements.append(f"<div class='gr-heading'>{escaped_line}</div>")
            i += 1
            continue

        # 3. Governor / Authority Closing Statement
        if "महाराष्ट्राचे राज्यपाल" in line or "By order and in the name of the Governor" in line:
            html_body_elements.append(f"<div class='gr-governor'>{escaped_line}</div>")
            i += 1
            continue

        # 4. Signature Block Detection
        if (line.startswith("(") and line.endswith(")")) or ("(" in line and ")" in line and len(line) < 50 and ("." in line or "दिलीप" in line or "सचिव" in line or "अधिकारी" in line or "जगताप" in line)):
            sig_name = escaped_line
            sig_desig = ""
            i += 1
            if i < num_lines and ("सचिव" in lines[i] or "अधिकारी" in lines[i] or "शासन" in lines[i] or "Officer" in lines[i]):
                sig_desig = html.escape(lines[i])
                i += 1

            sig_html = f"""
            <div class='gr-sig-container'>
                <div class='gr-sig-block'>
                    <div class='gr-sig-name'><b>{sig_name}</b></div>
                    <div class='gr-sig-desig'>{sig_desig}</div>
                </div>
            </div>
            """
            html_body_elements.append(sig_html)
            continue

        # 5. Distribution List Section
        if "प्रत" in line and ("माहिती" in line or "कार्यवाही" in line or "अग्रेषित" in line or line.startswith("प्रति,")):
            in_copy_section = True
            html_body_elements.append(f"<div class='gr-heading'>{escaped_line}</div>")
            i += 1
            continue

        # Paragraph
        if in_copy_section:
            html_body_elements.append(f"<div class='gr-copy-item'>{escaped_line}</div>")
        else:
            html_body_elements.append(f"<div class='gr-p'>{escaped_line}</div>")

        i += 1

    body_content_html = "\n".join(html_body_elements)

    complete_html = f"""<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Government Resolution</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700&display=swap">
<style>
{font_face_style}

@page {{
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
}}

body {{
    font-family: 'NotoSansDevanagari', 'Noto Sans Devanagari', 'Nirmala UI', sans-serif;
    font-size: 14px;
    line-height: 1.65;
    color: #000000;
    background: #ffffff;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact;
}}

.gr-container {{
    width: 100%;
}}

.gr-title {{
    font-size: 21px;
    font-weight: 700;
    text-align: center;
    color: #000000;
    margin-bottom: 3px;
}}

.gr-dept {{
    font-size: 16px;
    font-weight: 700;
    text-align: center;
    color: #000000;
    margin-bottom: 3px;
}}

.gr-ref-num {{
    font-size: 14.5px;
    font-weight: 700;
    text-align: center;
    color: #000000;
    margin-bottom: 4px;
}}

.gr-addr-date {{
    font-size: 13px;
    text-align: center;
    color: #1f2937;
    margin-bottom: 6px;
}}

.gr-hr {{
    border: none;
    border-top: 1.5px solid #000000;
    margin: 10px 0 16px 0;
}}

.gr-subject-box {{
    margin-bottom: 14px;
    line-height: 1.65;
    font-size: 14px;
    text-align: justify;
    text-justify: inter-word;
}}

.gr-heading {{
    font-size: 15px;
    font-weight: 700;
    color: #000000;
    margin-top: 18px;
    margin-bottom: 6px;
}}

.gr-p {{
    font-size: 14px;
    line-height: 1.65;
    text-align: justify;
    text-justify: inter-word;
    margin-bottom: 10px;
}}

table.gr-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0;
    font-size: 13.5px;
    page-break-inside: avoid;
}}

table.gr-table th, table.gr-table td {{
    border: 1px solid #9ca3af;
    padding: 8px 10px;
    text-align: left;
}}

table.gr-table th {{
    background-color: #f3f4f6;
    font-weight: 700;
    text-align: center;
    color: #111827;
}}

table.gr-table tr:nth-child(even) {{
    background-color: #fafafa;
}}

.gr-governor {{
    text-align: center;
    font-weight: 700;
    font-size: 14px;
    margin-top: 24px;
    margin-bottom: 16px;
    page-break-inside: avoid;
}}

.gr-sig-container {{
    width: 100%;
    margin-top: 16px;
    margin-bottom: 20px;
    page-break-inside: avoid;
}}

.gr-sig-block {{
    margin-left: auto;
    width: 280px;
    text-align: right;
}}

.gr-sig-name {{
    font-weight: 700;
    font-size: 14.5px;
    color: #000000;
}}

.gr-sig-desig {{
    font-size: 13.5px;
    color: #1f2937;
}}

.gr-copy-item {{
    font-size: 13.5px;
    line-height: 1.6;
    margin-bottom: 4px;
    padding-left: 12px;
}}
</style>
</head>
<body>
<div class="gr-container">
{body_content_html}
</div>
</body>
</html>"""

    return complete_html


def _generate_pdf_playwright(html_content: str, output_path: str) -> bool:
    """Generates PDF from HTML using Playwright Chromium with HarfBuzz complex script text shaping."""
    try:
        from playwright.sync_api import sync_playwright

        chrome_paths = glob.glob(r"C:\Users\SHREYA\AppData\Local\ms-playwright\chromium-*\chrome-win64\chrome.exe")
        exec_path = chrome_paths[0] if chrome_paths else None

        with sync_playwright() as p:
            launch_kwargs = {}
            if exec_path:
                launch_kwargs["executable_path"] = exec_path
            
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page()
            page.set_content(html_content, wait_until="networkidle")
            page.pdf(path=output_path, format="A4", print_background=True)
            browser.close()

        return os.path.exists(output_path) and os.path.getsize(output_path) > 0
    except Exception as e:
        print(f"Playwright PDF generation failed: {e}. Falling back to ReportLab engine.")
        return False


def _register_reportlab_devanagari_font() -> tuple[str, str]:
    """Fallback font registration for ReportLab."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_backend = os.path.abspath(os.path.join(base_dir, ".."))

    candidate_pairs = [
        (
            os.path.join(project_backend, "fonts", "NotoSansDevanagari-Regular.ttf"),
            os.path.join(project_backend, "fonts", "NotoSansDevanagari-Bold.ttf")
        ),
        ("C:\\Windows\\Fonts\\Nirmala.ttc", "C:\\Windows\\Fonts\\NirmalaB.ttf")
    ]

    for reg_path, bold_path in candidate_pairs:
        if os.path.exists(reg_path):
            try:
                reg_name = "DevanagariFont"
                bold_name = "DevanagariFont-Bold"

                if reg_path.endswith(".ttc"):
                    pdfmetrics.registerFont(TTFont(reg_name, reg_path, subfontIndex=0))
                    pdfmetrics.registerFont(TTFont(bold_name, reg_path, subfontIndex=0))
                else:
                    pdfmetrics.registerFont(TTFont(reg_name, reg_path))
                    if os.path.exists(bold_path):
                        pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                    else:
                        bold_name = reg_name

                pdfmetrics.registerFontFamily(
                    "DevanagariFont",
                    normal=reg_name,
                    bold=bold_name,
                    italic=reg_name,
                    boldItalic=bold_name
                )
                return reg_name, bold_name
            except Exception:
                continue

    return "Helvetica", "Helvetica-Bold"


def _generate_pdf_reportlab_fallback(full_content: str, output_path: str) -> str:
    """ReportLab fallback generator."""
    font_reg, _ = _register_reportlab_devanagari_font()

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    style_title = ParagraphStyle("GRGovTitle", parent=styles["Normal"], fontName=font_reg, fontSize=15, leading=19, alignment=TA_CENTER, spaceAfter=4)
    style_heading = ParagraphStyle("GRHeading", parent=styles["Normal"], fontName=font_reg, fontSize=11, leading=15, alignment=TA_LEFT, spaceBefore=8, spaceAfter=4)
    style_body = ParagraphStyle("GRBody", parent=styles["Normal"], fontName=font_reg, fontSize=9.5, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=6)

    story = []
    lines = [l.strip() for l in full_content.splitlines()]

    for line in lines:
        if not line:
            story.append(Spacer(1, 3))
            continue

        escaped = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        if "महाराष्ट्र शासन" in line:
            story.append(Paragraph(f"<b>{escaped}</b>", style_title))
        elif any(hk in line for hk in ["विषय:", "संदर्भ:", "प्रस्तावना:", "शासन निर्णय:", "अटी व शर्ती:"]):
            story.append(Paragraph(f"<b>{escaped}</b>", style_heading))
        else:
            story.append(Paragraph(escaped, style_body))

    doc.build(story)
    return output_path


def generate_gr_pdf(
    full_content: str,
    output_path: str,
    is_marathi: bool = False,
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Primary PDF Generator. Uses Playwright Chromium HTML-to-PDF with HarfBuzz Devanagari text shaping.
    Applies ReportLab fallback if Playwright fails.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # 1. Build styled HTML
    html_content = _build_gr_html(full_content, metadata)

    # 2. Try Playwright Chromium PDF generation
    success = _generate_pdf_playwright(html_content, output_path)

    # 3. Fallback to ReportLab if Playwright fails
    if not success:
        _generate_pdf_reportlab_fallback(full_content, output_path)

    return output_path
