import glob
import os
import sys
from playwright.sync_api import sync_playwright
import pypdf

sys.stdout.reconfigure(encoding='utf-8')

chrome_paths = glob.glob(r'C:\Users\SHREYA\AppData\Local\ms-playwright\chromium-*\chrome-win64\chrome.exe')
exec_path = chrome_paths[0] if chrome_paths else None

html = '''<!DOCTYPE html>
<html>
<head>
<style>
@page {
    size: A4;
    margin-top: 22mm;
    margin-bottom: 18mm;
    margin-left: 16mm;
    margin-right: 16mm;
}
body {
    font-family: 'Noto Sans Devanagari', 'Nirmala UI', sans-serif;
    font-size: 13px;
}
</style>
</head>
<body>
<div style="height: 1200px;">
    <h1>महाराष्ट्र शासन - Page 1</h1>
    <p>Page 1 content...</p>
</div>
<div>
    <h1>पृष्ठ २</h1>
    <p>Page 2 content...</p>
</div>
</body>
</html>'''

header_template = '''
<style>
    /* Chromium header template styles */
    .header-container {
        font-family: 'Noto Sans Devanagari', sans-serif;
        font-size: 10px;
        width: 100%;
        margin: 0 16mm;
        font-weight: bold;
        border-bottom: 2px double #000;
        padding-bottom: 3px;
        color: #000;
    }
</style>
<div class="header-container">
    शासन निर्णय क्रमांक: वाहतु-१६२६/प्र.क्र.८४ (भाग-२)/ना.पु.२९
</div>
'''

footer_template = '''
<div style="font-family: 'Noto Sans Devanagari', sans-serif; font-size: 10px; width: 100%; margin: 0 16mm; text-align: right; color: #000;">
    पृष्ठ <span class="totalPages"></span> पैकी <span class="pageNumber"></span>
</div>
'''

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=exec_path) if exec_path else p.chromium.launch()
    page = browser.new_page()
    page.set_content(html, wait_until="networkidle")
    page.pdf(
        path='test_header_footer.pdf',
        format='A4',
        display_header_footer=True,
        header_template=header_template,
        footer_template=footer_template,
        margin={'top': '22mm', 'bottom': '18mm', 'left': '16mm', 'right': '16mm'},
        print_background=True
    )
    browser.close()

reader = pypdf.PdfReader('test_header_footer.pdf')
for idx, p in enumerate(reader.pages):
    print(f'=== Page {idx+1} ===')
    print(p.extract_text())
