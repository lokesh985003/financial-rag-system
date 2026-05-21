from langchain_text_splitters import (RecursiveCharacterTextSplitter)
from langchain_community.document_loaders import (PyPDFLoader)
from sentence_transformers import (SentenceTransformer)
import chromadb
client = chromadb.Client()
collection = client.get_or_create_collection(name="financial_documents")
model = SentenceTransformer("all-MiniLM-L6-v2")
def index_document(document_id, file_path):
    loader = PyPDFLoader(file_path)
    pages = loader.load()
    full_text = ""
    for page in pages:
        full_text += page.page_content
    splitter = RecursiveCharacterTextSplitter(chunk_size=500,chunk_overlap=50)
    chunks = splitter.split_text(full_text)
    for i, chunk in enumerate(chunks):
        embedding = model.encode(chunk).tolist()
        collection.add(documents=[chunk],embeddings=[embedding],ids=[f"{document_id}_{i}"],metadatas=[{"document_id": document_id}])
    return len(chunks)
def search_documents(query):
    query_embedding = model.encode(query).tolist()
    results = collection.query(query_embeddings=[query_embedding],n_results=5)
    return results