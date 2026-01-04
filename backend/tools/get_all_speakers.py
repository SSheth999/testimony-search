from backend.db.connection import SessionLocal
from backend.db.models import Chunks
from sqlalchemy import func, distinct


def get_all_speakers(limit: int = 100) -> list[dict]:
    """
    Get all unique speakers with their appearance counts and roles.
    
    Returns a list of speakers sorted by number of testimony chunks (most active first).
    """
    try:
        db = SessionLocal()
        
        # Query for unique speakers with counts
        results = db.query(
            Chunks.speaker_name,
            Chunks.speaker_role,
            func.count(Chunks.id).label("chunk_count"),
            func.count(distinct(Chunks.hearing_id)).label("hearing_count")
        ).filter(
            Chunks.speaker_name.isnot(None),
            Chunks.speaker_name != ""
        ).group_by(
            Chunks.speaker_name,
            Chunks.speaker_role
        ).order_by(
            func.count(Chunks.id).desc()
        ).limit(limit).all()
        
        speakers = [
            {
                "name": row.speaker_name,
                "role": row.speaker_role or "Unknown",
                "chunk_count": row.chunk_count,
                "hearing_count": row.hearing_count
            }
            for row in results
        ]
        
        db.close()
        
        if not speakers:
            return [{"name": "No data", "role": "N/A", "chunk_count": 0, "hearing_count": 0, "message": "No speakers found in the database. The database may not have been populated with hearing data yet."}]
        
        return speakers
        
    except Exception as e:
        print(f"Error getting all speakers: {e}")
        return [{"name": "Error", "role": "N/A", "chunk_count": 0, "hearing_count": 0, "error": str(e)}]

