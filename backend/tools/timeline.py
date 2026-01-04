from .semantic_search import semantic_search

def timeline(topic: str, start_date: str, end_date: str):
    if not topic or not start_date or not end_date:
        return None
    try:
        results = semantic_search(topic, filters=None, top_k=100)
        filtered = (r for r in results if start_date <= r["hearing_date"] <= end_date)
        return sorted(filtered, key=lambda x: x["hearing_date"])
    except Exception as e:
        print(f"Error getting timeline: {e}")
        return None
