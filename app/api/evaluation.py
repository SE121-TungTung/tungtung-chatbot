from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.rag.evaluator import run_ragas_benchmark, get_cached_ragas_results

router = APIRouter(tags=["RAGAs Evaluation"])


@router.post("/evaluation/ragas-benchmark")
@router.post("/api/v1/evaluation/ragas-benchmark")
async def trigger_ragas_benchmark(
    sample_size: Optional[int] = Query(None, description="Số lượng câu hỏi chạy thử nghiệm (Mặc định: toàn bộ 80 câu Ground-Truth)")
):
    """
    Chạy thực nghiệm tự động đánh giá 4 chỉ số RAGAs (Faithfulness, Answer Relevance, Context Precision, Context Recall)
    trên bộ Ground-Truth 80 câu đối với các cấu hình Retrieval (Standard, Hybrid, Hybrid + Reranker) và Embedding models.
    """
    try:
        result = run_ragas_benchmark(sample_size=sample_size)
        return {
            "status": "success",
            "data": result,
            "message": "Đã hoàn tất chạy đánh giá định lượng RAGAs và xuất báo cáo."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi chạy RAGAs benchmark: {str(e)}")


@router.get("/evaluation/results")
@router.get("/api/v1/evaluation/results")
async def get_evaluation_results():
    """
    Lấy bảng số liệu chi tiết 4 metrics RAGAs và dữ liệu biểu đồ đối sánh.
    """
    try:
        result = get_cached_ragas_results()
        return {
            "status": "success",
            "data": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi đọc kết quả đánh giá RAGAs: {str(e)}")

