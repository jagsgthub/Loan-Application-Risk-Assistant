from pathlib import Path

from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate


# Project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ChromaDB location
chroma_directory = PROJECT_ROOT / "data" / "chroma_db"

# Initialize embeddings
embeddings = OllamaEmbeddings(
    model="nomic-embed-text"
)

# Connect to vector database
vector_store = Chroma(
    collection_name="loan_policy",
    embedding_function=embeddings,
    persist_directory=str(chroma_directory)
)

# Initialize Llama model
llm = ChatOllama(
    model="llama3.2",
    temperature=0
)

# User question
question = "What is the minimum monthly income required for a loan?"

# Retrieve relevant policy
documents = vector_store.similarity_search(
    question,
    k=3
)

context = "\n\n".join(
    document.page_content for document in documents
)

# Create prompt
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a bank loan policy assistant.

Answer using ONLY the provided policy context.

Rules:
- Do not invent policy information.
- If information is unavailable, say so.
- Explain answers in simple language.
- You must not approve or reject loans.
- Mention that the final lending decision belongs to a human officer.

Policy Context:
{context}"""
    ),
    ("human", "{question}")
])

# Generate answer
chain = prompt | llm

response = chain.invoke({
    "context": context,
    "question": question
})

print("\n===== AI GENERATED ANSWER =====")
print(response.content)