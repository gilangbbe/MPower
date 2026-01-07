"""
Pydantic Models for API Request/Response
Lightweight schemas optimized for validation performance
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


# ============== Request Models ==============

class QueryRequest(BaseModel):
    """Document query request"""
    question: str = Field(..., min_length=1, max_length=1000, description="Question in Bahasa Indonesia or English")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of documents to retrieve")
    include_sources: bool = Field(default=True, description="Include source references")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "Sebutkan semua Site ID yang ada",
                "top_k": 5,
                "include_sources": True
            }
        }


class DocumentUploadResponse(BaseModel):
    """Response after document upload"""
    success: bool
    document_number: str
    chunks_indexed: int
    message: str


class SearchRequest(BaseModel):
    """Direct vector search request"""
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=20)
    filter_document: Optional[str] = Field(default=None, description="Filter by document number")


# ============== Response Models ==============

class SourceDocument(BaseModel):
    """Source document reference"""
    content: str
    document_number: str
    similarity: float
    chunk_type: str


class QueryResponse(BaseModel):
    """Query response with answer and sources"""
    question: str
    answer: str
    sources: List[SourceDocument] = []
    processing_time_ms: int
    tokens_used: Optional[int] = None


class SearchResult(BaseModel):
    """Vector search result"""
    chunk_id: str
    content: str
    similarity: float
    metadata: Dict[str, Any]


class SearchResponse(BaseModel):
    """Vector search response"""
    query: str
    results: List[SearchResult]
    count: int


class DocumentInfo(BaseModel):
    """Document metadata"""
    document_number: str
    source_file: str
    chunk_count: int


class SystemStats(BaseModel):
    """System statistics"""
    total_documents: int
    total_chunks: int
    model_loaded: bool
    embedding_dimension: int
    memory_usage_mb: float
    cpu_percent: float


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    components: Dict[str, bool]


# ============== Error Models ==============

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
    status_code: int
