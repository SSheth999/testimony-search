import os
from pinecone import Pinecone
from langchain_huggingface import HuggingFaceEmbeddings
from sentence_transformers import CrossEncoder
from dotenv import load_dotenv

load_dotenv()

# pinecone client
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

# sentence transformer model
model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# index name
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
index = pc.Index(INDEX_NAME)

# cross-encoder for reranking (more accurate but slower)
reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')

# embedding used for queries 
def get_embeddings(text:str) -> list[float]:
    return model.embed_query(text)

def rerank(query: str, documents: list[dict], top_n: int = 5) -> list[dict]:
    """Rerank documents using cross-encoder"""
    if not documents:
        return []
    
    # Create query-document pairs
    pairs = [[query, doc["text"]] for doc in documents]
    
    # Score with cross-encoder
    scores = reranker.predict(pairs)
    
    # Add rerank scores and sort
    for doc, score in zip(documents, scores):
        doc["rerank_score"] = float(score)
    
    return sorted(documents, key=lambda x: x["rerank_score"], reverse=True)[:top_n]
