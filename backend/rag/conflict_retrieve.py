import os

import chromadb
from dotenv import load_dotenv
from google import genai

from rag.retrieve import get_gemini_embedding, _merge_consecutive_chunks, _chunk_number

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

def retrieve_conflict_candidates(query: str, top_k: int = 15):
    """
    Dedicated retrieval module for Conflict Detection.
    Searches only ACTIVE Government Resolutions.
    Retrieves the most relevant candidate documents, merges consecutive chunks,
    and provides structured metadata for downstream conflict analysis.
    """
    print("\n========== CONFLICT RETRIEVAL ==========")
    print(f"Query: {query[:100]}...")

    try:
        query_embedding = get_gemini_embedding(query)

        total_docs = collection.count()
        if total_docs == 0:
            print("No documents in collection for conflict detection.")
            return []

        n_candidates = min(top_k, total_docs)

        # Ensure we only fetch ACTIVE GRs for conflict detection
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_candidates,
            where={"status": "ACTIVE"}
        )

        if (
            not results.get("documents")
            or not results["documents"][0]
        ):
            print("No relevant candidate chunks found for conflict detection.")
            return []

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]

        raw_chunks = []
        for document, metadata in zip(documents, metadatas):
            metadata = metadata or {}
            raw_chunks.append({"text": document, "metadata": metadata})

        # Group by Document
        grouped_chunks = {}
        for chunk in raw_chunks:
            document_name = chunk["metadata"].get("document", "Unknown")
            grouped_chunks.setdefault(document_name, []).append(chunk)

        # Sort and merge
        for document_name in grouped_chunks:
            grouped_chunks[document_name].sort(
                key=lambda chunk: _chunk_number(chunk["metadata"])
            )

        merged_by_document = {}
        for document_name, chunks in grouped_chunks.items():
            merged_by_document[document_name] = _merge_consecutive_chunks(chunks)

        # Flatten
        retrieved_chunks = []
        for document_name, merged_blocks in merged_by_document.items():
            for block in merged_blocks:
                retrieved_chunks.append(block)
                if len(retrieved_chunks) >= top_k:
                    break
            if len(retrieved_chunks) >= top_k:
                break

        print(f"Conflict Retrieval returned {len(retrieved_chunks)} candidate blocks.")
        return retrieved_chunks

    except Exception as e:
        print("\n========== CONFLICT RETRIEVAL ERROR ==========")
        print(str(e))
        return []
