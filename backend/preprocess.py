
import json
import os
import re
import sys

from pdf2image import convert_from_path
import pytesseract
from langdetect import detect


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------
#
# Supports optional CLI args for batch processing:
#   python preprocess.py                                  -> default folder/file
#   python preprocess.py data/pdfs_batch1                 -> custom input folder, default output
#   python preprocess.py data/pdfs_batch1 data/chunks/batch1_chunks.json  -> both custom
#
# Each batch should get its own output filename so nothing gets
# overwritten — that way a partially-failed ingest.py run on one batch
# can always be resumed later without needing the source PDFs to still
# be sitting in the folder.

if len(sys.argv) > 1:
    ROOT = sys.argv[1]
else:
    ROOT = os.path.join(
        os.path.dirname(__file__),
        "data",
        "pdfs"
    )

if len(sys.argv) > 2:
    OUTPUT_JSON = sys.argv[2]
else:
    OUTPUT_JSON = os.path.join(
        os.path.dirname(__file__),
        "data",
        "chunks",
        "all_chunks.json"
    )

import subprocess

def extract_text_from_scanned_pdf(pdf_path):
    try:
        res = subprocess.run(["pdftotext", pdf_path, "-"], capture_output=True, text=True)
        out = res.stdout.strip()
        if len(out) > 50:
            return out
    except Exception:
        pass

    try:
        kwargs = {}
        if os.name == 'nt' and os.path.exists(POPPLER_PATH):
            kwargs["poppler_path"] = POPPLER_PATH
        images = convert_from_path(pdf_path, dpi=300, **kwargs)
        full_text = ""
        for image in images:
            text = pytesseract.image_to_string(image, lang="mar+eng")
            full_text += text + "\n"
        return full_text
    except Exception as e:
        print(f"Error extracting text from {pdf_path}: {e}")
        return ""


# --------------------------------------------------
# Language Detection
# --------------------------------------------------

def detect_language(text):

    try:
        return detect(text[:5000])

    except Exception:
        return "unknown"


# --------------------------------------------------
# Department Mapping
# --------------------------------------------------
#
# NOTE: this list is almost certainly incomplete — it's missing at least
# "मृद व जलसंधारण विभाग" (Soil and Water Conservation), which is the
# department in the actual sample GR used elsewhere in this project.
# Add every department you expect to see in your PDF corpus here; any
# text that doesn't match one of these Marathi strings falls through to
# "Unknown" and won't be filterable by department later. Worth running
# preprocessing once and grepping for "Unknown" in the output metadata
# before doing the full ingest, so you can catch gaps early rather than
# discovering them after everything's already in ChromaDB.

DEPARTMENTS = {

    "उच्च व तंत्र शिक्षण विभाग":
        "Higher and Technical Education",

    "महसूल विभाग":
        "Revenue",

    "ग्राम विकास विभाग":
        "Rural Development",

    "शालेय शिक्षण विभाग":
        "School Education",

    "आरोग्य विभाग":
        "Health",

    "वित्त विभाग":
        "Finance",

    "कृषी विभाग":
        "Agriculture",

    "मृद व जलसंधारण विभाग":
        "Soil and Water Conservation",

    "कृषि, पशुसंवर्धन, दुग्धव्यवसाय विकास व मत्स्यव्यवसाय विभाग":
        "Agriculture, Animal Husbandry, Dairy Development and Fisheries",

    "कौशल्य, रोजगार, उद्योजकता व नाविन्यता विभाग":
        "Skill Development, Employment, Entrepreneurship and Innovation",

    "ऊर्जा विभाग":
        "Energy",
    
    "इलेक्ट्रॉनिक्स, माहिती तंत्रज्ञान व कृत्रिम बुद्धिमत्ता विभाग":
        "Electronics, Information Technology and Artificial Intelligence"
}

# Matches "महाराष्ट्र शासन" while tolerating OCR-inserted extra
# whitespace between characters/words (e.g. "महाराष्ट्र  शासन"
# or "म हाराष्ट्र शासन"), since Tesseract Marathi OCR sometimes
# breaks conjuncts apart with stray spaces.
HEADER_MARKER_PATTERN = re.compile(
    r"म\s*ह\s*ा\s*र\s*ा\s*ष\s*्\s*ट\s*्\s*र\s*्?\s+श\s*ा\s*स\s*न"
)


def detect_department(text):
    text_clean = text.replace(" ", "").replace("\n", "")

    if "इलेक्ट्रॉन" in text or "माहितीतंत्रज्ञान" in text_clean or "मानहतीतंत्रज्ञान" in text_clean or "BharatNet" in text:
        return "Electronics, Information Technology and Artificial Intelligence"
    if "ऊर्जा" in text or "ऊजा" in text or "ऊजीकरण" in text:
        return "Energy"
    if "उच्चवतंत्र" in text_clean or "उच्चवतांत्र" in text_clean or "उच्चितंत्र" in text_clean or "ग्रंथालर्" in text or "महाणवद्यालय" in text:
        return "Higher and Technical Education"
    if "कौशल्य" in text or "रोजगार" in text or "व्यवसायशिक्षण" in text_clean or "व्यशि" in text:
        return "Skill Development, Employment, Entrepreneurship and Innovation"
    if "कृषि" in text or "कृषी" in text or "कृनष" in text or "सिंचन" in text:
        return "Agriculture"
    if "विधी" in text or "न्याय" in text:
        return "Law and Judiciary"
    if "महसूल" in text:
        return "Revenue"
    if "ग्रामविकास" in text_clean:
        return "Rural Development"
    if "शालेयशिक्षण" in text_clean:
        return "School Education"
    if "आरोग्य" in text:
        return "Health"
    if "वित्त" in text:
        return "Finance"
    if "मृद" in text or "जलसंधारण" in text:
        return "Soil and Water Conservation"

    return "Unknown"


# --------------------------------------------------
# Extract GR Date
# --------------------------------------------------

def extract_gr_date(first_chunk):
    lines = first_chunk.splitlines()
    for line in lines[:30]:
        line_s = line.strip()
        if any(word in line_s for word in ["दिनांक", "वदनाांक", "दिनाक", "शदनांक", "धदनांक", "नदनांक"]):
            match = re.search(r"(\d{1,2}\s+[^\d\s,\.]+\s*,?\s*\d{4})", line_s)
            if match:
                return match.group(1)
            match = re.search(r"(\d{1,2}[/-]\d{1,2}[/-]\d{4})", line_s)
            if match:
                return match.group(1)
    return "Unknown"


# --------------------------------------------------
# Chunking (Without LangChain)
# --------------------------------------------------

def create_chunks(
    text,
    chunk_size=1000,
    chunk_overlap=200
):

    chunks = []

    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end]

        chunks.append(chunk)

        start += chunk_size - chunk_overlap

    return chunks


# --------------------------------------------------
# Clean OCR Text
# --------------------------------------------------

def clean_text(text):

    text = re.sub(r"\n+", "\n", text)

    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()


# --------------------------------------------------
# Process One PDF
# --------------------------------------------------

def process_pdf(pdf_path):

    document_name = os.path.basename(pdf_path)

    text = extract_text_from_scanned_pdf(pdf_path)

    text = clean_text(text)

    language = detect_language(text)

    department = detect_department(text)

    gr_date = extract_gr_date(text)

    chunks = create_chunks(text)

    chunk_data = []

    for i, chunk in enumerate(chunks, start=1):

        chunk_dict = {

            "id": f"{document_name}_chunk_{i}",

            "text": chunk,

            "metadata": {

                "document": document_name,

                "language": language,

                "department": department,

                "date": gr_date,

                "chunk_number": i,

                "source": pdf_path

            }

        }

        chunk_data.append(chunk_dict)

    return chunk_data


# --------------------------------------------------
# Find All PDFs
# --------------------------------------------------

def get_all_pdf_paths(root_folder):

    pdf_paths = []

    for root, dirs, files in os.walk(root_folder):

        for file in files:

            if file.lower().endswith(".pdf"):

                pdf_paths.append(
                    os.path.join(root, file)
                )

    return pdf_paths


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("Government Resolution Preprocessing")
    print("=" * 60)

    pdf_paths = get_all_pdf_paths(ROOT)

    print(f"\nFound {len(pdf_paths)} PDF(s)\n")

    all_chunks = []
    unknown_department_docs = []

    for pdf in pdf_paths:

        try:

            print(f"Processing: {os.path.basename(pdf)}")

            chunks = process_pdf(pdf)

            all_chunks.extend(chunks)

            if chunks and chunks[0]["metadata"]["department"] == "Unknown":
                unknown_department_docs.append(os.path.basename(pdf))

            print(
                f"Generated {len(chunks)} chunk(s)\n"
            )

        except Exception as e:

            print(f"Error processing {pdf}")

            print(e)

            print()

    print("=" * 60)

    print(f"Total PDFs   : {len(pdf_paths)}")

    print(f"Total Chunks : {len(all_chunks)}")

    if unknown_department_docs:
        print(f"\nWARNING: {len(unknown_department_docs)} PDF(s) had no "
              f"department match (tagged 'Unknown'):")
        for name in unknown_department_docs:
            print(f"  - {name}")
        print("Consider adding their department's Marathi heading to "
              "DEPARTMENTS before ingesting, or they won't be filterable "
              "by department later.")

    print("=" * 60)

    os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)

    with open(
        OUTPUT_JSON,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            all_chunks,
            f,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nChunks saved to:\n{OUTPUT_JSON}")

    if all_chunks:

        print("\nSample Metadata:")

        print(all_chunks[0]["metadata"])

    print("\nPreprocessing completed successfully.")