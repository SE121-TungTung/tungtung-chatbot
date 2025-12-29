import numpy as np
from app.rag.store import load_vector_store, get_embedding

def retrieve_documents(query: str, top_k: int = 3) -> list[str]:
    """
    Tìm kiếm các đoạn văn bản liên quan nhất tới câu hỏi (query).
    """
    # 1. Load dữ liệu
    index, chunks = load_vector_store()
    
    # Nếu chưa có dữ liệu (chưa upload file nào)
    if index is None or not chunks:
        return []

    # 2. Chuyển câu hỏi thành vector
    query_vector = get_embedding(query)
    query_vector = np.array([query_vector]).astype('float32')

    # 3. Tìm kiếm trong FAISS
    # D: Khoảng cách (độ sai biệt), I: Index của các chunk tìm thấy
    D, I = index.search(query_vector, top_k)

    # 4. Lấy nội dung text tương ứng
    results = []
    for idx in I[0]:
        if idx != -1 and idx < len(chunks):
            results.append(chunks[idx])
            
    return results