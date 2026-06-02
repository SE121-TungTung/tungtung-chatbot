import os
import json
from datetime import datetime
from uuid import uuid4
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from app.core.config import QDRANT_URL, QDRANT_API_KEY, QDRANT_COLLECTION, EMBEDDING_MODEL

VECTOR_DIR = "data/vectors"
REGISTRY_FILE = os.path.join(VECTOR_DIR, "registry.json")

_embed_model = None

def get_embed_model():
    global _embed_model
    if _embed_model is None:
        from sentence_transformers import SentenceTransformer
        _embed_model = SentenceTransformer(EMBEDDING_MODEL)
    return _embed_model

# Khởi tạo Qdrant Client
# Nếu cấu hình QDRANT_URL thì kết nối qua Cloud/Docker, ngược lại lưu cục bộ xuống đĩa
if QDRANT_URL:
    client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
else:
    os.makedirs("data/qdrant", exist_ok=True)
    client = QdrantClient(path="data/qdrant")


def get_embedding(text: str):
    """Chuyển văn bản thành vector"""
    return get_embed_model().encode([text])[0]


def init_collection():
    """Khởi tạo collection trong Qdrant nếu chưa tồn tại"""
    if not client.collection_exists(collection_name=QDRANT_COLLECTION):
        client.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )


def _ensure_dir():
    """Đảm bảo thư mục registry tồn tại"""
    if not os.path.exists(VECTOR_DIR):
        os.makedirs(VECTOR_DIR)


def add_to_vector_store(chunks: list[str], doc_metadata: dict):
    """
    Thêm (Upsert) chunks và metadata vào Qdrant.
    
    Args:
        chunks: Danh sách text chunks từ document
        doc_metadata: Metadata bao gồm {doc_id, filename, uploaded_by, uploaded_at, doc_category}
    """
    init_collection()
    
    # Tạo embeddings
    embeddings = get_embed_model().encode(chunks)
    
    points = []
    for i, chunk in enumerate(chunks):
        point_id = str(uuid4())
        # Lưu text chunk trực tiếp vào payload
        payload = {
            "chunk": chunk,
            **doc_metadata
        }
        points.append(
            PointStruct(
                id=point_id,
                vector=embeddings[i].tolist(),
                payload=payload
            )
        )
    
    client.upsert(
        collection_name=QDRANT_COLLECTION,
        wait=True,
        points=points
    )
    print(f"Added {len(chunks)} chunks to Qdrant.")


def remove_document_chunks(doc_id: str):
    """
    Xóa tất cả chunks thuộc 1 document trong Qdrant.
    """
    init_collection()
    
    # Đếm số lượng chunks trước khi xoá để trả về
    res = client.scroll(
        collection_name=QDRANT_COLLECTION,
        scroll_filter=Filter(
            must=[
                FieldCondition(
                    key="doc_id",
                    match=MatchValue(value=doc_id)
                )
            ]
        ),
        limit=10000,
        with_payload=False,
        with_vectors=False
    )
    removed_count = len(res[0])
    
    if removed_count > 0:
        client.delete(
            collection_name=QDRANT_COLLECTION,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="doc_id",
                        match=MatchValue(value=doc_id)
                    )
                ]
            )
        )
    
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


def register_document(filename: str, chunk_count: int, doc_category: str = "business", uploaded_by: str = "system") -> str:
    """
    Đăng ký document mới vào registry.
    """
    registry = load_registry()
    doc_id = str(uuid4())
    
    registry.append({
        "id": doc_id,
        "filename": filename,
        "chunk_count": chunk_count,
        "doc_category": doc_category,
        "uploaded_by": uploaded_by,
        "uploaded_at": datetime.now().isoformat(),
        "status": "active"
    })
    
    save_registry(registry)
    return doc_id


def unregister_document(doc_id: str) -> bool:
    """Đánh dấu document là archived"""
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
    """Đếm tổng số chunks trong Qdrant"""
    try:
        init_collection()
        info = client.get_collection(collection_name=QDRANT_COLLECTION)
        return info.points_count
    except Exception:
        return 0


# ─── Legacy compatibility ─────────────────────────────────────────

def save_vector_store(chunks: list[str]):
    """
    [DEPRECATED] Tương thích ngược.
    """
    doc_metadata = {
        "doc_id": str(uuid4()),
        "filename": "legacy_upload",
        "doc_category": "business",
        "uploaded_by": "system",
        "uploaded_at": datetime.now().isoformat()
    }
    add_to_vector_store(chunks, doc_metadata)