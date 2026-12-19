import os
import re
import json
from datetime import datetime
from uuid import NAMESPACE_DNS, uuid4, uuid5
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    MatchAny,
    PayloadSchemaType,
)
from app.core.config import (
    QDRANT_URL,
    QDRANT_API_KEY,
    QDRANT_COLLECTION,
    QDRANT_TIMEOUT,
    CHUNKER_VERSION,
    EMBEDDING_MODEL,
    SUPPORTED_EMBEDDING_MODELS,
)

# Ngăn transformers tự sinh background thread gọi HuggingFace API khi chạy local
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("OMP_NUM_THREADS", "6")
os.environ.setdefault("MKL_NUM_THREADS", "6")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VECTOR_DIR = os.path.join(BASE_DIR, "data", "vectors")
REGISTRY_FILE = os.path.join(VECTOR_DIR, "registry.json")
KB_DIR = os.path.join(BASE_DIR, "knowledge_base")

VALID_AUDIENCES: tuple[str, ...] = ("public", "student", "teacher", "staff", "admin")
DEFAULT_LEGACY_AUDIENCE: list[str] = ["student", "teacher", "staff", "admin"]

ROLE_TO_AUDIENCES: dict[str, list[str]] = {
    "guest": ["public"],
    "guest_student": ["public"],
    "public": ["public"],
    "anonymous": ["public"],
    "general": ["public"],
    "student": ["public", "student"],
    "teacher": ["public", "teacher"],
    "ta": ["public", "teacher"],
    "office_admin": ["public", "staff"],
    "staff": ["public", "staff"],
    "center_admin": ["public", "student", "teacher", "staff", "admin"],
    "system_admin": ["public", "student", "teacher", "staff", "admin"],
    "admin": ["public", "student", "teacher", "staff", "admin"],
}

# Phân quyền chuẩn cho 22 tài liệu thuộc kho tri thức chuẩn (system_corpus_v1)
CORPUS_AUDIENCE_MAP: dict[str, list[str]] = {
    "01_quy_che_dao_tao_va_kiem_tra_dinh_ky.md": ["student", "teacher", "staff", "admin"],
    "02_chinh_sach_cam_ket_dau_ra_assured_band.md": ["public", "student", "teacher", "staff", "admin"],
    "03_quy_che_nhan_su_kpi_va_luong_thuong.md": ["teacher", "staff", "admin"],
    "04_quy_dinh_xep_lich_hoc_va_day_thay.md": ["teacher", "staff", "admin"],
    "05_bieu_phi_khoa_hoc_va_phuong_thuc_thanh_toan.md": ["public", "student", "teacher", "staff", "admin"],
    "06_chinh_sach_bao_luu_chuyen_lop_hoan_phi.md": ["student", "teacher", "staff", "admin"],
    "07_chinh_sach_hoc_bong_uu_dai_va_vi_noi_bo.md": ["public", "student", "teacher", "staff", "admin"],
    "08_chinh_sach_tai_khoan_guest_va_freemium.md": ["public", "student", "teacher", "staff", "admin"],
    "09_lo_trinh_khoa_ielts_foundation_0_35.md": ["public", "student", "teacher", "staff", "admin"],
    "10_lo_trinh_khoa_pre_ielts_35_45.md": ["public", "student", "teacher", "staff", "admin"],
    "11_lo_trinh_khoa_ielts_intensive_45_65.md": ["public", "student", "teacher", "staff", "admin"],
    "12_lo_trinh_khoa_ielts_master_65_75_plus.md": ["public", "student", "teacher", "staff", "admin"],
    "13_noi_quy_tac_phong_va_ung_xu_hoc_vien.md": ["student", "teacher", "staff", "admin"],
    "14_quy_dinh_diem_danh_qr_chuyen_can_va_di_muon.md": ["student", "teacher", "staff", "admin"],
    "15_quy_dinh_bai_tap_lms_va_ky_luat_nop_muon.md": ["student", "teacher", "staff", "admin"],
    "16_huong_dan_su_dung_he_thong_lms_flashcard_fsrs.md": ["student", "teacher", "staff", "admin"],
    "17_chien_thuat_ielts_reading_skimming_scanning.md": ["student", "teacher", "staff", "admin"],
    "18_chien_thuat_ielts_listening_common_traps.md": ["student", "teacher", "staff", "admin"],
    "19_chien_thuat_ielts_speaking_part2_ppf_part3_areal.md": ["student", "teacher", "staff", "admin"],
    "20_chien_thuat_ielts_writing_task1_task2_rubric.md": ["student", "teacher", "staff", "admin"],
    "21_cam_nang_collocations_academic_vocabulary_ielts.md": ["student", "teacher", "staff", "admin"],
    "22_cam_nang_ngu_phap_dao_ngu_va_cau_truc_nang_cao.md": ["student", "teacher", "staff", "admin"],
}

_embed_models: dict = {}
_bm25_cache_version: int = 0
_indexed_model_collections: set[str] = set()
_audience_migrated: bool = False


def normalize_audience(raw_audience: list[str] | str | None, fallback: list[str] | None = None) -> list[str]:
    """
    Chuẩn hóa danh sách audience hợp lệ theo thứ tự: public, student, teacher, staff, admin.
    """
    default_list = list(fallback) if fallback is not None else list(DEFAULT_LEGACY_AUDIENCE)
    if raw_audience is None:
        return default_list

    items: list[str] = []
    if isinstance(raw_audience, str):
        s = raw_audience.strip()
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    items = [str(x).strip().lower() for x in parsed]
            except Exception:
                items = [x.strip().lower() for x in s.strip("[]").split(",") if x.strip()]
        else:
            items = [x.strip().lower() for x in s.split(",") if x.strip()]
    elif isinstance(raw_audience, (list, tuple, set)):
        items = [str(x).strip().lower() for x in raw_audience if str(x).strip()]

    valid_set = {x for x in items if x in VALID_AUDIENCES}
    ordered = [aud for aud in VALID_AUDIENCES if aud in valid_set]
    return ordered if ordered else default_list


def resolve_allowed_audiences(
    user_role: str | None = None,
    explicit_audiences: list[str] | str | None = None,
) -> list[str]:
    """
    Ánh xạ vai trò người dùng (hoặc danh sách audience truyền từ Gateway) sang tập audience được phép truy xuất.
    Mặc định fail-closed về ['public'] nếu vai trò không xác định.
    """
    if explicit_audiences:
        normalized = normalize_audience(explicit_audiences, fallback=[])
        if normalized:
            return normalized
    role_key = (user_role or "guest").strip().lower()
    return list(ROLE_TO_AUDIENCES.get(role_key, ["public"]))


def get_bm25_cache_version() -> int:
    return _bm25_cache_version


def bump_bm25_cache_version():
    global _bm25_cache_version
    _bm25_cache_version += 1


def resolve_embedding_model_name(model_key: str | None = None) -> str:
    if not model_key:
        return EMBEDDING_MODEL
    return SUPPORTED_EMBEDDING_MODELS.get(model_key, model_key)


def get_collection_name_for_model(model_key: str | None = None) -> str:
    resolved = resolve_embedding_model_name(model_key)
    if resolved == EMBEDDING_MODEL:
        return QDRANT_COLLECTION
    safe_suffix = re.sub(r"[^a-zA-Z0-9_]+", "_", resolved.lower()).strip("_")
    return f"{QDRANT_COLLECTION}__{safe_suffix}"


class OfflineDenseEmbedder:
    """
    Bộ nhúng vector 384 chiều dựa trên character + word n-gram L2-normalized projection
    (dùng làm baseline đối sánh hoặc fallback khi mô hình neural không khả dụng).
    """
    def __init__(self, dim: int = 384):
        self.dim = dim

    def get_sentence_embedding_dimension(self) -> int:
        return self.dim

    def encode(self, texts: list[str], **kwargs):
        import hashlib
        import math
        import unicodedata

        vectors = []
        for text in texts:
            vec = [0.0] * self.dim
            norm_text = unicodedata.normalize("NFC", (text or "").lower())
            words = re.findall(r"[a-z0-9àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]+", norm_text)
            features = list(words)
            for i in range(len(words) - 1):
                features.append(f"{words[i]}_{words[i+1]}")
            for w in words:
                if len(w) >= 4:
                    for j in range(len(w) - 2):
                        features.append(w[j:j+3])

            for feat in features:
                h = int(hashlib.md5(feat.encode("utf-8")).hexdigest()[:8], 16)
                idx = h % self.dim
                sign = 1.0 if (h & 1) == 0 else -1.0
                vec[idx] += sign

            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vec = [v / norm for v in vec]
            vectors.append(_VectorWrapper(vec))
        return vectors


class _VectorWrapper(list):
    def tolist(self):
        return list(self)


def get_embed_model(model_key: str | None = None):
    resolved = resolve_embedding_model_name(model_key)
    if resolved not in _embed_models:
        if resolved == "offline-ngram-384" or os.getenv("USE_FAST_OFFLINE_EMBEDDER", "0") == "1":
            _embed_models[resolved] = OfflineDenseEmbedder(dim=384)
            return _embed_models[resolved]
        try:
            from sentence_transformers import SentenceTransformer
            m = SentenceTransformer(resolved, local_files_only=True)
            if "phobert" in resolved.lower() or getattr(m, "max_seq_length", 512) > 256:
                m.max_seq_length = min(getattr(m, "max_seq_length", 256), 256)
            _embed_models[resolved] = m
        except Exception as e:
            print(f"Info: Falling back to OfflineDenseEmbedder (384-d) for '{resolved}' ({type(e).__name__})")
            _embed_models[resolved] = OfflineDenseEmbedder(dim=384)
    return _embed_models[resolved]


def get_model_dimension(model_key: str | None = None) -> int:
    model = get_embed_model(model_key)
    if hasattr(model, "get_embedding_dimension"):
        dim = model.get_embedding_dimension()
        if dim:
            return int(dim)
    if hasattr(model, "get_sentence_embedding_dimension"):
        dim = model.get_sentence_embedding_dimension()
        if dim:
            return int(dim)
    sample = model.encode(["test"])[0]
    return len(sample)


# Khởi tạo Qdrant Client
if QDRANT_URL:
    VECTOR_BACKEND_MODE = "qdrant_cloud"
    client = QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY or None,
        timeout=QDRANT_TIMEOUT,
    )
else:
    VECTOR_BACKEND_MODE = "local_disk"
    qdrant_path = os.path.join(BASE_DIR, "data", "qdrant")
    os.makedirs(qdrant_path, exist_ok=True)
    client = QdrantClient(path=qdrant_path)


_query_embed_cache: dict[tuple[str, str], object] = {}
_indexed_payload_fields: set[tuple[str, str]] = set()


def _ensure_payload_indexes(collection_name: str = QDRANT_COLLECTION) -> None:
    """
    Tạo chỉ mục payload KEYWORD bắt buộc cho Qdrant Cloud strict filtering mode
    trên các trường doc_id, filename, doc_category, audience, uploaded_by, chunker_version.
    """
    if VECTOR_BACKEND_MODE != "qdrant_cloud":
        return
    for field_name in ("doc_id", "filename", "doc_category", "audience", "uploaded_by", "chunker_version"):
        cache_k = (collection_name, field_name)
        if cache_k in _indexed_payload_fields:
            continue
        try:
            client.create_payload_index(
                collection_name=collection_name,
                field_name=field_name,
                field_schema=PayloadSchemaType.KEYWORD,
            )
            _indexed_payload_fields.add(cache_k)
        except Exception:
            # Local Qdrant hoặc index đã tồn tại
            _indexed_payload_fields.add(cache_k)


def deterministic_corpus_doc_id(filename: str) -> str:
    """Sinh doc_id tất định cho mỗi tài liệu thuộc system_corpus_v1 để chống nhân đôi giữa các lần restart."""
    return str(uuid5(NAMESPACE_DNS, f"tungtung-system-corpus:{filename}"))


def init_collection(collection_name: str = QDRANT_COLLECTION, vector_size: int = 384):
    """Khởi tạo collection trong Qdrant và các payload index cần thiết nếu chưa tồn tại."""
    if not client.collection_exists(collection_name=collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
    _ensure_payload_indexes(collection_name)


def get_embedding(text: str, model_key: str | None = None):
    """Chuyển văn bản thành vector theo đúng số chiều gốc của mô hình (có cache trên RAM)"""
    resolved = resolve_embedding_model_name(model_key)
    cache_key = (resolved, text)
    if cache_key not in _query_embed_cache:
        model = get_embed_model(model_key)
        _query_embed_cache[cache_key] = model.encode([text])[0]
    return _query_embed_cache[cache_key]


def _ensure_dir():
    """Đảm bảo thư mục registry tồn tại"""
    if not os.path.exists(VECTOR_DIR):
        os.makedirs(VECTOR_DIR, exist_ok=True)


def add_to_vector_store(chunks: list[str], doc_metadata: dict):
    """
    Thêm (Upsert) chunks và metadata vào Qdrant (bao gồm danh sách audience).
    """
    if not chunks:
        return
    init_collection()

    normalized_aud = normalize_audience(doc_metadata.get("audience"))
    audience_reviewed = bool(doc_metadata.get("audience_reviewed", True))
    meta_copy = {
        **doc_metadata,
        "audience": normalized_aud,
        "audience_reviewed": audience_reviewed,
        "chunker_version": doc_metadata.get("chunker_version", CHUNKER_VERSION),
    }

    embeddings = get_embed_model().encode(chunks)

    points = []
    for i, chunk in enumerate(chunks):
        point_id = str(uuid4())
        vec = embeddings[i]
        if len(vec) > 384:
            vec = vec[:384]
        payload = {
            "chunk": chunk,
            "chunk_index": i,
            "embedding_model": EMBEDDING_MODEL,
            **meta_copy,
        }
        points.append(
            PointStruct(
                id=point_id,
                vector=vec.tolist(),
                payload=payload
            )
        )

    client.upsert(
        collection_name=QDRANT_COLLECTION,
        wait=True,
        points=points
    )
    bump_bm25_cache_version()
    _indexed_model_collections.clear()
    print(f"Added {len(chunks)} chunks to Qdrant ({meta_copy.get('filename', 'unknown')}, audience={normalized_aud}).")


def get_all_stored_chunks(
    filter_category: str | None = None,
    filter_doc_id: str | None = None,
    filter_audiences: list[str] | None = None,
) -> list[dict]:
    """
    Lấy toàn bộ chunks cùng metadata từ Qdrant (phục vụ BM25 Okapi Sparse Search),
    có áp dụng bộ lọc bắt buộc theo filter_audiences nếu được cung cấp.
    """
    try:
        init_collection()
        must_conditions = []
        if filter_doc_id:
            must_conditions.append(FieldCondition(key="doc_id", match=MatchValue(value=filter_doc_id)))
        if filter_category:
            must_conditions.append(FieldCondition(key="doc_category", match=MatchValue(value=filter_category)))
        if filter_audiences:
            must_conditions.append(FieldCondition(key="audience", match=MatchAny(any=list(filter_audiences))))

        scroll_filter = Filter(must=must_conditions) if must_conditions else None
        records, _ = client.scroll(
            collection_name=QDRANT_COLLECTION,
            scroll_filter=scroll_filter,
            limit=10000,
            with_payload=True,
            with_vectors=False,
        )
        allowed_set = set(filter_audiences) if filter_audiences else None
        items = []
        for pt in records:
            payload = pt.payload or {}
            chunk_text = payload.get("chunk", "")
            if not chunk_text:
                continue
            doc_audiences = normalize_audience(payload.get("audience"))
            if allowed_set is not None and not (allowed_set & set(doc_audiences)):
                continue
            items.append({
                "point_id": str(pt.id),
                "content": chunk_text,
                "filename": payload.get("filename", "unknown"),
                "doc_id": payload.get("doc_id", "unknown"),
                "doc_category": payload.get("doc_category", "business"),
                "chunk_index": payload.get("chunk_index", 0),
                "audience": doc_audiences,
                "audience_reviewed": bool(payload.get("audience_reviewed", True)),
            })
        return items
    except Exception as e:
        print(f"Error scrolling chunks from Qdrant: {e}")
        return []


def remove_document_chunks(doc_id: str):
    """
    Xóa tất cả chunks thuộc 1 document trong Qdrant.
    """
    init_collection()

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
        bump_bm25_cache_version()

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


def register_document(
    filename: str,
    chunk_count: int,
    doc_category: str = "business",
    uploaded_by: str = "system",
    audience: list[str] | str | None = None,
    audience_reviewed: bool = True,
    doc_id: str | None = None,
) -> str:
    """
    Đăng ký document mới vào registry kèm thông tin phân quyền audience.
    Nếu doc_id được truyền sẵn (tất định) và đã tồn tại trong registry, cập nhật bản ghi thay vì tạo trùng.
    """
    registry = load_registry()
    resolved_doc_id = doc_id or str(uuid4())
    normalized_aud = normalize_audience(audience)

    for existing in registry:
        if existing.get("id") == resolved_doc_id:
            existing["filename"] = filename
            existing["chunk_count"] = chunk_count
            existing["doc_category"] = doc_category
            existing["audience"] = normalized_aud
            existing["audience_reviewed"] = bool(audience_reviewed)
            existing["uploaded_by"] = uploaded_by
            existing["status"] = "active"
            existing["updated_at"] = datetime.now().isoformat()
            save_registry(registry)
            return resolved_doc_id

    registry.append({
        "id": resolved_doc_id,
        "filename": filename,
        "chunk_count": chunk_count,
        "doc_category": doc_category,
        "audience": normalized_aud,
        "audience_reviewed": bool(audience_reviewed),
        "uploaded_by": uploaded_by,
        "uploaded_at": datetime.now().isoformat(),
        "status": "active"
    })

    save_registry(registry)
    return resolved_doc_id


def update_document_audience(
    doc_id: str,
    audience: list[str] | str,
    audience_reviewed: bool = True,
) -> dict | None:
    """
    Cập nhật danh sách audience của tài liệu theo doc_id:
      1. Cập nhật trực tiếp payload trong Qdrant bằng set_payload (không cần embedding lại).
      2. Cập nhật file registry.json.
      3. Tăng version cache BM25 để làm mới chỉ mục từ khóa ngay lập tức.
    """
    init_collection()
    normalized_aud = normalize_audience(audience, fallback=[])
    if not normalized_aud:
        raise ValueError("Danh sách audience phải chứa ít nhất 1 giá trị hợp lệ (public, student, teacher, staff, admin).")

    registry = load_registry()
    updated_doc = None
    for doc in registry:
        if doc.get("id") == doc_id:
            doc["audience"] = normalized_aud
            doc["audience_reviewed"] = bool(audience_reviewed)
            doc["updated_at"] = datetime.now().isoformat()
            updated_doc = doc
            break

    if updated_doc is not None:
        save_registry(registry)

    doc_filter = Filter(
        must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
    )
    pts, _ = client.scroll(
        collection_name=QDRANT_COLLECTION,
        scroll_filter=doc_filter,
        limit=10000,
        with_payload=False,
        with_vectors=False,
    )
    point_ids = [p.id for p in pts]
    if point_ids:
        client.set_payload(
            collection_name=QDRANT_COLLECTION,
            payload={
                "audience": normalized_aud,
                "audience_reviewed": bool(audience_reviewed),
            },
            points=point_ids,
        )
        # Đồng bộ sang các collection mô hình phụ nếu đã được khởi tạo
        for model_key in SUPPORTED_EMBEDDING_MODELS.values():
            sec_col = get_collection_name_for_model(model_key)
            if sec_col != QDRANT_COLLECTION and client.collection_exists(collection_name=sec_col):
                try:
                    client.set_payload(
                        collection_name=sec_col,
                        payload={
                            "audience": normalized_aud,
                            "audience_reviewed": bool(audience_reviewed),
                        },
                        points=point_ids,
                    )
                except Exception:
                    pass

    bump_bm25_cache_version()
    if updated_doc is None and not point_ids:
        return None
    return updated_doc or {
        "id": doc_id,
        "audience": normalized_aud,
        "audience_reviewed": bool(audience_reviewed),
        "updated_chunks": len(point_ids),
    }


def unregister_document(doc_id: str, force_if_removed: bool = False) -> bool:
    """Đánh dấu document là archived (hỗ trợ cả trường hợp registry cục bộ mới được khôi phục sau restart)."""
    registry = load_registry()
    found = False

    for doc in registry:
        if doc["id"] == doc_id:
            doc["status"] = "archived"
            doc["archived_at"] = datetime.now().isoformat()
            found = True
            break

    if not found and force_if_removed:
        registry.append({
            "id": doc_id,
            "filename": "recovered_and_archived",
            "chunk_count": 0,
            "doc_category": "business",
            "audience": list(DEFAULT_LEGACY_AUDIENCE),
            "audience_reviewed": True,
            "uploaded_by": "system",
            "archived_at": datetime.now().isoformat(),
            "status": "archived",
        })
        found = True

    if found:
        save_registry(registry)
    return found


def reconcile_registry_from_qdrant() -> dict:
    """
    Khôi phục lại `registry.json` từ metadata payload đang lưu trên Qdrant (đặc biệt hữu ích
    khi Hugging Face Space container khởi động lại khiến ổ đĩa local bị reset nhưng Qdrant Cloud còn nguyên).
    Trả về thống kê số tài liệu đã khôi phục.
    """
    init_collection()
    registry = load_registry()
    by_id = {d.get("id"): d for d in registry if d.get("id")}
    by_filename = {d.get("filename"): d for d in registry if d.get("status") == "active" and d.get("filename")}

    grouped: dict[str, dict] = {}
    offset = None
    while True:
        records, next_offset = client.scroll(
            collection_name=QDRANT_COLLECTION,
            offset=offset,
            limit=1000,
            with_payload=True,
            with_vectors=False,
        )
        for pt in records:
            payload = pt.payload or {}
            doc_id = str(payload.get("doc_id") or "").strip()
            if not doc_id:
                continue
            entry = grouped.get(doc_id)
            if entry is None:
                fname = payload.get("filename", "unknown")
                default_aud = CORPUS_AUDIENCE_MAP.get(fname, list(DEFAULT_LEGACY_AUDIENCE))
                entry = {
                    "id": doc_id,
                    "filename": fname,
                    "chunk_count": 0,
                    "doc_category": payload.get("doc_category", "business"),
                    "audience": normalize_audience(payload.get("audience"), fallback=default_aud),
                    "audience_reviewed": bool(payload.get("audience_reviewed", True)),
                    "uploaded_by": payload.get("uploaded_by", "system"),
                    "uploaded_at": payload.get("uploaded_at") or datetime.now().isoformat(),
                    "status": "active",
                }
                grouped[doc_id] = entry
            entry["chunk_count"] += 1
        if next_offset is None or not records:
            break
        offset = next_offset

    restored_count = 0
    for doc_id, recovered in grouped.items():
        if doc_id not in by_id:
            # Nếu file system_corpus trùng tên đang giữ ID cũ khác thì cập nhật trỏ sang ID trong Qdrant
            existing_same_name = by_filename.get(recovered["filename"])
            if existing_same_name and recovered.get("uploaded_by") == "system_corpus_v1":
                existing_same_name["id"] = doc_id
                existing_same_name["chunk_count"] = recovered["chunk_count"]
                existing_same_name["audience"] = recovered["audience"]
                by_id[doc_id] = existing_same_name
            else:
                registry.append(recovered)
                by_id[doc_id] = recovered
                restored_count += 1
        else:
            existing = by_id[doc_id]
            existing["chunk_count"] = recovered["chunk_count"]
            if existing.get("status") != "archived":
                existing["status"] = "active"

    if restored_count > 0 or grouped:
        save_registry(registry)

    return {
        "qdrant_documents": len(grouped),
        "restored_documents": restored_count,
        "registry_total": len(registry),
    }


def get_vector_store_health() -> dict:
    """Trả về trạng thái kết nối và đồng bộ của Vector Store (Qdrant Cloud hoặc Local Disk)."""
    qdrant_ok = False
    total_chunks = 0
    try:
        init_collection()
        info = client.get_collection(collection_name=QDRANT_COLLECTION)
        total_chunks = int(info.points_count or 0)
        qdrant_ok = True
    except Exception:
        qdrant_ok = False

    return {
        "backend_mode": VECTOR_BACKEND_MODE,
        "qdrant_cloud_configured": bool(QDRANT_URL),
        "qdrant_connected": qdrant_ok,
        "collection": QDRANT_COLLECTION,
        "embedding_model": EMBEDDING_MODEL,
        "chunker_version": CHUNKER_VERSION,
        "total_chunks": total_chunks,
        "active_documents": len(get_active_documents()),
    }


def sync_documents_metadata_from_gateway(documents: list[dict]) -> dict:
    """
    Đồng bộ quyền truy cập audience và kiểm tra các doc_id do Main Backend quản lý có tồn tại trên Qdrant không.
    """
    ensure_audience_metadata_migrated()
    updated_count = 0
    missing_doc_ids: list[str] = []

    for item in documents:
        doc_id = str(item.get("doc_id") or "").strip()
        if not doc_id:
            continue
        aud = normalize_audience(item.get("audience"), fallback=list(DEFAULT_LEGACY_AUDIENCE))
        rev = bool(item.get("audience_reviewed", True))
        res = update_document_audience(doc_id=doc_id, audience=aud, audience_reviewed=rev)
        if res is None:
            missing_doc_ids.append(doc_id)
        else:
            updated_count += 1

    return {
        "synced_count": updated_count,
        "missing_doc_ids": missing_doc_ids,
        "total_chunks": get_total_chunk_count(),
    }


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


def ensure_audience_metadata_migrated():
    """
    Migration tự động cho các tài liệu cũ trong registry.json và Qdrant:
      - Tài liệu chuẩn system_corpus_v1 nhận phân quyền chuẩn trong CORPUS_AUDIENCE_MAP (audience_reviewed=True).
      - Tài liệu cũ do Admin tải lên trước đây nhận mặc định ['student', 'teacher', 'staff', 'admin']
        và audience_reviewed=False để Admin rà soát.
    """
    global _audience_migrated
    if _audience_migrated:
        return

    init_collection()
    registry = load_registry()
    registry_changed = False

    for doc in registry:
        fname = doc.get("filename", "")
        is_corpus = doc.get("uploaded_by") == "system_corpus_v1" or fname in CORPUS_AUDIENCE_MAP
        expected_aud = CORPUS_AUDIENCE_MAP.get(fname, list(DEFAULT_LEGACY_AUDIENCE))
        if "audience" not in doc or not doc.get("audience"):
            doc["audience"] = list(expected_aud)
            doc["audience_reviewed"] = True if is_corpus else False
            registry_changed = True
        elif "audience_reviewed" not in doc:
            doc["audience_reviewed"] = True if is_corpus else False
            registry_changed = True

    if registry_changed:
        save_registry(registry)

    # Kiểm tra các point trong Qdrant chưa có trường audience hoặc cần đồng bộ với registry
    doc_aud_map = {
        d["id"]: (
            normalize_audience(d.get("audience")),
            bool(d.get("audience_reviewed", d.get("uploaded_by") == "system_corpus_v1")),
        )
        for d in registry
        if d.get("id")
    }

    records, _ = client.scroll(
        collection_name=QDRANT_COLLECTION,
        limit=10000,
        with_payload=True,
        with_vectors=False,
    )
    points_to_update_by_doc: dict[str, list] = {}
    fallback_Meta: dict[str, tuple[list[str], bool]] = {}

    for pt in records:
        payload = pt.payload or {}
        doc_id = payload.get("doc_id", "")
        fname = payload.get("filename", "")
        cur_aud = payload.get("audience")
        expected_aud, expected_rev = doc_aud_map.get(
            doc_id,
            (
                CORPUS_AUDIENCE_MAP.get(fname, list(DEFAULT_LEGACY_AUDIENCE)),
                fname in CORPUS_AUDIENCE_MAP,
            ),
        )
        if not isinstance(cur_aud, list) or cur_aud != expected_aud or "audience_reviewed" not in payload:
            points_to_update_by_doc.setdefault(doc_id, []).append(pt.id)
            fallback_Meta[doc_id] = (expected_aud, expected_rev)

    if points_to_update_by_doc:
        for doc_id, pt_ids in points_to_update_by_doc.items():
            aud, rev = fallback_Meta[doc_id]
            client.set_payload(
                collection_name=QDRANT_COLLECTION,
                payload={"audience": aud, "audience_reviewed": rev},
                points=pt_ids,
            )
        bump_bm25_cache_version()

    _audience_migrated = True


def ensure_knowledge_base_indexed(force_reindex: bool = False) -> int:
    """
    Đảm bảo toàn bộ tài liệu chuẩn hóa trong thư mục knowledge_base/ đã được index vào Qdrant
    bằng đúng mô hình neural EMBEDDING_MODEL & CHUNKER_VERSION hiện hành và có đầy đủ metadata audience.
    Tự động khôi phục registry.json từ Qdrant nếu chạy lại container mới (HF Space / Docker).
    """
    from app.rag.chunker import chunk_text

    init_collection()
    reconcile_registry_from_qdrant()

    if not os.path.exists(KB_DIR):
        ensure_audience_metadata_migrated()
        return get_total_chunk_count()

    kb_files = sorted([f for f in os.listdir(KB_DIR) if f.endswith(".md") or f.endswith(".txt")])
    if not kb_files:
        ensure_audience_metadata_migrated()
        return get_total_chunk_count()

    # Kiểm tra xem các điểm thuộc system_corpus_v1 đã được nhúng bằng EMBEDDING_MODEL & CHUNKER_VERSION hiện tại chưa
    if not force_reindex:
        sample_pts, _ = client.scroll(
            collection_name=QDRANT_COLLECTION,
            scroll_filter=Filter(must=[FieldCondition(key="uploaded_by", match=MatchValue(value="system_corpus_v1"))]),
            limit=5,
            with_payload=True,
            with_vectors=False,
        )
        if sample_pts:
            sample_payload = sample_pts[0].payload or {}
            sample_model = sample_payload.get("embedding_model")
            sample_chunker = sample_payload.get("chunker_version")
            if sample_model != EMBEDDING_MODEL or sample_chunker != CHUNKER_VERSION:
                force_reindex = True

    if force_reindex:
        # Xóa các collection phụ để ép đồng bộ lại theo tập chunks/embeddings mới nhất
        for model_key in SUPPORTED_EMBEDDING_MODELS.values():
            sec_col = get_collection_name_for_model(model_key)
            if sec_col != QDRANT_COLLECTION:
                try:
                    if client.collection_exists(collection_name=sec_col):
                        client.delete_collection(collection_name=sec_col)
                except Exception:
                    pass
        _indexed_model_collections.clear()

    active_docs = {d.get("filename"): d for d in get_active_documents()}
    existing_chunks = get_total_chunk_count()

    for fname in kb_files:
        if fname in active_docs and existing_chunks > 0 and not force_reindex:
            continue
        fpath = os.path.join(KB_DIR, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            text = f.read()
        if len(text.strip()) < 10:
            continue

        default_aud = CORPUS_AUDIENCE_MAP.get(fname, list(DEFAULT_LEGACY_AUDIENCE))
        chunks = chunk_text(text, chunk_size=1480, overlap=180)
        # Nếu tài liệu đã có trong registry nhưng cần re-embed lại vector neural chuẩn
        if fname in active_docs:
            old_doc_id = active_docs[fname]["id"]
            remove_document_chunks(old_doc_id)
            doc_id = old_doc_id
            doc_category = active_docs[fname].get("doc_category", "business")
            doc_audience = normalize_audience(active_docs[fname].get("audience"), fallback=default_aud)
            register_document(
                filename=fname,
                chunk_count=len(chunks),
                doc_category=doc_category,
                uploaded_by="system_corpus_v1",
                audience=doc_audience,
                audience_reviewed=True,
                doc_id=doc_id,
            )
        else:
            doc_num = 0
            try:
                doc_num = int(fname.split("_")[0])
            except ValueError:
                pass
            doc_category = "learning" if doc_num >= 17 or "chien_thuat" in fname or "cam_nang" in fname else "business"
            doc_audience = list(default_aud)
            doc_id = deterministic_corpus_doc_id(fname)
            remove_document_chunks(doc_id)
            register_document(
                filename=fname,
                chunk_count=len(chunks),
                doc_category=doc_category,
                uploaded_by="system_corpus_v1",
                audience=doc_audience,
                audience_reviewed=True,
                doc_id=doc_id,
            )

        doc_metadata = {
            "doc_id": doc_id,
            "filename": fname,
            "uploaded_by": "system_corpus_v1",
            "uploaded_at": datetime.now().isoformat(),
            "doc_category": doc_category,
            "audience": doc_audience,
            "audience_reviewed": True,
            "chunker_version": CHUNKER_VERSION,
        }
        add_to_vector_store(chunks, doc_metadata)

    ensure_audience_metadata_migrated()
    return get_total_chunk_count()


def ensure_model_collection_indexed(model_key: str | None = None) -> str:
    """
    Đảm bảo collection riêng cho một mô hình embedding (vd: vinai/phobert-base-v2 768-d,
    offline-ngram-384 384-d) đã được khởi tạo và nạp đầy đủ các chunk hiện hành theo đúng số chiều gốc.
    """
    ensure_knowledge_base_indexed()
    resolved = resolve_embedding_model_name(model_key)
    collection_name = get_collection_name_for_model(model_key)
    if collection_name == QDRANT_COLLECTION:
        return QDRANT_COLLECTION

    if collection_name in _indexed_model_collections and client.collection_exists(collection_name=collection_name):
        return collection_name

    base_chunks = get_all_stored_chunks()
    if not base_chunks:
        return QDRANT_COLLECTION

    dim = get_model_dimension(model_key)
    if client.collection_exists(collection_name=collection_name):
        existing_pts, _ = client.scroll(
            collection_name=collection_name,
            limit=10000,
            with_payload=True,
            with_vectors=False,
        )
        existing_ids = {str(p.id) for p in existing_pts}
        base_ids = {item["point_id"] for item in base_chunks}
        stale_ids = list(existing_ids - base_ids)
        if stale_ids:
            client.delete(collection_name=collection_name, points_selector=stale_ids)
            existing_ids -= set(stale_ids)
        if existing_ids == base_ids:
            # Đảm bảo payload audience trong collection phụ luôn đồng bộ với base_chunks
            base_aud_map = {item["point_id"]: item.get("audience", DEFAULT_LEGACY_AUDIENCE) for item in base_chunks}
            for p in existing_pts:
                pid = str(p.id)
                if pid in base_aud_map and (p.payload or {}).get("audience") != base_aud_map[pid]:
                    client.set_payload(
                        collection_name=collection_name,
                        payload={"audience": base_aud_map[pid]},
                        points=[p.id],
                    )
            _indexed_model_collections.add(collection_name)
            return collection_name
    else:
        init_collection(collection_name=collection_name, vector_size=dim)
    model = get_embed_model(model_key)
    texts = [item["content"] for item in base_chunks]
    embeddings = model.encode(texts)

    points = []
    for item, vec in zip(base_chunks, embeddings):
        points.append(
            PointStruct(
                id=item["point_id"],
                vector=vec.tolist(),
                payload={
                    "chunk": item["content"],
                    "chunk_index": item.get("chunk_index", 0),
                    "filename": item["filename"],
                    "doc_id": item["doc_id"],
                    "doc_category": item["doc_category"],
                    "audience": item.get("audience", list(DEFAULT_LEGACY_AUDIENCE)),
                    "audience_reviewed": item.get("audience_reviewed", True),
                    "embedding_model": resolved,
                },
            )
        )

    client.upsert(collection_name=collection_name, wait=True, points=points)
    _indexed_model_collections.add(collection_name)
    print(f"Indexed {len(points)} chunks into '{collection_name}' (dim={dim}, model={resolved}).")
    return collection_name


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
