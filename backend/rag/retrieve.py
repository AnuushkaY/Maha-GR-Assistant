import os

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
        "GEMINI_API_KEY not found in .env file."
    )


# ----------------------------
# Gemini Client
# ----------------------------
client_genai = genai.Client(api_key=GEMINI_API_KEY)


# ----------------------------
# ChromaDB
# ----------------------------
DB_DIR = os.path.join(
    os.path.dirname(__file__),
    "chroma_db"
)

chroma_client = chromadb.PersistentClient(path=DB_DIR)

collection = chroma_client.get_collection(
    name="maharashtra_grs"
)


# ----------------------------
# Gemini Embedding
# ----------------------------
def get_gemini_embedding(text: str) -> list[float]:
    """
    Generate embedding for a search query.
    """

    response = client_genai.models.embed_content(
        model="gemini-embedding-001",
        contents=text
    )

    return response.embeddings[0].values


# ----------------------------
# Helper: Safe Chunk Number
# ----------------------------
def _chunk_number(metadata: dict) -> int:
    """
    Safely extract chunk_number as an int, defaulting to 0
    if missing or non-numeric.
    """

    value = metadata.get("chunk_number", 0)

    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


# ----------------------------
# Helper: Merge Consecutive Chunks
# ----------------------------
def _merge_consecutive_chunks(chunks: list[dict]) -> list[dict]:
    """
    Given chunks belonging to a SINGLE document, already sorted
    by chunk_number, merge runs of consecutive chunk numbers
    (e.g. 1, 2, 3) into a single combined chunk.

    Non-consecutive chunks (e.g. 1, then 5) stay as separate
    entries, since stitching them together would create a
    misleading "continuous" block that isn't actually continuous
    in the source document.
    """

    if not chunks:
        return []

    merged = []
    current_group = [chunks[0]]

    for chunk in chunks[1:]:

        prev_number = _chunk_number(current_group[-1]["metadata"])
        curr_number = _chunk_number(chunk["metadata"])

        if curr_number == prev_number + 1:
            # Consecutive -> extend the current group
            current_group.append(chunk)
        else:
            # Gap -> close out current group, start a new one
            merged.append(_combine_group(current_group))
            current_group = [chunk]

    merged.append(_combine_group(current_group))

    return merged


def _combine_group(group: list[dict]) -> dict:
    """
    Combine a list of consecutive chunks into a single chunk dict.
    Keeps the metadata of the first chunk in the group, but updates
    chunk_number to reflect the full range (e.g. "1-3") and adds
    chunk_count / chunk_numbers for downstream use (citations, etc).
    """

    if len(group) == 1:
        chunk = group[0]
        metadata = dict(chunk["metadata"])
        metadata["chunk_numbers"] = [_chunk_number(metadata)]
        return {"text": chunk["text"], "metadata": metadata}

    combined_text = "\n\n".join(chunk["text"] for chunk in group)

    numbers = [_chunk_number(chunk["metadata"]) for chunk in group]

    metadata = dict(group[0]["metadata"])
    metadata["chunk_number"] = f"{numbers[0]}-{numbers[-1]}"
    metadata["chunk_numbers"] = numbers

    return {"text": combined_text, "metadata": metadata}


# ----------------------------
# Retrieve Relevant Chunks
# ----------------------------
def retrieve(query: str, top_k: int = 18, search_policy: str = "ACTIVE_ONLY"):
    """
    Retrieve the most relevant GR chunks.

    Phase 1 improvements:
    1. Retrieves a wide candidate pool (default 18, min 20 from Chroma)
       instead of a narrow top-3/top-10 cut.
    2. Allows multiple chunks from the same document.
    3. Groups chunks by document (GR).
    4. Sorts chunks within each group by chunk number.
    5. Merges consecutive chunks within a group into continuous
       context blocks, so Gemini reads the document in order
       instead of in disjointed fragments.
    6. Returns a flat list of {"text", "metadata"} dicts (same shape
       generate.py already expects), but each entry may now represent
       a merged multi-chunk block rather than a single raw chunk.
    """

    print("\n========== RETRIEVAL ==========")
    print(f"Query: {query}")

    try:

        # ----------------------------
        # Generate Query Embedding
        # ----------------------------
        query_embedding = get_gemini_embedding(query)

        # ----------------------------
        # Search ChromaDB (wide candidate pool)
        # ----------------------------
        n_candidates = max(top_k, 20)
        
        query_args = {
            "query_embeddings": [query_embedding],
            "n_results": n_candidates
        }
        
        if search_policy == "ACTIVE_ONLY":
            query_args["where"] = {"status": "ACTIVE"}

        results = collection.query(**query_args)

        # ----------------------------
        # No Results
        # ----------------------------
        if (
            not results.get("documents")
            or not results["documents"][0]
        ):
            print("No relevant chunks found.")
            return []

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]

        raw_chunks = []

        for document, metadata in zip(documents, metadatas):
            metadata = metadata or {}
            raw_chunks.append({"text": document, "metadata": metadata})

        # ----------------------------
        # Group Chunks by Document
        # ----------------------------
        grouped_chunks: dict[str, list[dict]] = {}

        for chunk in raw_chunks:

            document_name = chunk["metadata"].get("document", "Unknown")

            grouped_chunks.setdefault(document_name, []).append(chunk)

        # ----------------------------
        # Sort Each Group by Chunk Number
        # ----------------------------
        for document_name in grouped_chunks:
            grouped_chunks[document_name].sort(
                key=lambda chunk: _chunk_number(chunk["metadata"])
            )

        # ----------------------------
        # Merge Consecutive Chunks per Group
        # ----------------------------
        merged_by_document: dict[str, list[dict]] = {}

        for document_name, chunks in grouped_chunks.items():
            merged_by_document[document_name] = _merge_consecutive_chunks(chunks)

        # ----------------------------
        # Flatten Back to a Single List
        # (grouped order preserved: all blocks of GR A, then GR B, ...)
        # Cap total returned blocks at top_k.
        # ----------------------------
        retrieved_chunks = []

        for document_name, merged_blocks in merged_by_document.items():
            for block in merged_blocks:
                retrieved_chunks.append(block)

                if len(retrieved_chunks) >= top_k:
                    break

            if len(retrieved_chunks) >= top_k:
                break

        # ----------------------------
        # Debug Output
        # ----------------------------
        print(f"\nRetrieved {len(raw_chunks)} raw chunk(s) "
              f"-> merged into {len(retrieved_chunks)} block(s).\n")

        print("========== GROUPED / MERGED RETRIEVED CHUNKS ==========\n")

        for document_name, merged_blocks in merged_by_document.items():

            print("=" * 70)
            print(f"Document : {document_name}")
            print("=" * 70)

            for block in merged_blocks:

                metadata = block["metadata"]

                print(f"Chunk Number(s) : {metadata.get('chunk_number', 'Unknown')}")
                print(f"Department      : {metadata.get('department', 'Unknown')}")
                print(f"Language        : {metadata.get('language', 'Unknown')}")
                print(f"Date            : {metadata.get('date', 'Unknown')}")
                print("-" * 40)

            print()

        return retrieved_chunks

    except Exception as e:

        print("\n========== RETRIEVAL ERROR ==========")
        print(str(e))

        return []


# ----------------------------
# Local Test
# ----------------------------
if __name__ == "__main__":

    query = "Funding for AI and Robotics laboratories"

    chunks = retrieve(query)

    print("\n========== RESULTS ==========\n")

    for i, chunk in enumerate(chunks, start=1):

        metadata = chunk.get("metadata", {})

        print(f"Chunk {i}")
        print("-" * 40)

        print("Document      :", metadata.get("document", "Unknown"))
        print("Department    :", metadata.get("department", "Unknown"))
        print("Language      :", metadata.get("language", "Unknown"))
        print("Chunk Number  :", metadata.get("chunk_number", "Unknown"))

        print("\nText:\n")
        print(chunk["text"])

        print()