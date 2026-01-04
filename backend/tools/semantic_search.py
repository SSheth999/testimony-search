from .pinecone_and_embed import *

def semantic_search(query: str, filters: dict = None, top_k: int = 10, rerank_top_n: int = None) -> list[dict]:
    # Stage 1: Retrieve more candidates if reranking
    retrieve_k = top_k * 3 if rerank_top_n else top_k
    
    results = index.query(
        namespace="__default__",
        vector=get_embeddings(query),
        top_k=retrieve_k,
        include_metadata=True,
        filter=filters
    )
    
    docs = [
        {
            "hearing_id": match["metadata"]["hearing_id"],
            "chamber": match["metadata"]["chamber"],
            "hearing_date": match["metadata"]["hearing_date"],
            "hearing_title": match["metadata"]["hearing_title"],
            "speaker_name": match["metadata"]["speaker_name"],
            "speaker_role": match["metadata"]["speaker_role"],
            "text": match["metadata"]["text"],
            "score": match["score"]
        }
        for match in results["matches"]
    ]
    
    # Stage 2: Rerank if requested
    if rerank_top_n:
        return rerank(query, docs, top_n=rerank_top_n)
    
    return docs