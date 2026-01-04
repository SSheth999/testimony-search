from .get_hearing import get_hearing
from .semantic_search import semantic_search

def get_chunks_by_hearing(hearing_id: int) -> list[dict]:
    if not hearing_id:
        return None
    
    hearing = get_hearing(hearing_id)
    if not hearing:
        return None
    
    try:
        results = semantic_search(hearing["hearing_title"], top_k=1000, filters={"hearing_id": float(hearing_id)})
        return results
    
    except Exception as e:
        print(f"Error fetching chunks by hearing: {e}")
        return None