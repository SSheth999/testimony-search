from .get_chunks_by_hearing import get_chunks_by_hearing

def get_hearing_text(hearing_id: int) -> str:
    if not hearing_id:
        return None
    
    try:
        chunks = get_chunks_by_hearing(hearing_id)
        if not chunks:
            return None
        
        return "\n\n".join([c["text"] for c in chunks])
    
    except Exception as e:
        print(f"Error getting text: {e}")
        return None