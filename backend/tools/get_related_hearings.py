from .semantic_search import semantic_search
from .get_hearing import get_hearing

def get_related_hearings(hearing_id: int):
    if not hearing_id:
        return None
    try:
        text = get_hearing(hearing_id)["text"]
        results = semantic_search(text, top_k=100)
        return [r for r in results if r["hearing_id"] != float(hearing_id) and r["score"] > 0.60]
    except Exception as e:
        print(f"Error getting related hearings: {e}")
        return None