from .semantic_search import semantic_search


def get_speaker_testimony(speaker_name: str, topic: str = None):
    if not speaker_name:
        return None
    try:
        query = topic.strip() if topic else speaker_name.strip()
        results = semantic_search(query, filters={"speaker_name": speaker_name}, top_k=100)

        return results
    except Exception as e:
        print(f"Error getting speaker testimony: {e}")
        return None
        
