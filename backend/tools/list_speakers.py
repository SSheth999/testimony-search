from backend.db.connection import SessionLocal
from backend.db.models import Chunks
from sqlalchemy import distinct

def list_speakers(hearing_id: int = None) -> list[str]:
    try:
        db = SessionLocal()
        
        query = db.query(distinct(Chunks.speaker_name))
        
        if hearing_id:
            query = query.filter(Chunks.hearing_id == hearing_id)
        
        speakers = [row[0] for row in query.all() if row[0]]
        db.close()
        
        return speakers
    except Exception as e:
        print(f"Error listing speakers: {e}")
        return None