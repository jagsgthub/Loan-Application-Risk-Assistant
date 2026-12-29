from pathlib import Path
from langchain_chroma import Chroma
from app.chunk_policy import chunk_policy
from app.embed_policy import get_embeddings

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIRECTORY = PROJECT_ROOT / "data" / "chroma_db"

def build_vector_store():
    DB_DIRECTORY.mkdir(parents=True, exist_ok=True)
    chunks = chunk_policy()
    store = Chroma.from_texts(
        texts=chunks,
        embedding=get_embeddings(),
        collection_name="loan_policy",
        persist_directory=str(DB_DIRECTORY),
    )
    return store, len(chunks)

if __name__ == "__main__":
    store, count = build_vector_store()
    print(f"Stored {count} policy chunks in {DB_DIRECTORY}")
