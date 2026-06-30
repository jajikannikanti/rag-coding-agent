from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
vector_store = Chroma(persist_directory="./chroma_db", embedding_function=embeddings)

def retrieve_chunks(query: str, k : int = 5) -> list[str]:
    return [r.page_content for r in vector_store.similarity_search(query, k=k)]