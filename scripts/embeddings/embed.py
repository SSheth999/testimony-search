import sys
sys.path.insert(0, ".")

import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from tqdm import tqdm
from datetime import datetime

from backend.db.connection import SessionLocal
from backend.db.models import Chunks, Hearings

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX = os.getenv("PINECONE_INDEX_NAME")

pc = Pinecone(api_key=PINECONE_API_KEY)
if not pc.has_index(PINECONE_INDEX):
    pc.create_index(
        name=PINECONE_INDEX,
        dimension=384,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"
        ),
    )
    print("Index created successfully")

print("Loading embeddings model...")
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
print("Model loaded")

vectorstore = PineconeVectorStore(
    index_name=PINECONE_INDEX,
    embedding=embeddings
)


def safe_str(value) -> str:
    """Convert value to string, defaulting to empty string for None."""
    return str(value) if value is not None else ""


def embed_chunks():
    BATCH_SIZE = 100
    
    while True:
        db = SessionLocal()
        chunks = db.query(Chunks).filter(Chunks.pinecone_id == None).limit(BATCH_SIZE).all()
        
        if not chunks:
            db.close()
            print("All chunks embedded!")
            break
        
        remaining = db.query(Chunks).filter(Chunks.pinecone_id == None).count()
        print(f"Remaining: {remaining} chunks")
        
        try:
            texts = [chunk.text for chunk in chunks]
            metadatas = []
            ids = []
            
            for chunk in chunks:
                hearing = db.query(Hearings).filter(Hearings.id == chunk.hearing_id).first()
                pinecone_id = f"{chunk.hearing_id}-{chunk.chunk_index}"
                
                metadatas.append({
                    "chunk_id": chunk.id,
                    "hearing_id": chunk.hearing_id,
                    "speaker_name": safe_str(chunk.speaker_name),
                    "speaker_role": safe_str(chunk.speaker_role),
                    "hearing_title": safe_str(hearing.title) if hearing else "",
                    "hearing_date": safe_str(hearing.date) if hearing else "",
                    "chamber": safe_str(hearing.chamber) if hearing else ""
                })
                ids.append(pinecone_id)
                
                chunk.pinecone_id = pinecone_id
                chunk.embedded_at = datetime.utcnow()
            
            vectorstore.add_texts(texts=texts, metadatas=metadatas, ids=ids)
            db.commit()
            
        except Exception as e:
            print(f"Error: {e}")
            db.rollback()
        
        finally:
            db.close()


if __name__ == "__main__":
    embed_chunks()