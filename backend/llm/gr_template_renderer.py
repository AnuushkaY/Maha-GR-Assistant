"""
Government Resolution (GR) HTML Template Renderer.
Provides a structured template system for generating authentic Maharashtra Government
Resolution HTML documents from structured data and MarkdownIt DOM fragments.
Eliminates text keyword searching by using predefined HTML placeholders.
"""

import base64
import html
import os
import re
from typing import Dict, Any, List, Optional
from markdown_it import MarkdownIt

from llm.devanagari_utils import to_devanagari_digits, format_gr_reference_code

_md = MarkdownIt("commonmark").enable("table")


def _get_base64_font(font_path: str) -> str:
    """Reads font file and encodes as base64 data URI."""
    if os.path.exists(font_path):
        try:
            with open(font_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            return ""
    return ""


def _render_markdown_fragment(text: str) -> str:
    """Renders a markdown string fragment to clean HTML DOM nodes using MarkdownIt."""
    if not text:
        return ""
    
    # Pre-clean legacy align attributes
    cleaned = re.sub(r'<div\s+align=["\']?center["\']?>', '<div class="text-center">', text, flags=re.IGNORECASE)
    cleaned = re.sub(r'<div\s+align=["\']?right["\']?>', '<div class="text-right">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<div\s+align=["\']?left["\']?>', '<div class="text-left">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<p\s+align=["\']?center["\']?>', '<p class="text-center">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<p\s+align=["\']?right["\']?>', '<p class="text-right">', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<p\s+align=["\']?justify["\']?>', '<p class="text-justify">', cleaned, flags=re.IGNORECASE)
    
    rendered = _md.render(cleaned)
    rendered = rendered.replace("<table>", '<table class="gr-table">')
    return rendered


def parse_markdown_table_to_html(table_lines: List[str], is_marathi: bool = True) -> str:
    """Converts markdown table lines into clean HTML table markup matching official GR grid standards."""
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
    # Header Row
    header_cells = rows_data[0]
    th_html = "".join([f"<th>{html.escape(c)}</th>" for c in header_cells])
    html_rows.append(f"<tr>{th_html}</tr>")

    # Column Numbers Row (e.g. 1 | 2 | 3) matching official GR standard
    col_nums = [str(i) for i in range(1, len(header_cells) + 1)]
    col_num_tds = "".join([f"<td>{c}</td>" for c in col_nums])
    html_rows.append(f"<tr class='col-num-row'>{col_num_tds}</tr>")

    # Data Rows
    for row in rows_data[1:]:
        cells_html = []
        for c_idx, cell in enumerate(row):
            formatted_cell = to_devanagari_digits(cell) if (is_marathi and c_idx == 0) else cell
            escaped = html.escape(formatted_cell).replace("\n", "<br>")
            cells_html.append(f"<td>{escaped}</td>")
        html_rows.append("<tr>" + "".join(cells_html) + "</tr>")

    return "<table class='gr-table'>" + "".join(html_rows) + "</table>"


def parse_markdown_to_gr_data(
    full_content: str,
    metadata: Optional[Dict[str, Any]] = None,
    is_marathi: bool = True
) -> Dict[str, Any]:
    """
    Parses a Markdown GR document into structured sections for the template engine.
    """
    meta = metadata or {}
    lines = [l.strip() for l in full_content.splitlines() if l.strip()]
    num_lines = len(lines)

    subject_lines = []
    header_lines = []
    references = []
    preamble_lines = []
    decision_lines = []
    table_lines = []
    distribution = []

    i = 0
    header_found = False
    ref_found = False
    dec_found = False
    copy_found = False

    while i < num_lines:
        line = lines[i]

        # 1. Subject Summary Box (lines before Header Block)
        if not header_found and not ("महाराष्ट्र शासन" in line or "GOVERNMENT OF MAHARASHTRA" in line or line.startswith("# महाराष्ट्र शासन")):
            subject_lines.append(line.replace("#", "").strip())
            i += 1
            continue

        # 2. Main Header Block
        if not header_found and ("महाराष्ट्र शासन" in line or "GOVERNMENT OF MAHARASHTRA" in line or line.startswith("# महाराष्ट्र शासन")):
            header_found = True
            while i < num_lines:
                curr = lines[i]
                if any(k in curr for k in ["वाचा :-", "वाचा -", "Read :-", "Read -", "संदर्भ :-", "संदर्भ -", "प्रस्तावना :-", "Preamble :-", "शासन निर्णय-", "आदेश-", "GOVERNMENT RESOLUTION-"]):
                    break
                header_lines.append(curr.replace("#", "").strip())
                i += 1
            continue

        # 3. References Block
        if any(line.startswith(k) or line == k for k in ["वाचा :-", "वाचा -", "Read :-", "Read -", "संदर्भ :-", "संदर्भ -"]):
            ref_found = True
            i += 1
            while i < num_lines:
                curr = lines[i]
                if any(k in curr for k in ["प्रस्तावना :-", "प्रस्तावना -", "Preamble :-", "Preamble -", "शासन निर्णय-", "आदेश-", "GOVERNMENT RESOLUTION-"]):
                    break
                if curr.startswith("(") or re.match(r"^[\d०-९]+\.", curr):
                    references.append(curr)
                i += 1
            continue

        # 4. Preamble Block
        if any(line.startswith(k) or line == k for k in ["प्रस्तावना :-", "प्रस्तावना -", "Preamble :-", "Preamble -"]):
            i += 1
            while i < num_lines:
                curr = lines[i]
                if any(k in curr for k in ["शासन निर्णय-", "आदेश-", "GOVERNMENT RESOLUTION-"]):
                    break
                preamble_lines.append(curr)
                i += 1
            continue

        # 5. Tables
        if "|" in line and not any(k in line for k in ["विषय", "Subject", "संदर्भ", "Reference"]):
            while i < num_lines and ("|" in lines[i] or set(lines[i].strip()) <= {"-", ":", " ", "+"}):
                if lines[i].strip():
                    table_lines.append(lines[i])
                i += 1
            continue

        # 6. Decision Section
        if any(line.startswith(k) or line == k for k in ["शासन निर्णय-", "आदेश-", "GOVERNMENT RESOLUTION-", "शासन निर्णय :-"]):
            dec_found = True
            i += 1
            while i < num_lines:
                curr = lines[i]
                if curr.startswith("प्रत,") or curr.startswith("Copy to") or "महाराष्ट्राचे राज्यपाल" in curr or "Governor of Maharashtra" in curr:
                    break
                if "|" in curr:
                    break
                decision_lines.append(curr)
                i += 1
            continue

        # 7. Distribution List
        if line.startswith("प्रत,") or line.startswith("Copy to"):
            copy_found = True
            i += 1
            while i < num_lines:
                curr = lines[i]
                if re.match(r"^[\d०-९]+[\)\.]", curr) or curr.startswith("-") or curr.startswith("*"):
                    distribution.append(curr)
                i += 1
            continue

        i += 1

    table_html = parse_markdown_table_to_html(table_lines, is_marathi=is_marathi) if table_lines else ""

    return {
        "department": meta.get("department", ""),
        "gr_ref_number": meta.get("gr_ref_number", ""),
        "gazette_date": meta.get("gazette_date", ""),
        "subject_summary": "\n".join(subject_lines) if subject_lines else meta.get("subject", ""),
        "references": references if references else meta.get("references", []),
        "preamble": "\n".join(preamble_lines) if preamble_lines else meta.get("preamble", ""),
        "decision_points": decision_lines if decision_lines else meta.get("decision_points", []),
        "breakdown_table_html": table_html,
        "governor_statement": meta.get("governor_statement", ""),
        "officer_name": meta.get("officer_name", ""),
        "officer_designation": meta.get("officer_designation", ""),
        "distribution_list": distribution if distribution else meta.get("distribution_list", [])
    }


def render_gr_html(
    data: Dict[str, Any],
    is_marathi: bool = True
) -> str:
    """
    Renders structured GR data into a complete, pixel-identical HTML document
    matching authentic Maharashtra Government Gazette standards.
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
            font-display: block;
        }}
        @font-face {{
            font-family: 'NotoSansDevanagari';
            src: url('data:font/ttf;base64,{bold_b64}') format('truetype');
            font-weight: bold;
            font-style: normal;
            font-display: block;
        }}
        """

    # 1. Subject Summary Box (Page 1 Top Right - ~48% width)
    subject_text = data.get("subject_summary", "").strip()
    if is_marathi and subject_text and not subject_text.endswith("."):
        subject_text += "."
    subject_html = f"<div class='gr-top-right'>{html.escape(subject_text).replace(chr(10), '<br>')}</div><div class='clear-fix'></div>" if subject_text else ""

    # 2. Main Centered Header Block
    gov_title = "महाराष्ट्र शासन" if is_marathi else "GOVERNMENT OF MAHARASHTRA"
    dept_title = data.get("department", "")
    ref_num_label = "शासन निर्णय क्रमांक:" if is_marathi else "Government Resolution No.:"
    gr_ref = format_gr_reference_code(data.get("gr_ref_number", ""))
    addr_line = "हुतात्मा राजगुरु चौक, मुख्य इमारत, दुसरा मजला,<br>मंत्रालय, मुंबई-४०० ०३२." if is_marathi else "Hutatma Rajguru Chowk, Main Building, 2nd Floor,<br>Mantralaya, Mumbai - 400 032."
    date_label = "दिनांक :" if is_marathi else "Date:"
    gazette_date = data.get("gazette_date", "")

    header_html = f"""
    <div class='gr-header-block'>
        <div class='gr-title'>{html.escape(gov_title)}</div>
        <div class='gr-dept'>{html.escape(dept_title)}</div>
        <div class='gr-ref-num'>{ref_num_label} {html.escape(gr_ref)}</div>
        <div class='gr-addr'>{addr_line}</div>
        <div class='gr-date'>{date_label} {html.escape(gazette_date)}</div>
    </div>
    """

    # 3. References Block
    references_list = data.get("references", [])
    ref_html_items = []
    if references_list:
        ref_title = "वाचा :-" if is_marathi else "Read :-"
        ref_html_items.append(f"<div class='gr-ref-title'><b>{ref_title}</b></div>")
        for idx, ref_item in enumerate(references_list, start=1):
            num_prefix = f"({to_devanagari_digits(idx)})" if is_marathi else f"({idx})"
            clean_item = ref_item.strip()
            if not clean_item.startswith("("):
                clean_item = f"{num_prefix} {clean_item}"
            ref_html_items.append(f"<div class='gr-ref-item'>{html.escape(clean_item)}</div>")
    references_html = "\n".join(ref_html_items)

    # 4. Preamble Block
    preamble_text = data.get("preamble", "").strip()
    preamble_html = ""
    if preamble_text:
        preamble_title = "प्रस्तावना :-" if is_marathi else "Preamble :-"
        preamble_rendered = _render_markdown_fragment(preamble_text)
        preamble_html = f"<div class='gr-heading'><b>{preamble_title}</b></div>\n<div class='gr-p'>{preamble_rendered}</div>"

    # 5. Government Decision Block
    decision_points = data.get("decision_points", [])
    decision_title = "शासन निर्णय-" if is_marathi else "GOVERNMENT RESOLUTION-"
    decision_html_items = [f"<div class='gr-heading'><b>{decision_title}</b></div>"]

    if isinstance(decision_points, list):
        for idx, pt in enumerate(decision_points, start=1):
            num_str = f"{to_devanagari_digits(idx)}." if is_marathi else f"{idx}."
            pt_clean = pt.strip()
            if not re.match(r"^[\d०-९]+\.", pt_clean):
                pt_clean = f"{num_str} {pt_clean}"
            pt_rendered = _render_markdown_fragment(pt_clean)
            decision_html_items.append(f"<div class='gr-num-p'>{pt_rendered}</div>")
    elif isinstance(decision_points, str) and decision_points.strip():
        decision_html_items.append(f"<div class='gr-p'>{_render_markdown_fragment(decision_points)}</div>")

    decision_html = "\n".join(decision_html_items)

    # 6. Financial Breakdown Table
    table_html = data.get("breakdown_table_html", "")

    # 7. Governor Authorization & Dynamic Digital Signature Block
    gov_statement = data.get("governor_statement") or ("महाराष्ट्राचे राज्यपाल यांच्या आदेशानुसार व नावाने," if is_marathi else "By order and in the name of the Governor of Maharashtra,")
    officer_name = data.get("officer_name", "")
    officer_desig = data.get("officer_designation", "")
    dept_short = data.get("department", "महाराष्ट्र शासन" if is_marathi else "Government of Maharashtra")

    clean_name_stamp = officer_name.replace("(", "").replace(")", "").replace("श्री.", "").replace("Shri.", "").strip().upper() or "AUTHORIZED SIGNATORY"
    date_stamp = gazette_date or "2026.07.15"

    sig_block_html = f"""
    <div class='gr-sig-wrapper'>
        <div class='gr-governor'>{html.escape(gov_statement)}</div>
        <div class='gr-sig-box'>
            <div class='gr-dig-stamp'>
                <div class='stamp-name'><b>Digitally signed by {html.escape(clean_name_stamp)}</b></div>
                <div class='stamp-details'>
                    DN: c=IN, o=GOVERNMENT OF MAHARASHTRA, ou={html.escape(dept_short)}<br>
                    Date: {html.escape(date_stamp)} 15:45:17 +05'30'
                </div>
            </div>
            {f"<div class='gr-sig-name'><b>({html.escape(officer_name)})</b></div>" if officer_name else ""}
            {f"<div class='gr-sig-desig'>{html.escape(officer_desig)}, {html.escape(gov_title)}</div>" if officer_desig else ""}
        </div>
    </div>
    """

    # 8. Copy Distribution List
    dist_list = data.get("distribution_list", [])
    dist_html_items = []
    if dist_list:
        dist_title = "प्रति," if is_marathi else "Copy to,"
        dist_html_items.append(f"<div class='gr-copy-heading'><b>{dist_title}</b></div>")
        for idx, dist_item in enumerate(dist_list, start=1):
            num_prefix = f"{to_devanagari_digits(idx)})" if is_marathi else f"{idx})"
            item_clean = dist_item.strip()
            if not re.match(r"^[\d०-९]+[\)\.]", item_clean):
                item_clean = f"{num_prefix} {item_clean}"
            dist_html_items.append(f"<div class='gr-copy-item'>{html.escape(item_clean)}</div>")
    dist_html = "\n".join(dist_html_items)

    complete_html = f"""<!DOCTYPE html>
<html lang="{"mr" if is_marathi else "en"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Government Resolution</title>
<style>
{font_face_style}

@page {{
    size: A4;
    margin: 22mm 16mm 18mm 16mm;
}}

body {{
    font-family: 'NotoSansDevanagari', 'Noto Sans Devanagari', 'Nirmala UI', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    font-size: 13.5px;
    line-height: 1.6;
    color: #000000;
    background: #ffffff;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact;
}}

.gr-container {{
    width: 100%;
}}

/* Alignment Utilities */
.text-right {{ text-align: right !important; }}
.text-center {{ text-align: center !important; }}
.text-left {{ text-align: left !important; }}
.text-justify {{ text-align: justify !important; text-justify: inter-word; }}

/* Top Right Subject Summary Box (Page 1 - ~48% width) */
.gr-top-right {{
    float: right;
    width: 48%;
    text-align: justify;
    font-size: 13.5px;
    line-height: 1.5;
    margin-bottom: 16px;
    font-weight: 500;
    color: #000000;
}}

.clear-fix {{
    clear: both;
}}

/* Centered Main Header Block */
.gr-header-block {{
    clear: both;
    text-align: center;
    margin-top: 10px;
    margin-bottom: 22px;
    padding-bottom: 0px;
}}

.gr-title {{
    font-size: 18px;
    font-weight: 800;
    color: #000000;
    margin-bottom: 4px;
    letter-spacing: 0.3px;
}}

.gr-dept {{
    font-size: 15px;
    font-weight: 700;
    color: #000000;
    margin-bottom: 4px;
}}

.gr-ref-num {{
    font-size: 13.5px;
    font-weight: 700;
    color: #000000;
    margin-bottom: 4px;
}}

.gr-addr {{
    font-size: 12.5px;
    color: #000000;
    line-height: 1.45;
}}

.gr-date {{
    font-size: 13px;
    font-weight: 700;
    color: #000000;
    margin-top: 4px;
}}

/* Reference Block */
.gr-ref-title {{
    font-size: 13.5px;
    font-weight: 700;
    color: #000000;
    margin-top: 16px;
    margin-bottom: 6px;
}}

.gr-ref-item {{
    font-size: 13px;
    line-height: 1.55;
    margin-left: 36px;
    text-indent: -36px;
    margin-bottom: 5px;
    text-align: justify;
    color: #000000;
}}

/* Headings */
.gr-heading {{
    font-size: 14px;
    font-weight: 700;
    color: #000000;
    margin-top: 18px;
    margin-bottom: 8px;
}}

/* Body Paragraphs */
.gr-p {{
    font-size: 13.5px;
    line-height: 1.65;
    text-align: justify;
    text-justify: inter-word;
    margin-bottom: 10px;
    text-indent: 28px;
    color: #000000;
}}

.gr-num-p {{
    font-size: 13.5px;
    line-height: 1.65;
    text-align: justify;
    text-justify: inter-word;
    margin-left: 28px;
    text-indent: -28px;
    margin-bottom: 10px;
    color: #000000;
}}

/* Authentic Government Gazette Table Grid */
table.gr-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0;
    font-size: 12.5px;
    page-break-inside: avoid;
    border: 1.5px solid #000000;
}}

table.gr-table th, table.gr-table td {{
    border: 1px solid #000000;
    padding: 7px 10px;
    text-align: center;
    vertical-align: middle;
}}

table.gr-table th {{
    background-color: #f8f9fa;
    font-weight: 700;
    color: #000000;
}}

tr.col-num-row td {{
    font-style: italic;
    font-size: 11.5px;
    padding: 3px 10px;
}}

/* Signature & Governor Block */
.gr-sig-wrapper {{
    margin-top: 28px;
    margin-bottom: 24px;
    page-break-inside: avoid;
}}

.gr-governor {{
    font-weight: 700;
    font-size: 13.5px;
    margin-bottom: 14px;
    text-align: center;
    color: #000000;
}}

.gr-sig-box {{
    width: 340px;
    margin-left: auto;
    text-align: center;
}}

.gr-dig-stamp {{
    border: 1px dashed #666666;
    background-color: #fafafa;
    padding: 6px 10px;
    margin-bottom: 8px;
    font-size: 9.5px;
    line-height: 1.35;
    text-align: left;
    color: #333333;
    display: inline-block;
    width: 100%;
    box-sizing: border-box;
}}

.stamp-name {{
    font-size: 11px;
    color: #000000;
    margin-bottom: 2px;
}}

.stamp-details {{
    font-family: monospace, sans-serif;
    font-size: 9px;
    color: #444444;
}}

.gr-sig-name {{
    font-weight: 700;
    font-size: 14px;
    color: #000000;
    margin-top: 4px;
}}

.gr-sig-desig {{
    font-size: 13px;
    color: #000000;
}}

/* Distribution List Section */
.gr-copy-heading {{
    font-size: 13.5px;
    font-weight: 700;
    color: #000000;
    margin-top: 22px;
    margin-bottom: 6px;
}}

.gr-copy-item {{
    font-size: 12.5px;
    line-height: 1.55;
    margin-left: 28px;
    text-indent: -28px;
    margin-bottom: 4px;
    color: #000000;
}}
</style>
</head>
<body>
<div class="gr-container">
{subject_html}
{header_html}
{references_html}
{preamble_html}
{decision_html}
{table_html}
{sig_block_html}
{dist_html}
</div>
</body>
</html>"""

    return complete_html
