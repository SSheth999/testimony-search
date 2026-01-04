from .semantic_search import semantic_search

def fact_check(claim: str, context: str = None) -> dict:
    if not claim:
        return None
    
    try:
        query = f"{claim} {context}" if context else claim
        results = semantic_search(query, top_k=10, rerank_top_n=5)
        
        return {
            "claim": claim,
            "context": context,
            "evidence": results
        }
    
    except Exception as e:
        print(f"Error fact checking: {e}")
        return None