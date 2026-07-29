import json
import os
import re

from pdf2image import convert_from_path
import pytesseract
from langdetect import detect


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = os.path.join(
    os.path.dirname(__file__),
    "data",
    "pdfs"
)

OUTPUT_JSON = os.path.join(
    os.path.dirname(__file__),
    "data",
    "all_chunks.json"
)

POPPLER_PATH = r"C:\poppler\poppler-26.02.0\Library\bin"

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# --------------------------------------------------
# OCR
# --------------------------------------------------

def extract_text_from_scanned_pdf(pdf_path):

    images = convert_from_path(
        pdf_path,
        dpi=300,
        poppler_path=POPPLER_PATH
    )

    full_text = ""

    for image in images:

        text = pytesseract.image_to_string(
            image,
            lang="mar+eng"
        )

        full_text += text + "\n"

    return full_text


# --------------------------------------------------
# Language Detection
# --------------------------------------------------

def detect_language(text):

    try:
        return detect(text[:5000])

    except:
        return "unknown"


# --------------------------------------------------
# Department Mapping
# --------------------------------------------------

DEPARTMENTS = {

    "विधी व न्याय विभाग": "Law and Judiciary",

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
        "Agriculture"
}


def detect_department(text):

    for marathi_name, english_name in DEPARTMENTS.items():

        if marathi_name in text:

            return english_name

    return "Unknown"


def get_department(pdf_path, text):

    folder_name = os.path.basename(
        os.path.dirname(pdf_path)
    )

    if folder_name.lower() != "pdfs":

        return folder_name

    return detect_department(text)


# --------------------------------------------------
# Extract GR Date
# --------------------------------------------------

def extract_gr_date(first_chunk):

    lines = first_chunk.splitlines()

    for line in lines[:20]:

        if any(word in line for word in [

            "दिनांक",
            "वदनाांक",
            "दिनाक",
            "दिनांक:"
        ]):

            match = re.search(
                r"(\d{1,2}\s+[^\d\s,\.]+\s*,?\s*\d{4})",
                line
            )

            if match:
                return match.group(1)

            match = re.search(
                r"(\d{1,2}[/-]\d{1,2}[/-]\d{4})",
                line
            )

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

    department = get_department(pdf_path, text)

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

    for pdf in pdf_paths:

        try:

            print(f"Processing: {os.path.basename(pdf)}")

            chunks = process_pdf(pdf)

            all_chunks.extend(chunks)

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

    print("=" * 60)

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