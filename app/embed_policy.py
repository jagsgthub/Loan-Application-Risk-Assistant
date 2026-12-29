from langchain_ollama import OllamaEmbeddings

def get_embeddings():
    return OllamaEmbeddings(model="nomic-embed-text")

if __name__ == "__main__":
    embeddings = get_embeddings()
    vector = embeddings.embed_query("Minimum monthly income for a loan")
    print("Embedding dimensions:", len(vector))
