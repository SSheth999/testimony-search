import re
from .get_chunks_by_hearing import get_chunks_by_hearing

def get_legislation_mentioned(hearing_id: int) -> list[dict]:
    if not hearing_id:
        return None
    
    try:
        chunks = get_chunks_by_hearing(hearing_id)
        if not chunks:
            return []
        
        patterns = [
            r'H\.R\.\s*\d+',
            r'S\.\s*\d+',
            r'H\.Res\.\s*\d+',
            r'S\.Res\.\s*\d+',
            r'H\.J\.Res\.\s*\d+',
            r'S\.J\.Res\.\s*\d+',
            r'H\.Con\.Res\.\s*\d+',
            r'S\.Con\.Res\.\s*\d+',
            r'P\.L\.\s*\d+-\d+',
            r'Public Law\s*\d+-\d+',
        ]
        
        combined = '|'.join(patterns)
        
        legislation = {}
        for chunk in chunks:
            matches = re.findall(combined, chunk["text"], re.IGNORECASE)
            for match in matches:
                normalized = re.sub(r'\s+', ' ', match.strip())
                if normalized not in legislation:
                    legislation[normalized] = {
                        "bill": normalized,
                        "mentions": 0,
                        "context": chunk["text"][:200]
                    }
                legislation[normalized]["mentions"] += 1
        
        return sorted(legislation.values(), key=lambda x: x["mentions"], reverse=True)
    
    except Exception as e:
        print(f"Error extracting legislation: {e}")
        return None