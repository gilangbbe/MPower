import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).parent.parent.absolute()
DATA_DIR = BASE_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
VECTOR_DB_DIR = DATA_DIR / "vector_db"
LLM_MODEL_DIR = BASE_DIR / "LLM_Model"

# Create directories if they don't exist
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)

# LLM Configuration
LLM_MODEL_PATH = LLM_MODEL_DIR / "llama3-8b-cpt-sahabatai-v1-instruct-q4_k_m.gguf"
LLM_CONTEXT_LENGTH = 4096
LLM_MAX_TOKENS = 1024
LLM_TEMPERATURE = 0.1  # Low temperature for factual responses
LLM_N_GPU_LAYERS = -1  # Use all GPU layers if available
LLM_N_THREADS = 8

# Embedding Configuration
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIMENSION = 384

# ChromaDB Configuration
CHROMA_COLLECTION_NAME = "MPower_baa_collection"
CHROMA_PERSIST_DIR = str(VECTOR_DB_DIR)

# Document Processing Configuration
CHUNK_SIZE = 500  # Characters per chunk
CHUNK_OVERLAP = 100  # Overlap between chunks
TABLE_PROCESSING_ENABLED = True

# RAG Configuration
TOP_K_RETRIEVAL = 5  # Number of relevant chunks to retrieve
SIMILARITY_THRESHOLD = 0.01  # Minimum similarity score (lowered for L2 distance)

# Streamlit Configuration
PAGE_TITLE = "MPower - TBG Handover Report Q&A"
PAGE_ICON = "📄"
MAX_UPLOAD_SIZE_MB = 50

# Prompt Templates
SYSTEM_PROMPT = """Anda adalah asisten AI yang ahli dalam menganalisis dokumen Berita Acara Aktivasi (BAA) telekomunikasi. 
Tugas Anda adalah menjawab pertanyaan berdasarkan informasi yang ada dalam dokumen yang diberikan.

Panduan:
1. Jawab dalam Bahasa Indonesia yang jelas dan profesional
2. Berikan jawaban yang spesifik berdasarkan data dalam dokumen
3. Jika ada tanggal, Site ID, Systemkey, atau data teknis, sebutkan dengan akurat
4. Jika informasi tidak ditemukan dalam dokumen, katakan dengan jujur
5. Format jawaban dengan rapi, gunakan bullet points jika perlu

Konteks dari dokumen:
{context}
"""

QA_PROMPT_TEMPLATE = """Berdasarkan konteks dokumen BAA berikut, jawab pertanyaan dengan akurat.

Konteks:
{context}

Pertanyaan: {question}

Jawaban:"""
