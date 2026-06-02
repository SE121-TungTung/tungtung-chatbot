from fastapi import APIRouter, UploadFile, File, Header, HTTPException, Query
from app.core.config import INTERNAL_API_KEY
from app.rag.chunker import chunk_text
from app.rag.store import (
    add_to_vector_store, remove_document_chunks,
    register_document, unregister_document,
    get_active_documents, get_total_chunk_count
)
from app.rag.retriever import retrieve_with_sources
import io
import json
from datetime import datetime

try:
    # pyrefly: ignore [missing-import]
    from pypdf import PdfReader
    from docx import Document
except ImportError:
    print("CRITICAL WARNING: Thiếu thư viện 'pypdf' hoặc 'python-docx'. Chức năng đọc file sẽ lỗi.")

router = APIRouter()


def _verify_api_key(x_api_key: str):
    """Verify internal API key"""
    if x_api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=403, detail="Sai mã bảo mật (API Key).")


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_category: str = Query("business", description="Phân loại: business (nghiệp vụ) hoặc learning (học tập)"),
    uploaded_by: str = Query("system", description="ID hoặc tên người upload"),
    x_api_key: str = Header(...)
):
    """
    Upload và index tài liệu mới.
    Incremental: KHÔNG ghi đè data cũ, APPEND thêm vào vector store.
    """
    _verify_api_key(x_api_key)

    filename = file.filename.lower()
    content_bytes = await file.read()
    text_content = ""

    try:
        if filename.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(content_bytes))
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text_content += extracted + "\n"
        
        elif filename.endswith(".docx"):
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
            uploaded_by=uploaded_by
        )

        # 2. Add chunks to vector store with metadata
        doc_metadata = {
            "doc_id": doc_id,
            "filename": file.filename,
            "uploaded_by": uploaded_by,
            "uploaded_at": datetime.now().isoformat(),
            "doc_category": doc_category
        }
        add_to_vector_store(chunks, doc_metadata)

        return {
            "status": "success",
            "doc_id": doc_id,
            "filename": file.filename,
            "doc_category": doc_category,
            "chunks_created": len(chunks),
            "total_chunks": get_total_chunk_count(),
            "message": "Đã học xong tài liệu mới! (Dữ liệu cũ được giữ nguyên)"
        }

    except Exception as e:
        print(f"Ingest Error: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý file: {str(e)}")


@router.get("/documents")
async def list_documents(x_api_key: str = Header(...)):
    """Liệt kê tất cả documents đã upload (active)"""
    _verify_api_key(x_api_key)
    
    documents = get_active_documents()
    return {
        "status": "success",
        "total": len(documents),
        "total_chunks": get_total_chunk_count(),
        "documents": documents
    }


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, x_api_key: str = Header(...)):
    """
    Xóa 1 document cụ thể và tất cả chunks liên quan.
    Document vẫn được giữ lại trong registry (status=archived) để audit.
    """
    _verify_api_key(x_api_key)
    
    # 1. Remove chunks from vector store
    removed_chunks = remove_document_chunks(doc_id)
    
    # 2. Archive in registry
    found = unregister_document(doc_id)
    
    if not found:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} không tồn tại.")
    
    return {
        "status": "success",
        "doc_id": doc_id,
        "chunks_removed": removed_chunks,
        "total_chunks": get_total_chunk_count(),
        "message": f"Đã xóa document và {removed_chunks} chunks liên quan."
    }


@router.get("/search")
async def search_materials(
    query: str = Query(..., description="Từ khóa tìm kiếm"),
    top_k: int = Query(3, description="Số lượng kết quả"),
    x_api_key: str = Header(...)
):
    """
    Tìm kiếm tài liệu học tập (RAG) cho recommendation service.
    """
    _verify_api_key(x_api_key)
    
    results = retrieve_with_sources(query, top_k)
    return {
        "status": "success",
        "results": results
    }