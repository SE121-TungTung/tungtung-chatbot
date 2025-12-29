---
title: TungTung Chatbot Service
emoji: 🤖
colorFrom: blue
colorTo: indigo
sdk: docker
pinned: false
app_port: 7860
---

# TungTung AI Chatbot Service

Chào mừng bạn đến với **TungTung AI Chatbot Service**. Đây là một Microservice cung cấp khả năng trả lời tự động thông minh, kết hợp giữa công nghệ **RAG (Retrieval-Augmented Generation)** để tra cứu thông tin nội bộ và **LLM (Large Language Model)** để giải đáp kiến thức Tiếng Anh tổng quát.

Dự án được xây dựng tối ưu cho việc tích hợp vào hệ thống quản lý Trung tâm Anh ngữ, hỗ trợ đa dạng vai trò người dùng (Học viên, Giáo viên, Nhân viên).

---

## 🛠 Tech Stack (Công nghệ sử dụng)

- **Core Framework:** [FastAPI](https://fastapi.tiangolo.com/) - High performance API framework.
- **Generative AI:** Google Gemini 2.5 Flash (thông qua `google-generativeai`).
- **Vector Database:** [FAISS](https://github.com/facebookresearch/faiss) (Local Vector Store) - Tối ưu chi phí, không cần server DB riêng.
- **Embeddings:** SentenceTransformers (`all-MiniLM-L6-v2`).
- **Document Processing:** `pypdf` (PDF), `python-docx` (Word), `json`.

---

## 🚀 Cài đặt & Chạy ứng dụng (Local Development)

### 1. Yêu cầu môi trường

- Python 3.10 trở lên.
- Đã cài đặt `git`.

### 2. Thiết lập biến môi trường

Tạo file `.env` tại thư mục gốc dựa trên file `.env.example`:

```bash
cp .env.example .env
```

Cập nhật các thông tin quan trọng trong `.env`:

- `GEMINI_API_KEY`: API Key lấy từ [Google AI Studio](https://aistudio.google.com/).
- `INTERNAL_API_KEY`: Chuỗi bí mật tự định nghĩa (Dùng để bảo vệ API Upload tài liệu).

### 3. Cài đặt thư viện

Khuyến khích sử dụng môi trường ảo (Virtual Environment):

```bash
# Tạo môi trường ảo
python -m venv venv

# Kích hoạt (Windows)
.\venv\Scripts\activate
# Kích hoạt (macOS/Linux)
source venv/bin/activate

# Cài đặt dependencies
pip install -r requirements.txt
```

### 4. Khởi chạy Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Server sẽ hoạt động tại: `http://localhost:8000`
- Tài liệu Swagger UI: `http://localhost:8000/docs`

---

## 📚 API Documentation (Dành cho Backend Integration)

Hệ thống cung cấp 2 endpoints chính: Upload dữ liệu (Ingest) và Chat (Query).

### 1. Upload Tài liệu (Ingest API)

**Mô tả:** Dùng cho Admin upload các file nội quy, giáo trình, học phí... để Bot "học".

- **Endpoint:** `POST /api/ingest/upload`
- **Authentication:** Yêu cầu Header `x-api-key` khớp với `INTERNAL_API_KEY` trong file `.env`.
- **Hỗ trợ định dạng:** PDF (`.pdf`), Word (`.docx`), Text (`.txt`, `.md`), JSON (`.json`).

**Request (Multipart/Form-Data):**
| Key | Type | Description |
| :--- | :--- | :--- |
| `file` | File | File tài liệu cần upload. |

**Response Example:**

```json
{
  "status": "success",
  "filename": "noi_quy_hoc_vien_2024.pdf",
  "chunks_created": 45,
  "message": "Đã học xong tài liệu mới!"
}
```

---

### 2. Gửi tin nhắn (Chat API)

**Mô tả:** Dùng cho Client (Web/App) gửi câu hỏi của người dùng.

- **Endpoint:** `POST /api/chat/message`
- **Authentication:** Public (Hoặc cấu hình thêm tùy nhu cầu).

**Request Body (JSON):**

```json
{
  "message": "Tôi đi trễ 20 phút có bị phạt không?",
  "user_role": "student",
  "history": [
    { "role": "user", "content": "Trung tâm mở cửa lúc mấy giờ?" },
    {
      "role": "model",
      "content": "Chào bạn, trung tâm mở cửa từ 8h00 đến 21h00 ạ."
    }
  ]
}
```

**Chi tiết tham số:**

| Field       | Type   | Required | Description                                                               |
| ----------- | ------ | -------- | ------------------------------------------------------------------------- |
| `message`   | string | **Yes**  | Câu hỏi hiện tại của người dùng.                                          |
| `user_role` | string | No       | Vai trò người dùng (Mặc định: `general`). Xem bảng Role Mapping bên dưới. |
| `history`   | array  | No       | Lịch sử chat (để giữ ngữ cảnh). Gồm các object `{role: "user"             |

**Role Mapping (`user_role`):**
Hệ thống sẽ dựa vào role để lọc nội dung trả lời phù hợp (Ví dụ: Nội quy giáo viên khác nội quy học viên).

- `student`: Học viên.
- `teacher`: Giáo viên.
- `office_admin`: Nhân viên văn phòng.
- `center_admin`: Chủ trung tâm.
- `system_admin`: Admin Hệ thống.
- `general`: Khách vãng lai (mặc định).

**Response Example:**

```json
{
  "reply": "Chào bạn, theo quy định dành cho **Học viên**, nếu bạn đi trễ quá 15 phút sẽ không được điểm danh buổi học đó nhé. Bạn cố gắng đi sớm hơn nha!"
}
```

---

## 📂 Cấu trúc Dự án

```text
/app
├── /api            # Chứa các Router (Endpoints)
│   ├── chat.py     # Xử lý luồng chat
│   └── ingest.py   # Xử lý upload & chunking file
├── /core           # Cấu hình hệ thống (Config, Env)
├── /llm            # Module giao tiếp với AI (Gemini)
│   ├── base.py     # Interface chuẩn
│   └── gemini.py   # Implementation
├── /rag            # Logic xử lý dữ liệu & Vector DB
│   ├── chunker.py  # Cắt nhỏ văn bản thông minh
│   ├── store.py    # Quản lý FAISS (Lưu/Đọc)
│   └── retriever.py# Tìm kiếm vector
└── main.py         # Entry point của ứng dụng

```

## ⚠️ Lưu ý khi triển khai (Deployment)

1. **Dữ liệu Vector:**

- Mặc định hệ thống lưu vector index tại thư mục `data/vectors`.
- Nếu deploy trên **Docker/HuggingFace Spaces** (phiên bản miễn phí), dữ liệu này sẽ bị reset khi restart container.
- _Khuyến nghị cho Production:_ Nên mount volume hoặc sử dụng Vector DB cloud (như Pinecone, Weaviate) nếu cần lưu trữ lâu dài.

2. **Giới hạn Google Gemini:**

- Key miễn phí có giới hạn số lượng request/phút (RPM). Hãy theo dõi dashboard Google AI Studio.

---

**© 2025 TungTung English Center.**
Developed by [Your Name/Team].
