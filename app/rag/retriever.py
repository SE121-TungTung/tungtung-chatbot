import logging
from qdrant_client.models import Filter, FieldCondition, MatchValue
from app.rag.store import client as qdrant_client, get_embedding
from app.core.config import QDRANT_COLLECTION, RERANKER_MODEL

# Suppress Hugging Face transformers tokenization warnings
logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)

_reranker = None
_reranker_loaded = False

def get_reranker():
    global _reranker, _reranker_loaded
    if not _reranker_loaded:
        try:
            from sentence_transformers import CrossEncoder
            print(f"Loading Reranker Model: {RERANKER_MODEL}...")
            _reranker = CrossEncoder(RERANKER_MODEL, max_length=256)
        except Exception as e:
            print(f"Warning: Could not load Reranker model ({e}). Falling back to pure Vector Search.")
            _reranker = None
        _reranker_loaded = True
    return _reranker


def _qdrant_search(client, collection_name, query_vector, limit, query_filter=None):
    """
    Wrapper for Qdrant client search compatibility across different client versions and backends.
    """
    if hasattr(client, "query_points"):
        response = client.query_points(
            collection_name=collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=limit
        )
        return response.points
    elif hasattr(client, "query"):
        response = client.query(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=limit
        )
        if hasattr(response, "points"):
            return response.points
        return response
    else:
        return client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=limit
        )


def retrieve_documents(query: str, top_k: int = 3, filter_doc_id: str = None, filter_category: str = None) -> list[str]:
    """
    Tìm kiếm tài liệu bằng Vector Search và Xếp hạng lại bằng Cross-Encoder (Reranking).
    """
    must_conditions = []
    if filter_doc_id:
        must_conditions.append(FieldCondition(key="doc_id", match=MatchValue(value=filter_doc_id)))
    if filter_category:
        must_conditions.append(FieldCondition(key="doc_category", match=MatchValue(value=filter_category)))
        
    qdrant_filter = Filter(must=must_conditions) if must_conditions else None
    query_vector = get_embedding(query).tolist()

    try:
        if not qdrant_client.collection_exists(collection_name=QDRANT_COLLECTION):
            return []
            
        # Nếu có reranker, lấy số lượng nhiều hơn từ VectorDB (vd: gấp 5 lần)
        initial_k = top_k * 5 if get_reranker() else top_k
            
        results = _qdrant_search(
            client=qdrant_client,
            collection_name=QDRANT_COLLECTION,
            query_vector=query_vector,
            query_filter=qdrant_filter,
            limit=initial_k
        )
        
        chunks = [hit.payload.get("chunk", "") for hit in results if hit.payload]
        
        # Bước Reranking: Chấm điểm lại mức độ phù hợp giữa query và từng chunk
        active_reranker = get_reranker()
        if active_reranker and chunks:
            pairs = [[query, chunk] for chunk in chunks]
            scores = active_reranker.predict(pairs)
            scored_chunks = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
            # Lấy top_k thực sự sau khi rerank và áp dụng threshold (vd: score > -2.0)
            chunks = [chunk for chunk, score in scored_chunks[:top_k] if score > -2.0]
            
        return chunks
    except Exception as e:
        print(f"Error retrieving from Qdrant: {e}")
        return []


def retrieve_with_sources(query: str, top_k: int = 3, filter_category: str = None) -> list[dict]:
    """
    Tìm kiếm kèm metadata, hỗ trợ Reranking.
    """
    must_conditions = []
    if filter_category:
        must_conditions.append(FieldCondition(key="doc_category", match=MatchValue(value=filter_category)))
        
    qdrant_filter = Filter(must=must_conditions) if must_conditions else None
    query_vector = get_embedding(query).tolist()

    try:
        if not qdrant_client.collection_exists(collection_name=QDRANT_COLLECTION):
            return []
            
        initial_k = top_k * 5 if get_reranker() else top_k
            
        results = _qdrant_search(
            client=qdrant_client,
            collection_name=QDRANT_COLLECTION,
            query_vector=query_vector,
            query_filter=qdrant_filter,
            limit=initial_k
        )
        
        formatted_results = []
        for hit in results:
            if not hit.payload:
                continue
            payload = hit.payload
            formatted_results.append({
                "content": payload.get("chunk", ""),
                "filename": payload.get("filename", "unknown"),
                "doc_id": payload.get("doc_id", "unknown"),
                "score": hit.score # Initial Vector Score
            })
            
        # Reranking
        active_reranker = get_reranker()
        if active_reranker and formatted_results:
            pairs = [[query, item["content"]] for item in formatted_results]
            scores = active_reranker.predict(pairs)
            for i, score in enumerate(scores):
                formatted_results[i]["score"] = float(score) # Update to Reranker Score
                
            formatted_results = sorted(formatted_results, key=lambda x: x["score"], reverse=True)
            formatted_results = [res for res in formatted_results[:top_k] if res["score"] > -2.0]
            
        return formatted_results
    except Exception as e:
        print(f"Error retrieving with sources from Qdrant: {e}")
        return []