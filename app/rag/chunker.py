def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 100) -> list[str]:
    """
    Cắt văn bản thông minh: Ưu tiên ngắt ở dấu xuống dòng, sau đó đến dấu chấm câu.
    """
    if not text:
        return []

    chunks = []
    start = 0
    text_len = len(text)

    # Các ký tự ưu tiên để ngắt đoạn (theo thứ tự ưu tiên)
    separators = ["\n\n", "\n", ". ", "? ", "! ", " ", ""]

    while start < text_len:
        end = min(start + chunk_size, text_len)
        
        # Nếu chưa hết văn bản, cố gắng tìm điểm ngắt hợp lý (không cắt giữa chừng từ)
        if end < text_len:
            # Tìm separator tốt nhất gần cuối đoạn chunk hiện tại
            best_split = -1
            for sep in separators:
                # Tìm vị trí xuất hiện cuối cùng của separator trong vùng an toàn
                # (để không làm đoạn quá ngắn)
                search_start = max(start, end - overlap) 
                split_pos = text.rfind(sep, search_start, end)
                
                if split_pos != -1:
                    best_split = split_pos + len(sep) # Cắt sau dấu câu
                    break
            
            # Nếu tìm thấy điểm ngắt hợp lý
            if best_split != -1:
                end = best_split
        
        # Lấy đoạn text và làm sạch
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        # Di chuyển con trỏ start, giữ lại phần overlap để AI có ngữ cảnh nối tiếp
        start = end - overlap if end < text_len else end

    return chunks