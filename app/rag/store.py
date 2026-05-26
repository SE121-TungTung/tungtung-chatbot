import faiss
import pickle
import os
import json
import numpy as np
from datetime import datetime
from uuid import uuid4
from sentence_transformers import SentenceTransformer

# Cấu hình đường dẫn lưu dữ liệu
VECTOR_DIR = "data/vectors"
INDEX_FILE = os.path.join(VECTOR_DIR, "index.faiss")
METADATA_FILE = os.path.join(VECTOR_DIR, "metadata.pkl")
REGISTRY_FILE = os.path.join(VECTOR_DIR, "registry.json")

# Load model embedding (nhỏ gọn, chạy CPU tốt)
embed_model = SentenceTransformer('all-MiniLM-L6-v2')


def get_embedding(text: str):
    """Chuyển văn bản thành vector"""
    return embed_model.encode([text])[0]


def _ensure_dir():
    """Đảm bảo thư mục vectors tồn tại"""
    if not os.path.exists(VECTOR_DIR):
        os.makedirs(VECTOR_DIR)


def load_vector_store():
    """Load index, chunks, và metadata từ ổ cứng lên RAM"""
    if not os.path.exists(INDEX_FILE) or not os.path.exists(METADATA_FILE):
        return None, [], []
    
    index = faiss.read_index(INDEX_FILE)
    with open(METADATA_FILE, "rb") as f:
        data = pickle.load(f)
    
    # Backward compatible: old format was just list[str], new format is dict
    if isinstance(data, list):
        # Old format: plain list of chunks, no metadata
        return index, data, [{}] * len(data)
    elif isinstance(data, dict):
        return index, data.get("chunks", []), data.get("metadata", [])
    
    return None, [], []


def add_to_vector_store(chunks: list[str], doc_metadata: dict):
    """
    APPEND chunks vào vector store (không ghi đè).
    Mỗi chunk được gắn kèm document metadata.
    
    Args:
        chunks: Danh sách text chunks từ document
        doc_metadata: Metadata của document {filename, uploaded_by, uploaded_at, doc_id}
    """
    _ensure_dir()
    
    index, existing_chunks, existing_meta = load_vector_store()
    
    # Tạo embeddings cho chunks mới
    new_embeddings = embed_model.encode(chunks)
    
    if index is None:
        # First time: create new index
        dimension = new_embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(np.array(new_embeddings).astype('float32'))
        all_chunks = chunks
        all_meta = [doc_metadata] * len(chunks)
    else:
        # Append to existing index
        index.add(np.array(new_embeddings).astype('float32'))
        all_chunks = existing_chunks + chunks
        all_meta = existing_meta + [doc_metadata] * len(chunks)
    
    # Save index
    faiss.write_index(index, INDEX_FILE)
    
    # Save chunks + metadata
    with open(METADATA_FILE, "wb") as f:
        pickle.dump({"chunks": all_chunks, "metadata": all_meta}, f)
    
    print(f"Đã thêm {len(chunks)} chunks (tổng: {len(all_chunks)}) vào Vector Store.")


def remove_document_chunks(doc_id: str):
    """
    Xóa tất cả chunks thuộc 1 document cụ thể.
    Rebuild lại FAISS index sau khi xóa.
    """
    index, existing_chunks, existing_meta = load_vector_store()
    
    if index is None or not existing_chunks:
        return 0
    
    # Filter: giữ lại chunks KHÔNG thuộc doc_id
    keep_indices = []
    for i, meta in enumerate(existing_meta):
        if meta.get("doc_id") != doc_id:
            keep_indices.append(i)
    
    removed_count = len(existing_chunks) - len(keep_indices)
    
    if removed_count == 0:
        return 0
    
    if not keep_indices:
        # Xóa hết -> xóa files
        if os.path.exists(INDEX_FILE):
            os.remove(INDEX_FILE)
        if os.path.exists(METADATA_FILE):
            os.remove(METADATA_FILE)
        return removed_count
    
    # Rebuild index with remaining chunks
    remaining_chunks = [existing_chunks[i] for i in keep_indices]
    remaining_meta = [existing_meta[i] for i in keep_indices]
    
    embeddings = embed_model.encode(remaining_chunks)
    dimension = embeddings.shape[1]
    new_index = faiss.IndexFlatL2(dimension)
    new_index.add(np.array(embeddings).astype('float32'))
    
    _ensure_dir()
    faiss.write_index(new_index, INDEX_FILE)
    with open(METADATA_FILE, "wb") as f:
        pickle.dump({"chunks": remaining_chunks, "metadata": remaining_meta}, f)
    
    print(f"Đã xóa {removed_count} chunks, còn lại {len(remaining_chunks)}.")
    return removed_count


# ─── Document Registry ────────────────────────────────────────────

def load_registry() -> list:
    """Load danh sách documents đã upload"""
    if not os.path.exists(REGISTRY_FILE):
        return []
    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_registry(registry: list):
    """Lưu registry xuống file"""
    _ensure_dir()
    with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)


def register_document(filename: str, chunk_count: int, uploaded_by: str = "system") -> str:
    """
    Đăng ký document mới vào registry.
    Returns: doc_id (UUID string)
    """
    registry = load_registry()
    doc_id = str(uuid4())
    
    registry.append({
        "id": doc_id,
        "filename": filename,
        "chunk_count": chunk_count,
        "uploaded_by": uploaded_by,
        "uploaded_at": datetime.now().isoformat(),
        "status": "active"
    })
    
    save_registry(registry)
    return doc_id


def unregister_document(doc_id: str) -> bool:
    """Đánh dấu document là archived (không xóa khỏi registry để audit)"""
    registry = load_registry()
    found = False
    
    for doc in registry:
        if doc["id"] == doc_id:
            doc["status"] = "archived"
            doc["archived_at"] = datetime.now().isoformat()
            found = True
            break
    
    if found:
        save_registry(registry)
    return found


def get_active_documents() -> list:
    """Lấy danh sách documents đang active"""
    registry = load_registry()
    return [d for d in registry if d.get("status") == "active"]


def get_total_chunk_count() -> int:
    """Đếm tổng số chunks hiện tại"""
    _, chunks, _ = load_vector_store()
    return len(chunks)


# ─── Legacy compatibility ─────────────────────────────────────────

def save_vector_store(chunks: list[str]):
    """
    [DEPRECATED] Giữ lại cho backward compatibility.
    Nên dùng add_to_vector_store() thay thế.
    Hàm này giờ APPEND thay vì OVERWRITE.
    """
    doc_metadata = {
        "doc_id": str(uuid4()),
        "filename": "legacy_upload",
        "uploaded_by": "system",
        "uploaded_at": datetime.now().isoformat()
    }
    add_to_vector_store(chunks, doc_metadata)