import faiss
import pickle
import os
import numpy as np
from sentence_transformers import SentenceTransformer

# Cấu hình đường dẫn lưu dữ liệu
VECTOR_DIR = "data/vectors"
INDEX_FILE = os.path.join(VECTOR_DIR, "index.faiss")
METADATA_FILE = os.path.join(VECTOR_DIR, "metadata.pkl")

# Load model embedding (nhỏ gọn, chạy CPU tốt)
embed_model = SentenceTransformer('all-MiniLM-L6-v2')

def get_embedding(text: str):
    """Chuyển văn bản thành vector"""
    return embed_model.encode([text])[0]

def save_vector_store(chunks: list[str]):
    """Lưu văn bản đã chunk và index vector xuống ổ cứng"""
    if not os.path.exists(VECTOR_DIR):
        os.makedirs(VECTOR_DIR)

    # 1. Tạo Embeddings
    embeddings = embed_model.encode(chunks)
    dimension = embeddings.shape[1]

    # 2. Tạo FAISS Index
    index = faiss.IndexFlatL2(dimension)
    index.add(np.array(embeddings).astype('float32'))

    # 3. Lưu xuống file
    faiss.write_index(index, INDEX_FILE)
    with open(METADATA_FILE, "wb") as f:
        pickle.dump(chunks, f)
    
    print(f"Đã lưu {len(chunks)} chunks vào Vector Store.")

def load_vector_store():
    """Load index và chunks từ ổ cứng lên RAM"""
    if not os.path.exists(INDEX_FILE) or not os.path.exists(METADATA_FILE):
        return None, []
    
    index = faiss.read_index(INDEX_FILE)
    with open(METADATA_FILE, "rb") as f:
        chunks = pickle.load(f)
        
    return index, chunks