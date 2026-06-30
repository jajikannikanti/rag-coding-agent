from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

docs = DirectoryLoader("./docs", glob="**/*.md", loader_cls=TextLoader).load()
# loads and stores all .md files into docs
splitter = RecursiveCharacterTextSplitter(chunk_size=512,chunk_overlap=50)
# uses a textsplitter to split texts into chunks
chunks = splitter.split_documents(docs) # splits 'docs' into chunks

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
# uses the famous light-weight model from hugging face to generate embeddings(vectors)
Chroma.from_documents(chunks, embeddings, persist_directory='./chroma_db')
# takes chunks and convert into embeddings, and store in folder './chroma_db'
print(f"indexed {len(chunks)} chunks")