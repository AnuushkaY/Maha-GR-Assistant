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
# Serve Source PDFs
# (backs the pdf_url links attached to citations in routes.py)
# ----------------------------
PDF_DIR = os.path.join(
    os.path.dirname(__file__),
    "data",
    "pdfs"
)

app.mount(
    "/pdfs",
    StaticFiles(directory=PDF_DIR),
    name="pdfs"
)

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