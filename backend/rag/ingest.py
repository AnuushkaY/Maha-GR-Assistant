import json
import os
import sys
import time

import chromadb
from dotenv import load_dotenv
from google import genai

# ----------------------------
# Load Environment Variables
# ----------------------------
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found in .env"
    )

# ----------------------------
# Initialize Gemini
# ----------------------------
client_genai = genai.Client(api_key=GEMINI_API_KEY)

# ----------------------------
# Initialize ChromaDB
# ----------------------------
DB_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")

chroma_client = chromadb.PersistentClient(path=DB_DIR)

collection = chroma_client.get_or_create_collection(
    name="maharashtra_grs"
)

# ----------------------------
# Config
# ----------------------------
BATCH_SIZE = 20            # save to ChromaDB every N chunks
MAX_RETRIES = 5             # retries per chunk on rate-limit errors
INITIAL_BACKOFF_SECONDS = 2  # doubles each retry (2, 4, 8, 16, 32)


# ----------------------------
# Gemini Embedding (with 429 retry)
# ----------------------------
def get_gemini_embedding(text: str) -> list[float]:
    """
    Generate embeddings using Gemini, retrying with exponential
    backoff if the API returns a rate-limit (429) style error.
    """

    backoff = INITIAL_BACKOFF_SECONDS

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            response = client_genai.models.embed_content(
                model="gemini-embedding-001",
                contents=text
            )

            return response.embeddings[0].values

        except Exception as e:

            error_text = str(e).lower()

            is_rate_limit = (
                "429" in error_text
                or "rate limit" in error_text
                or "resource_exhausted" in error_text
                or "quota" in error_text
            )

            if is_rate_limit and attempt < MAX_RETRIES:

                print(
                    f"    Rate limited (attempt {attempt}/{MAX_RETRIES}). "
                    f"Retrying in {backoff}s..."
                )

                time.sleep(backoff)
                backoff *= 2
                continue

            # Not a rate-limit error, or retries exhausted -> re-raise
            raise

    # Should not be reached, but keeps type-checkers happy
    raise RuntimeError("Failed to generate embedding after retries.")


# ----------------------------
# Fetch Already-Ingested IDs
# (enables resuming a partial ingestion run)
# ----------------------------
def get_existing_ids() -> set:

    try:
        existing = collection.get(include=[])
        return set(existing.get("ids", []))

    except Exception as e:
        print(f"Warning: could not fetch existing IDs ({e}). "
              f"Proceeding as if the collection is empty.")
        return set()


# ----------------------------
# Save a Batch to ChromaDB
# ----------------------------
def save_batch(ids, documents, embeddings, metadatas):

    if not ids:
        return

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(f"    Saved batch of {len(ids)} chunk(s) to ChromaDB.")


# ----------------------------
# Ingest Chunks
# ----------------------------
def ingest_chunks(file_path: str):

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"\nChunk file not found:\n{file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    print(f"\nLoaded {len(chunks)} chunks.\n")

    # ----------------------------
    # Skip chunks already stored
    # (resume support)
    # ----------------------------
    existing_ids = get_existing_ids()

    if existing_ids:
        print(f"Found {len(existing_ids)} chunk(s) already in ChromaDB. "
              f"These will be skipped.\n")

    print("Generating Gemini embeddings...\n")

    batch_ids = []
    batch_documents = []
    batch_embeddings = []
    batch_metadatas = []

    total_saved = 0
    total_skipped = 0
    total_failed = 0

    for index, chunk in enumerate(chunks, start=1):

        chunk_id = chunk.get("id", f"chunk_{index}")

        # ----------------------------
        # Skip duplicates already ingested
        # ----------------------------
        if chunk_id in existing_ids:
            total_skipped += 1
            continue

        try:

            text = chunk.get("text", "").strip()

            if not text:
                print(f"Skipping empty chunk {index} ({chunk_id})")
                continue

            metadata = chunk.get("metadata", {})

            # Only default to ACTIVE if the upstream generator hasn't
            # already set a status (e.g. a GR marked superseded/amended).
            # Previously this unconditionally overwrote status -> ACTIVE
            # for every chunk, which would have clobbered any lifecycle
            # metadata your pipeline sets.
            metadata.setdefault("status", "ACTIVE")

            embedding = get_gemini_embedding(text)

            batch_ids.append(chunk_id)
            batch_documents.append(text)
            batch_embeddings.append(embedding)
            batch_metadatas.append(metadata)

            if index % 10 == 0 or index == len(chunks):
                print(f"Processed {index}/{len(chunks)} chunks")

            # ----------------------------
            # Save every BATCH_SIZE chunks
            # (so a crash/rate-limit later doesn't lose earlier work)
            # ----------------------------
            if len(batch_ids) >= BATCH_SIZE:

                save_batch(
                    batch_ids,
                    batch_documents,
                    batch_embeddings,
                    batch_metadatas
                )

                total_saved += len(batch_ids)

                batch_ids = []
                batch_documents = []
                batch_embeddings = []
                batch_metadatas = []

        except Exception as e:
            print(f"Error processing chunk {index} ({chunk_id}): {e}")
            total_failed += 1

    # ----------------------------
    # Save whatever is left in the final partial batch
    # ----------------------------
    if batch_ids:
        save_batch(
            batch_ids,
            batch_documents,
            batch_embeddings,
            batch_metadatas
        )
        total_saved += len(batch_ids)

    print("=" * 50)
    print(f"Newly stored : {total_saved} chunk(s)")
    print(f"Skipped      : {total_skipped} chunk(s) (already ingested)")
    print(f"Failed       : {total_failed} chunk(s)")
    print("ChromaDB updated successfully.")
    print("=" * 50)


# ----------------------------
# Main
# ----------------------------
if __name__ == "__main__":

    if len(sys.argv) > 1:
        json_path = sys.argv[1]
    else:
        json_path = os.path.join(
            os.path.dirname(__file__),
            "..", "data", "chunks", "all_chunks.json"
        )

    ingest_chunks(json_path)