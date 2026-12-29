from pathlib import Path
from langchain_chroma import Chroma
from app.embed_policy import get_embeddings

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIRECTORY = PROJECT_ROOT / "data" / "chroma_db"

def get_vector_store():
    if not DB_DIRECTORY.exists():
        raise FileNotFoundError("Policy vector database is missing. Run: python -m app.store_policy")
    return Chroma(
        collection_name="loan_policy",
        embedding_function=get_embeddings(),
        persist_directory=str(DB_DIRECTORY),
    )

def retrieve_policy(query: str, k: int = 4) -> list[str]:
    documents = get_vector_store().similarity_search(query, k=k)
    return [doc.page_content for doc in documents]
