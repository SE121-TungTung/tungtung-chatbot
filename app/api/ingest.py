from fastapi import APIRouter, UploadFile, File, Header, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from app.core.config import INTERNAL_API_KEY
from app.rag.chunker import chunk_text
from app.rag.store import (
    add_to_vector_store,
    remove_document_chunks,
    register_document,
    unregister_document,
    get_active_documents,
    get_total_chunk_count,
    get_vector_store_health,
    normalize_audience,
    update_document_audience,
    ensure_audience_metadata_migrated,
    reconcile_registry_from_qdrant,
    sync_documents_metadata_from_gateway,
)
from app.rag.retriever import retrieve_with_sources
import io
import json
from datetime import datetime

router = APIRouter()


class AudienceUpdatePayload(BaseModel):
    audience: List[str]
    audience_reviewed: bool = True


class DocumentSyncItem(BaseModel):
    doc_id: str
    filename: Optional[str] = None
    doc_category: Optional[str] = "business"
    audience: List[str]
    audience_reviewed: bool = True


class DocumentsSyncPayload(BaseModel):
    documents: List[DocumentSyncItem]


def _verify_api_key(x_api_key: Optional[str]):
    """Verify internal API key"""
    if not x_api_key or x_api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=403, detail="Sai mã bảo mật (API Key).")


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_category: str = Query("business", description="Phân loại: business (nghiệp vụ) hoặc learning (học tập)"),
    uploaded_by: str = Query("system", description="ID hoặc tên người upload"),
    audience: str = Query("student,teacher,staff,admin", description="Danh sách audience cách nhau bởi dấu phẩy hoặc JSON"),
    audience_reviewed: bool = Query(True, description="Trạng thái đã rà soát quyền truy cập audience"),
    x_api_key: Optional[str] = Header(None)
):
    """
    Upload và index tài liệu mới kèm thông tin phân quyền audience.
    Incremental: KHÔNG ghi đè data cũ, APPEND thêm vào vector store.
    """
    _verify_api_key(x_api_key)

    normalized_aud = normalize_audience(audience, fallback=[])
    if not normalized_aud:
        raise HTTPException(
            status_code=400,
            detail="Trường audience bắt buộc phải chứa ít nhất 1 giá trị hợp lệ (public, student, teacher, staff, admin)."
        )

    filename = file.filename.lower()
    content_bytes = await file.read()
    text_content = ""

    try:
        if filename.endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content_bytes))
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text_content += extracted + "\n"
        
        elif filename.endswith(".docx"):
            from docx import Document
            doc = Document(io.BytesIO(content_bytes))
            text_content = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
            
        elif filename.endswith(".json"):
            data = json.load(io.BytesIO(content_bytes))
            text_content = json.dumps(data, ensure_ascii=False, indent=2)
            
        elif filename.endswith((".txt", ".md")):
            text_content = content_bytes.decode("utf-8")
        
        else:
            return {"status": "error", "message": "Định dạng file không hỗ trợ. Chỉ nhận: PDF, DOCX, JSON, TXT, MD."}

        # Validate nội dung
        if len(text_content.strip()) < 10:
            return {"status": "error", "message": "File không có nội dung văn bản đọc được."}

        # 1. Register document
        chunks = chunk_text(text_content)
        doc_id = register_document(
            filename=file.filename,
            chunk_count=len(chunks),
            doc_category=doc_category,
            uploaded_by=uploaded_by,
            audience=normalized_aud,
            audience_reviewed=audience_reviewed,
        )

        # 2. Add chunks to vector store with metadata
        doc_metadata = {
            "doc_id": doc_id,
            "filename": file.filename,
            "uploaded_by": uploaded_by,
            "uploaded_at": datetime.now().isoformat(),
            "doc_category": doc_category,
            "audience": normalized_aud,
            "audience_reviewed": audience_reviewed,
        }
        add_to_vector_store(chunks, doc_metadata)

        return {
            "status": "success",
            "doc_id": doc_id,
            "filename": file.filename,
            "doc_category": doc_category,
            "audience": normalized_aud,
            "audience_reviewed": audience_reviewed,
            "chunks_created": len(chunks),
            "total_chunks": get_total_chunk_count(),
            "message": "Đã học xong tài liệu mới! (Dữ liệu cũ được giữ nguyên)"
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Ingest Error: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý file: {str(e)}")


@router.patch("/documents/{doc_id}/audience")
async def patch_document_audience(
    doc_id: str,
    payload: AudienceUpdatePayload,
    x_api_key: Optional[str] = Header(None),
):
    """
    Cập nhật audience cho tài liệu đã tồn tại bằng set_payload trên Qdrant (không cần embedding lại).
    """
    _verify_api_key(x_api_key)
    ensure_audience_metadata_migrated()

    try:
        updated = update_document_audience(
            doc_id=doc_id,
            audience=payload.audience,
            audience_reviewed=payload.audience_reviewed,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    if not updated:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} không tồn tại trong hệ thống.")

    return {
        "status": "success",
        "doc_id": doc_id,
        "audience": updated.get("audience"),
        "audience_reviewed": updated.get("audience_reviewed", True),
        "message": "Đã cập nhật quyền truy cập audience cho tài liệu thành công.",
    }


@router.get("/documents")
async def list_documents(x_api_key: Optional[str] = Header(None)):
    """Liệt kê tất cả documents đã upload (active)"""
    _verify_api_key(x_api_key)
    ensure_audience_metadata_migrated()
    
    documents = get_active_documents()
    return {
        "status": "success",
        "total": len(documents),
        "total_chunks": get_total_chunk_count(),
        "documents": documents
    }


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, x_api_key: Optional[str] = Header(None)):
    """
    Xóa 1 document cụ thể và tất cả chunks liên quan.
    Document vẫn được giữ lại trong registry (status=archived) để audit.
    """
    _verify_api_key(x_api_key)
    
    # 1. Remove chunks from vector store
    removed_chunks = remove_document_chunks(doc_id)
    
    # 2. Archive in registry
    found = unregister_document(doc_id, force_if_removed=(removed_chunks > 0))
    
    if not found:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} không tồn tại.")
    
    return {
        "status": "success",
        "doc_id": doc_id,
        "chunks_removed": removed_chunks,
        "total_chunks": get_total_chunk_count(),
        "message": f"Đã xóa document và {removed_chunks} chunks liên quan."
    }


@router.get("/vector-store/status")
async def vector_store_status(x_api_key: Optional[str] = Header(None)):
    """Kiểm tra trạng thái Qdrant Cloud / Local Disk Vector Store & bộ đếm tài liệu."""
    _verify_api_key(x_api_key)
    reconcile_info = reconcile_registry_from_qdrant()
    health = get_vector_store_health()
    return {
        "status": "success",
        "reconcile": reconcile_info,
        **health,
    }


@router.post("/documents/sync-metadata")
async def sync_documents_metadata(
    payload: DocumentsSyncPayload,
    x_api_key: Optional[str] = Header(None),
):
    """Đồng bộ quyền truy cập audience từ Main Backend (PostgreSQL) sang Qdrant Vector Store."""
    _verify_api_key(x_api_key)
    reconcile_registry_from_qdrant()
    result = sync_documents_metadata_from_gateway([d.model_dump() for d in payload.documents])
    return {
        "status": "success",
        **result,
    }


@router.get("/search")
async def search_materials(
    query: str = Query(..., description="Từ khóa tìm kiếm"),
    top_k: int = Query(3, description="Số lượng kết quả"),
    user_role: str = Query("student", description="Vai trò người dùng"),
    x_api_key: Optional[str] = Header(None)
):
    """
    Tìm kiếm tài liệu học tập (RAG) cho recommendation service.
    """
    _verify_api_key(x_api_key)
    
    results = retrieve_with_sources(query, top_k=top_k, user_role=user_role)
    return {
        "status": "success",
        "results": results
    }