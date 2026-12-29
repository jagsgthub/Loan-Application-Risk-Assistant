from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.read_policy import read_policy

def chunk_policy():
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    return splitter.split_text(read_policy())

if __name__ == "__main__":
    chunks = chunk_policy()
    print(f"Policy split into {len(chunks)} chunks.")
    for index, chunk in enumerate(chunks, start=1):
        print(f"\\n--- Chunk {index} ---\\n{chunk}")
