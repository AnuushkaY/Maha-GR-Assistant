import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.routes import router

app = FastAPI(
    title="GR Draft Generator API",
    version="1.0"
)

# ----------------------------
# Enable CORS
# ----------------------------
# Note: allow_credentials must be False when allow_origins is "*" -
# browsers reject the combination of wildcard origin + credentials.
# Since this API doesn't use cookies/session auth, credentials aren't
# needed, so this is safe for the hackathon/demo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # For hackathon/demo
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# Serve Source & Finalized PDFs
# ----------------------------
from urllib.parse import unquote
from fastapi import HTTPException
from fastapi.responses import FileResponse
from typing import Optional

PDF_DIR = os.path.join(
    os.path.dirname(__file__),
    "data",
    "pdfs"
)
BACKEND_DIR = os.path.dirname(__file__)


def _resolve_pdf_file_path(requested_path: str) -> Optional[str]:
    clean_path = unquote(requested_path).strip("/")

    # Direct match in PDF_DIR
    target = os.path.join(PDF_DIR, clean_path)
    if os.path.isfile(target):
        return target

    filename = os.path.basename(clean_path)
    if not filename.endswith(".pdf"):
        filename += ".pdf"

    # Search recursively in PDF_DIR
    for root, _, files in os.walk(PDF_DIR):
        for f in files:
            if f.lower() == filename.lower():
                return os.path.join(root, f)

    # Search in BACKEND_DIR (finalized_grs, root, etc.)
    for root, _, files in os.walk(BACKEND_DIR):
        if "venv" in root or "env" in root or "__pycache__" in root:
            continue
        for f in files:
            if f.lower() == filename.lower():
                return os.path.join(root, f)

    return None


@app.get("/pdfs/{file_path:path}")
def serve_pdf(file_path: str):
    found_path = _resolve_pdf_file_path(file_path)
    if found_path and os.path.exists(found_path):
        return FileResponse(
            found_path,
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={os.path.basename(found_path)}"}
        )
    raise HTTPException(status_code=404, detail=f"PDF file '{file_path}' not found.")

# ----------------------------
# Home Route
# ----------------------------
@app.get("/")
def home():
    return {
        "message": "GR Draft Generator Backend is Running!"
    }

# ----------------------------
# API Routes
# ----------------------------
app.include_router(router)