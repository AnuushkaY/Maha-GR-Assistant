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

from llm.devanagari_utils import to_devanagari_digits, format_gr_reference_code
from markdown_it import MarkdownIt

_md_parser = MarkdownIt("commonmark").enable("table")


def _get_base64_font(font_path: str) -> str:
    """Reads a font file and returns its base64 encoded string."""
    if os.path.exists(font_path):
        try:
            with open(font_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            return ""
    return ""


def _parse_markdown_table_to_html(table_lines: List[str], is_marathi: bool = True) -> str:
    """Converts markdown table lines into clean HTML table markup with column index row support."""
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
    has_col_num_row = False
    if len(rows_data) > 1 and all(c.isdigit() for c in rows_data[1]):
        has_col_num_row = True

    for r_idx, row in enumerate(rows_data):
        is_header = (r_idx == 0)
        is_num_row = (r_idx == 1 and has_col_num_row)
        tag = "th" if is_header else "td"
        
        cells_html = []
        for cell in row:
            # Convert Western numbers inside cells to Devanagari digits only for Marathi documents
            formatted_cell = to_devanagari_digits(cell) if (is_marathi and not is_num_row) else cell
            escaped = html.escape(formatted_cell).replace("\n", "<br>")
            cells_html.append(f"<{tag}>{escaped}</{tag}>")
        
        row_class = " class='col-num-row'" if is_num_row else ""
        row_str = f"<tr{row_class}>" + "".join(cells_html) + "</tr>"
        html_rows.append(row_str)

    return "<table class='gr-table'>" + "".join(html_rows) + "</table>"


def _extract_gr_ref_number(full_content: str, metadata: Optional[Dict[str, Any]] = None) -> str:
    """Extracts or formats the GR Reference Number for page headers."""
    if metadata and metadata.get("gr_ref_number"):
        return format_gr_reference_code(metadata["gr_ref_number"])

    for line in full_content.splitlines():
        line_clean = line.strip()
        if "शासन निर्णय क्र" in line_clean or "शासन निर्णय क्रमांक" in line_clean or "Government Resolution No." in line_clean or "Ref:" in line_clean:
            if ":" in line_clean:
                return line_clean.split(":", 1)[1].strip()
            elif "क्र." in line_clean:
                return line_clean.split("क्र.", 1)[1].strip()
            elif "No." in line_clean:
                return line_clean.split("No.", 1)[1].strip()
            return line_clean

    return "Government Resolution"


def _clean_markdown_line(line: str) -> str:
    """Strips raw markdown syntax and cleans legacy HTML align attributes."""
    if not line:
        return ""
    
    # 1. Replace legacy HTML align attributes with CSS classes
    cleaned = re.sub(r'<div\s+align=["\']?center["\']?>', '<div class="text-center">', line, flags=re.IGNORECASE)
    cleaned = re.sub(r'<div\s+align=["\']?right["\']?>', '<div class="text-right">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<div\s+align=["\']?left["\']?>', '<div class="text-left">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<p\s+align=["\']?center["\']?>', '<p class="text-center">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<p\s+align=["\']?right["\']?>', '<p class="text-right">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<p\s+align=["\']?justify["\']?>', '<p class="text-justify">', cleaned, flags=re.IGNORECASE)
    
    # 2. Convert bold **text** -> <b>text</b>
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", cleaned)
    cleaned = re.sub(r"\*(.*?)\*", r"<i>\1</i>", cleaned)
    cleaned = re.sub(r"_(.*?)_", r"<i>\1</i>", cleaned)
    cleaned = re.sub(r"^#{1,6}\s*", "", cleaned)

    # 3. Strip standalone unclosed/closed tags that might leak as raw text
    if cleaned in ("</div>", "</p>", "<span>", "</span>", "<div>", "<p>"):
        return ""

    return cleaned.strip()


def build_gr_html(
    full_content: str,
    metadata: Optional[Dict[str, Any]] = None,
    is_marathi: bool = True
) -> str:
    """
    Public builder for the complete, styled HTML document matching authentic Maharashtra
    Government Resolution standards (Gazette layout, typography, section hierarchy).
    Delegates to gr_template_renderer.py for structured DOM generation.
    """
    from llm.gr_template_renderer import parse_markdown_to_gr_data, render_gr_html
    data = parse_markdown_to_gr_data(full_content, metadata=metadata, is_marathi=is_marathi)
    return render_gr_html(data, is_marathi=is_marathi)


def _build_gr_html(
    full_content: str,
    metadata: Optional[Dict[str, Any]] = None,
    is_marathi: bool = True
) -> str:
    """Internal alias for build_gr_html."""
    return build_gr_html(full_content, metadata=metadata, is_marathi=is_marathi)


def _generate_pdf_playwright(
    html_content: str,
    output_path: str,
    gr_ref_number: str = "Government Resolution",
    is_marathi: bool = True
) -> bool:
    """
    Generates PDF from HTML using Playwright Chromium with text shaping,
    running top header with double line, and page numbering (Marathi or English).
    Waits explicitly for document.fonts.ready for exact Devanagari ligature shaping.
    """
    try:
        from playwright.sync_api import sync_playwright

        exec_path = None
        if os.name == 'nt':
            chrome_paths = glob.glob(r"C:\Users\*\AppData\Local\ms-playwright\chromium-*\chrome-win64\chrome.exe")
            if chrome_paths:
                exec_path = chrome_paths[0]

        header_prefix = "शासन निर्णय क्रमांक:" if is_marathi else "Government Resolution No.:"
        header_template = f"""
        <div style="font-family: 'Noto Sans Devanagari', 'Nirmala UI', sans-serif; font-size: 10px; width: 100%; margin: 0 16mm; font-weight: bold; border-bottom: 2px double #000000; padding-bottom: 3px; color: #000000; display: flex; justify-content: space-between;">
            <span>{header_prefix} {html.escape(gr_ref_number)}</span>
        </div>
        """

        if is_marathi:
            footer_template = """
            <div style="font-family: 'Noto Sans Devanagari', 'Nirmala UI', sans-serif; font-size: 10px; width: 100%; margin: 0 16mm; text-align: right; color: #000000;">
                पृष्ठ <span class="pageNumber"></span> पैकी <span class="totalPages"></span>
            </div>
            """
        else:
            footer_template = """
            <div style="font-family: 'Noto Sans Devanagari', 'Nirmala UI', sans-serif; font-size: 10px; width: 100%; margin: 0 16mm; text-align: right; color: #000000;">
                Page <span class="pageNumber"></span> of <span class="totalPages"></span>
            </div>
            """

        with sync_playwright() as p:
            launch_kwargs = {}
            if exec_path:
                launch_kwargs["executable_path"] = exec_path

            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page()
            page.set_content(html_content, wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(300)

            page.pdf(
                path=output_path,
                format="A4",
                display_header_footer=True,
                header_template=header_template,
                footer_template=footer_template,
                margin={"top": "24mm", "bottom": "18mm", "left": "16mm", "right": "16mm"},
                print_background=True
            )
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

        if "महाराष्ट्र शासन" in line or "GOVERNMENT OF MAHARASHTRA" in line:
            story.append(Paragraph(f"<b>{escaped}</b>", style_title))
        elif any(hk in line for hk in ["वाचा", "Read", "विषय:", "Subject:", "संदर्भ:", "प्रस्तावना:", "Preamble:", "शासन निर्णय:", "Government Resolution:", "अटी व शर्ती:"]):
            story.append(Paragraph(f"<b>{escaped}</b>", style_heading))
        else:
            story.append(Paragraph(escaped, style_body))

    doc.build(story)
    return output_path


def generate_gr_pdf(
    full_content: str,
    output_path: str,
    is_marathi: bool = True,
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Primary PDF Generator. Uses Playwright Chromium HTML-to-PDF with HarfBuzz text shaping,
    matching official Maharashtra Gazette standards (top-right subject, center header, running title, double line, pagination).
    Applies ReportLab fallback if Playwright fails.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    gr_ref_number = _extract_gr_ref_number(full_content, metadata)

    # 1. Build styled HTML
    html_content = _build_gr_html(full_content, metadata, is_marathi=is_marathi)

    # 2. Try Playwright Chromium PDF generation
    success = _generate_pdf_playwright(html_content, output_path, gr_ref_number=gr_ref_number, is_marathi=is_marathi)

    # 3. Fallback to ReportLab if Playwright fails
    if not success:
        _generate_pdf_reportlab_fallback(full_content, output_path)

    return output_path
