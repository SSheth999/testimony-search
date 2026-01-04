from .semantic_search import semantic_search

def compare_speakers(speaker_name_1: str, speaker_name_2: str, topic: str):
    if not speaker_name_1 or not speaker_name_2:
        return None
    try:
        result_1 = semantic_search(topic, filters={"speaker_name": speaker_name_1}, top_k=10)
        result_2 = semantic_search(topic, filters={"speaker_name": speaker_name_2}, top_k=10)
        return ({
            "speaker_name_1": speaker_name_1,
            "speaker_name_2": speaker_name_2,
            "topic": topic,
            "result_1": (result_1),
            "result_2": (result_2)
        })
    except Exception as e:
        print(f"Error comparing speakers: {e}")
        return None
