from .pinecone_and_embed import *

def get_hearing(hearing_id: int) -> dict:
    """Get hearing metadata from Pinecone"""
    if not hearing_id:
        return None
    
    try:
        # Fetch first chunk of the hearing
        chunk_id = f"{hearing_id}-0"
        result = index.fetch(ids=[chunk_id], namespace="__default__")
        
        if result.vectors:
            return result.vectors[chunk_id].metadata
        return {"error": f"Hearing {hearing_id} not found"}
    
    except Exception as e:
        print(f"Error fetching hearing: {e}")
        return None