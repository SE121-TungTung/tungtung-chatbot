import numpy as np
from app.rag.store import load_vector_store, get_embedding


def retrieve_documents(query: str, top_k: int = 3, filter_doc_id: str = None) -> list[str]:
    """
    Tìm kiếm các đoạn văn bản liên quan nhất tới câu hỏi (query).
    
    Args:
        query: Câu hỏi cần tìm context
        top_k: Số kết quả tối đa
        filter_doc_id: (Optional) Chỉ tìm trong 1 document cụ thể
    """
    # 1. Load dữ liệu
    index, chunks, metadata = load_vector_store()
    
    # Nếu chưa có dữ liệu (chưa upload file nào)
    if index is None or not chunks:
        return []

    # 2. Chuyển câu hỏi thành vector
    query_vector = get_embedding(query)
    query_vector = np.array([query_vector]).astype('float32')

    # 3. Tìm kiếm trong FAISS (lấy nhiều hơn nếu cần filter)
    search_k = top_k * 3 if filter_doc_id else top_k
    D, I = index.search(query_vector, min(search_k, len(chunks)))

    # 4. Lấy nội dung text tương ứng (có filter nếu cần)
    results = []
    for idx in I[0]:
        if idx == -1 or idx >= len(chunks):
            continue
        
        # Filter by doc_id if specified
        if filter_doc_id and metadata and idx < len(metadata):
            if metadata[idx].get("doc_id") != filter_doc_id:
                continue
        
        results.append(chunks[idx])
        
        if len(results) >= top_k:
            break
            
    return results


def retrieve_with_sources(query: str, top_k: int = 3) -> list[dict]:
    """
    Tìm kiếm kèm metadata (filename, source doc).
    Trả về list[{content, filename, doc_id, distance}]
    """
    index, chunks, metadata = load_vector_store()
    
    if index is None or not chunks:
        return []

    query_vector = get_embedding(query)
    query_vector = np.array([query_vector]).astype('float32')

    D, I = index.search(query_vector, min(top_k, len(chunks)))

    results = []
    for i, idx in enumerate(I[0]):
        if idx == -1 or idx >= len(chunks):
            continue
        
        meta = metadata[idx] if metadata and idx < len(metadata) else {}
        results.append({
            "content": chunks[idx],
            "filename": meta.get("filename", "unknown"),
            "doc_id": meta.get("doc_id", "unknown"),
            "distance": float(D[0][i])
        })
            
    return results