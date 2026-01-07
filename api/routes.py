import os
import time
import asyncio
from pathlib import Path
from typing import List
from datetime import datetime

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse

from api.models import (
    QueryRequest, QueryResponse, SourceDocument,
    SearchRequest, SearchResponse, SearchResult,
    DocumentUploadResponse, DocumentInfo,
    SystemStats, HealthResponse, ErrorResponse
)
from api.dependencies import get_rag_system, RAGSingleton, get_system_stats
from src.config import DOCUMENTS_DIR

# ============== Routers ==============

router = APIRouter()
health_router = APIRouter(tags=["Health"])
query_router = APIRouter(prefix="/query", tags=["Query"])
documents_router = APIRouter(prefix="/documents", tags=["Documents"])
search_router = APIRouter(prefix="/search", tags=["Search"])


# ============== Health Endpoints ==============

@health_router.get("/health", response_model=HealthResponse)
async def health_check(rag: RAGSingleton = Depends(get_rag_system)):
    return HealthResponse(
        status="healthy" if rag.is_ready else "initializing",
        version="1.0.0",
        components={
            "rag_chain": rag.is_ready,
            "vector_store": rag.is_ready,
            "llm": rag.is_ready
        }
    )


@health_router.get("/ready")
async def readiness_check(rag: RAGSingleton = Depends(get_rag_system)):
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not ready")
    return {"ready": True}


@health_router.get("/stats", response_model=SystemStats)
async def system_stats(rag: RAGSingleton = Depends(get_rag_system)):
    """Get detailed system statistics"""
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    stats = rag.rag.get_system_stats()
    
    return SystemStats(
        total_documents=stats.get('indexed_documents', 0),
        total_chunks=stats['vector_store']['total_chunks'],
        model_loaded=True,
        embedding_dimension=384,
        memory_usage_mb=rag.get_memory_usage(),
        cpu_percent=rag.get_cpu_percent()
    )


# ============== Query Endpoints ==============

@query_router.post("/", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    rag: RAGSingleton = Depends(get_rag_system)
):
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System initializing, please wait")
    
    start_time = time.time()
    
    try:
        # Run query in thread pool to avoid blocking
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: rag.rag.query(
                request.question,
                top_k=request.top_k,
                return_sources=request.include_sources
            )
        )
        
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Format sources
        sources = []
        if request.include_sources and result.sources:
            sources = [
                SourceDocument(
                    content=s.get('content', '')[:300],
                    document_number=s.get('document', 'Unknown'),
                    similarity=s.get('similarity', 0.0),
                    chunk_type=s.get('type', 'text')
                )
                for s in result.sources
            ]
        
        return QueryResponse(
            question=request.question,
            answer=result.answer,
            sources=sources,
            processing_time_ms=processing_time_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@query_router.post("/stream")
async def query_stream(
    request: QueryRequest,
    rag: RAGSingleton = Depends(get_rag_system)
):
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System initializing")
    
    async def generate():
        try:
            token_gen, sources, context = rag.rag.query_stream(
                request.question,
                top_k=request.top_k
            )
            for token in token_gen:
                yield token
        except Exception as e:
            yield f"\n[Error: {str(e)}]"
    
    return StreamingResponse(generate(), media_type="text/plain")


# ============== Document Endpoints ==============

@documents_router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    rag: RAGSingleton = Depends(get_rag_system)
):
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files supported")
    
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not ready")
    
    # Save file
    file_path = DOCUMENTS_DIR / file.filename
    try:
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    # Index document
    try:
        success, msg = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: rag.rag.index_document(str(file_path))
        )
        
        if success:
            # Extract document number from message
            doc_num = msg.split()[1] if "berhasil" in msg.lower() else file.filename
            chunks = int(msg.split()[-2]) if "chunks" in msg.lower() else 0
            
            return DocumentUploadResponse(
                success=True,
                document_number=doc_num,
                chunks_indexed=chunks,
                message=msg
            )
        else:
            raise HTTPException(status_code=500, detail=msg)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Indexing failed: {str(e)}")


@documents_router.get("/", response_model=List[DocumentInfo])
async def list_documents(rag: RAGSingleton = Depends(get_rag_system)):
    """List all indexed documents"""
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not ready")
    
    docs_info = rag.rag.vector_store.get_all_documents_info()
    
    return [
        DocumentInfo(
            document_number=d['document_number'],
            source_file=d.get('source', 'Unknown'),
            chunk_count=0  # Would need additional query
        )
        for d in docs_info
    ]


@documents_router.delete("/{document_number}")
async def delete_document(
    document_number: str,
    rag: RAGSingleton = Depends(get_rag_system)
):
    """Delete a document from the index"""
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not ready")
    
    deleted = rag.rag.vector_store.delete_document(document_number)
    
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {"deleted": True, "chunks_removed": deleted}


# ============== Search Endpoints ==============

@search_router.post("/", response_model=SearchResponse)
async def vector_search(
    request: SearchRequest,
    rag: RAGSingleton = Depends(get_rag_system)
):
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not ready")
    
    try:
        filter_meta = None
        if request.filter_document:
            filter_meta = {"document_number": request.filter_document}
        
        results = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: rag.rag.vector_store.search(
                request.query,
                top_k=request.top_k,
                filter_metadata=filter_meta
            )
        )
        
        return SearchResponse(
            query=request.query,
            results=[
                SearchResult(
                    chunk_id=r.get('chunk_id', ''),
                    content=r['content'],
                    similarity=r.get('similarity', 0.0),
                    metadata=r.get('metadata', {})
                )
                for r in results
            ],
            count=len(results)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@search_router.get("/site/{site_id}", response_model=SearchResponse)
async def search_by_site_id(
    site_id: str,
    rag: RAGSingleton = Depends(get_rag_system)
):
    """Search by specific Site ID"""
    if not rag.is_ready:
        raise HTTPException(status_code=503, detail="System not ready")
    
    results = rag.rag.vector_store.search_by_site_id(site_id)
    
    return SearchResponse(
        query=f"Site ID: {site_id}",
        results=[
            SearchResult(
                chunk_id=r.get('chunk_id', ''),
                content=r['content'],
                similarity=1.0,
                metadata=r.get('metadata', {})
            )
            for r in results
        ],
        count=len(results)
    )
