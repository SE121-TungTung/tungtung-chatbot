from fastapi import APIRouter, HTTPException, Query, Header
from typing import Optional
from app.core.config import INTERNAL_API_KEY
from app.rag.evaluator import run_ragas_benchmark, get_cached_ragas_results

router = APIRouter(tags=["RAGAs Evaluation"])


def _verify_api_key(x_api_key: Optional[str]):
    if not x_api_key or x_api_key != INTERNAL_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Truy cập trực tiếp bị từ chối: Thiếu hoặc sai khóa bảo mật nội bộ (x-api-key).",
        )


@router.post("/evaluation/ragas-benchmark")
@router.post("/api/v1/evaluation/ragas-benchmark")
async def trigger_ragas_benchmark(
    sample_size: Optional[int] = Query(None, description="Số lượng câu hỏi chạy thử nghiệm (Mặc định: toàn bộ 80 câu Ground-Truth)"),
    use_llm_judge: bool = Query(True, description="Chạy bổ sung Gemini LLM-as-a-Judge trên kiến trúc đề xuất"),
    llm_judge_sample_size: Optional[int] = Query(None, description="Số mẫu chạy Gemini LLM-as-a-Judge (Mặc định: toàn bộ)"),
    x_api_key: Optional[str] = Header(None),
):
    """
    Chạy thực nghiệm tự động đánh giá 4 chỉ số RAGAs (Faithfulness, Answer Relevance, Context Precision, Context Recall)
    trên bộ Ground-Truth 80 câu đối với các cấu hình Retrieval (Standard, Hybrid, Hybrid + Reranker) và LLM-as-a-Judge.
    """
    _verify_api_key(x_api_key)
    try:
        result = run_ragas_benchmark(
            sample_size=sample_size,
            run_llm_judge=use_llm_judge,
            llm_judge_sample_size=llm_judge_sample_size,
        )
        return {
            "status": "success",
            "data": result,
            "message": "Đã hoàn tất chạy đánh giá định lượng RAGAs và xuất báo cáo."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi chạy RAGAs benchmark: {str(e)}")


@router.get("/evaluation/results")
@router.get("/api/v1/evaluation/results")
async def get_evaluation_results(x_api_key: Optional[str] = Header(None)):
    """
    Lấy bảng số liệu chi tiết 4 metrics RAGAs và dữ liệu biểu đồ đối sánh.
    """
    _verify_api_key(x_api_key)
    try:
        result = get_cached_ragas_results()
        return {
            "status": "success",
            "data": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi đọc kết quả đánh giá RAGAs: {str(e)}")

