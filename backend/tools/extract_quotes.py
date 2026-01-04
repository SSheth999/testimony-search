from .semantic_search import semantic_search

def extract_quotes(topic: str, speaker: str = None) -> list[dict]:
    if not topic:
        return None
    
    try:
        results = semantic_search(topic, filters={"speaker_name": speaker} if speaker else None, top_k=20, rerank_top_n=10)
        
        return [
            {
                "quote": r["text"],
                "speaker": r["speaker_name"],
                "hearing_title": r["hearing_title"],
                "hearing_date": r["hearing_date"]
            }
            for r in results
        ]
    
    except Exception as e:
        print(f"Error extracting quotes: {e}")
        return None