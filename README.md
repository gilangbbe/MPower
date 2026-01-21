# MPower - Intelligent Document Q&A System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/LLM-Llama3_SahabatAI-green.svg" alt="LLM">
  <img src="https://img.shields.io/badge/Framework-Streamlit-red.svg" alt="Streamlit">
  <img src="https://img.shields.io/badge/Vector_DB-ChromaDB-orange.svg" alt="ChromaDB">
</p>

## 📋 Overview

MPower adalah sistem Q&A cerdas berbasis RAG (Retrieval-Augmented Generation) yang dirancang khusus untuk menganalisis dokumen **Berita Acara Aktivasi (BAA)** di Tower Bersama Group. Sistem ini memungkinkan divisi marketing untuk dengan mudah melakukan pencarian dan verifikasi informasi dalam dokumen handover.

### ✨ Fitur Utama

- 🔍 **Semantic Search**: Pencarian semantic, bukan hanya keyword matching
- 📊 **Table Extraction**: Ekstraksi otomatis data tabular (Site ID, Systemkey, tanggal, dll)
- 💬 **Interactive Chat**: Antarmuka chat interaktif untuk tanya jawab dokumen
- 📈 **Analytics Dashboard**: Dashboard untuk monitoring dokumen terindeks
- 🔄 **Real-time Processing**: Upload dan proses dokumen secara real-time

## 🏗️ Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────────┐
│                        MPower Architecture                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐     │
│  │   PDF Input  │────▶│  Document    │────▶│   Chunking   │     │
│  │  (BAA Docs)  │     │  Processor   │     │   & Tables   │     │
│  └──────────────┘     └──────────────┘     └──────────────┘     │
│                                                    │              │
│                                                    ▼              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐     │
│  │   User       │     │   RAG Chain  │◀───▶│  Embedding   │     │
│  │   Question   │────▶│  (Retrieval  │     │   Model      │     │
│  └──────────────┘     │  + Generate) │     │ (Multilingual│     │
│                       └──────────────┘     └──────────────┘     │
│                              │                    │              │
│                              ▼                    ▼              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐     │
│  │   Response   │◀────│   LLM        │◀───▶│  ChromaDB    │     │
│  │   (Answer)   │     │ (Llama3      │     │ (Vector DB)  │     │
│  └──────────────┘     │  Sahabat AI) │     └──────────────┘     │
│                       └──────────────┘                          │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Struktur Proyek

```
MPower/
├── main.py                 # Entry point aplikasi
├── app.py                  # Streamlit web interface
├── requirements.txt        # Dependencies
├── README.md              
│
├── src/
│   ├── __init__.py
│   ├── config.py           # Konfigurasi sistem
│   ├── document_processor.py # Pemrosesan PDF & tabel
│   ├── vector_store.py     # ChromaDB & embedding
│   ├── llm_interface.py    # Interface Llama3
│   └── rag_chain.py        # RAG retrieval chain
│
├── data/
│   ├── documents/          # Upload dokumen
│   └── vector_db/          # ChromaDB persistence
│
├── LLM_Model/
│   └── llama3-8b-cpt-sahabatai-v1-instruct-q4_k_m.gguf
│
├── misc/
│   └── BAA_Example*.pdf    # Sample dokumen
│
└── llm_env/                # Python virtual environment
```

## 🚀 Quick Start

### 1. Aktivasi Virtual Environment

```bash
source llm_env/bin/activate  # Linux/Mac
# atau
.\llm_env\Scripts\activate   # Windows
```

### 2. Install Dependencies

```bash
./llm_env/bin/python3 -m pip install -r requirements.txt
```

### 3. Jalankan Aplikasi

```bash
# Web Interface (Streamlit)
./llm_env/bin/python3 main.py

# CLI Mode
./llm_env/bin/python3 main.py --cli

# Index Documents
./llm_env/bin/python3 main.py --index

# Run Tests
./llm_env/bin/python3 main.py --test
```

## 💡 Cara Penggunaan

### Web Interface

1. Buka browser
2. Upload dokumen BAA melalui sidebar
3. Klik "Proses & Indeks Dokumen"
4. Mulai bertanya di tab Chat

### Contoh Pertanyaan

- "Sebutkan semua Site ID yang ada dalam dokumen"
- "Kapan tanggal aktivasi untuk site RINDU_HATI_BTG?"
- "Berapa total panjang FO connection dalam meter?"
- "Apa nomor dokumen BAA dan Ring ID-nya?"
- "Siapa yang menandatangani dokumen ini?"

## 🔧 Konfigurasi

Edit `src/config.py` untuk menyesuaikan:

```python
# LLM Settings
LLM_CONTEXT_LENGTH = 4096
LLM_MAX_TOKENS = 1024
LLM_TEMPERATURE = 0.1

# Embedding Model
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# RAG Settings
TOP_K_RETRIEVAL = 5
CHUNK_SIZE = 500
```

## 📊 Data yang Dapat Diekstrak

Sistem dapat mengekstrak dan menjawab pertanyaan tentang:

| Field | Deskripsi |
|-------|-----------|
| Systemkey | ID unik sistem |
| Origin Site ID | ID lokasi site |
| Origin Site Name | Nama lokasi site |
| ME Ultimate Date | Tanggal ME Ultimate |
| ATP Approved Date | Tanggal approval ATP |
| Traffic Migration Date | Tanggal migrasi traffic |
| Span ID | ID span/link |
| FO Connection | Panjang fiber optic (meter) |
| Activation Date | Tanggal aktivasi |
| BAA Signing Date | Tanggal penandatanganan BAA |

## 🛠️ Teknologi

- **LLM**: Llama3 Sahabat AI (8B, Q4_K_M quantization)
- **Embedding**: Sentence Transformers (Multilingual)
- **Vector DB**: ChromaDB
- **PDF Processing**: pdfplumber
- **Web Framework**: Streamlit
- **Language**: Python 3.9+
