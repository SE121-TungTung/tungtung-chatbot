try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    print("WARNING: Chưa cài đặt langchain-text-splitters. Vui lòng chạy: pip install langchain-text-splitters")

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    """
    Cắt văn bản thông minh bằng RecursiveCharacterTextSplitter của Langchain.
    Bảo toàn ngữ cảnh tốt hơn bằng cách ưu tiên giữ nguyên cấu trúc đoạn văn, câu.
    """
    if not text or not text.strip():
        return []

    try:
        # Sử dụng Langchain Splitter
        text_splitter = RecursiveCharacterTextSplitter(
            # Các dấu hiệu ngắt câu/đoạn theo thứ tự ưu tiên
            separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""],
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            length_function=len,
            is_separator_regex=False,
        )
        
        chunks = text_splitter.split_text(text)
        return chunks
        
    except Exception as e:
        print(f"Lỗi khi dùng Langchain splitter: {e}. Đang dùng fallback chunking.")
        # Fallback cơ bản nếu thư viện lỗi
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start = end - overlap if end < text_len else end
        return chunks