from typing import List, Dict, Any, Optional, Tuple, Generator
from dataclasses import dataclass
from datetime import datetime

from src.vector_store import VectorStore, DocumentIndexer
from src.llm_interface import LlamaInterface, StreamingResponse
from src.config import TOP_K_RETRIEVAL, SIMILARITY_THRESHOLD


@dataclass
class QueryResult:
    """Represents a complete query result with context and answer"""
    question: str
    answer: str
    sources: List[Dict[str, Any]]
    context_used: str
    processing_time: float
    timestamp: str


class RAGChain:
    """
    Retrieval-Augmented Generation chain for document Q&A.
    Combines semantic search with LLM generation.
    """
    
    def __init__(self):
        """Initialize RAG chain with vector store and LLM"""
        print("\n=== Initializing MPower RAG System ===\n")
        
        self.vector_store = VectorStore()
        self.llm = LlamaInterface()
        self.indexer = DocumentIndexer()
        
        print("\n✓ RAG system ready!\n")
    
    def retrieve(
        self,
        query: str,
        top_k: int = TOP_K_RETRIEVAL,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant document chunks for a query.
        
        Args:
            query: Search query
            top_k: Number of results to retrieve
            filter_metadata: Optional metadata filters
            
        Returns:
            List of relevant chunks with scores
        """
        results = self.vector_store.search(
            query=query,
            top_k=top_k,
            filter_metadata=filter_metadata
        )
        
        # Filter by similarity threshold
        filtered_results = [
            r for r in results
            if r.get('similarity', 0) >= SIMILARITY_THRESHOLD
        ]
        
        return filtered_results
    
    def _build_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved chunks"""
        if not chunks:
            return "Tidak ada informasi relevan yang ditemukan dalam dokumen."
        
        context_parts = []
        seen_content = set()
        
        for chunk in chunks:
            content = chunk['content']
            
            # Avoid duplicate content
            content_hash = hash(content[:100])
            if content_hash in seen_content:
                continue
            seen_content.add(content_hash)
            
            # Add source info
            metadata = chunk.get('metadata', {})
            doc_num = metadata.get('document_number', 'Unknown')
            chunk_type = metadata.get('chunk_type', 'text')
            
            formatted = f"[Sumber: {doc_num}]\n{content}"
            context_parts.append(formatted)
        
        return "\n\n---\n\n".join(context_parts)
    
    def query(
        self,
        question: str,
        top_k: int = TOP_K_RETRIEVAL,
        return_sources: bool = True
    ) -> QueryResult:
        """
        Process a question and generate an answer.
        
        Args:
            question: User's question
            top_k: Number of documents to retrieve
            return_sources: Whether to include source documents
            
        Returns:
            QueryResult with answer and metadata
        """
        start_time = datetime.now()
        
        # Step 1: Retrieve relevant chunks
        chunks = self.retrieve(question, top_k=top_k)
        
        # Step 2: Build context from chunks
        context = self._build_context(chunks)
        
        # Step 3: Generate answer with LLM
        answer = self.llm.answer_question(question, context)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Build sources list
        sources = []
        if return_sources:
            for chunk in chunks:
                sources.append({
                    'content': chunk['content'][:200] + "..." if len(chunk['content']) > 200 else chunk['content'],
                    'similarity': chunk.get('similarity', 0),
                    'document': chunk.get('metadata', {}).get('document_number', 'Unknown'),
                    'type': chunk.get('metadata', {}).get('chunk_type', 'unknown')
                })
        
        return QueryResult(
            question=question,
            answer=answer,
            sources=sources,
            context_used=context,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat()
        )
    
    def query_stream(
        self,
        question: str,
        top_k: int = TOP_K_RETRIEVAL
    ) -> Tuple[Generator[str, None, None], List[Dict[str, Any]], str]:
        """
        Process a question with streaming response.
        
        Returns:
            Tuple of (token generator, sources, context)
        """
        # Retrieve relevant chunks
        chunks = self.retrieve(question, top_k=top_k)
        
        # Build context
        context = self._build_context(chunks)
        
        # Create streaming response
        streamer = StreamingResponse(self.llm)
        
        # Build sources
        sources = [
            {
                'content': chunk['content'][:200] + "...",
                'similarity': chunk.get('similarity', 0),
                'document': chunk.get('metadata', {}).get('document_number', 'Unknown')
            }
            for chunk in chunks
        ]
        
        return streamer.stream_answer(question, context), sources, context
    
    def query_with_site_id(self, site_id: str, question: str) -> QueryResult:
        """
        Query specifically about a site ID.
        Combines direct lookup with semantic search.
        """
        # Get site-specific data first
        site_chunks = self.vector_store.search_by_site_id(site_id)
        
        # Also do semantic search for related info
        semantic_chunks = self.retrieve(f"{site_id} {question}", top_k=3)
        
        # Combine results, prioritizing direct matches
        all_chunks = site_chunks + [
            c for c in semantic_chunks
            if c['chunk_id'] not in [sc.get('chunk_id') for sc in site_chunks]
        ]
        
        context = self._build_context(all_chunks[:TOP_K_RETRIEVAL])
        
        start_time = datetime.now()
        answer = self.llm.answer_question(question, context)
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return QueryResult(
            question=question,
            answer=answer,
            sources=[{'content': c['content'][:200], 'document': c.get('metadata', {}).get('document_number', '')} for c in all_chunks[:3]],
            context_used=context,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat()
        )
    
    def get_document_summary(self, document_number: str) -> str:
        """Generate a summary for a specific document"""
        # Get all chunks from the document
        chunks = self.vector_store.search(
            query=f"dokumen {document_number}",
            top_k=10,
            filter_metadata={"document_number": document_number}
        )
        
        if not chunks:
            return f"Dokumen dengan nomor {document_number} tidak ditemukan."
        
        context = self._build_context(chunks)
        
        summary_question = """Buatkan ringkasan dokumen BAA ini mencakup:
1. Informasi umum dokumen (nomor, perusahaan, Ring ID)
2. Jumlah total site/link yang terdaftar
3. Rentang tanggal aktivasi
4. Total panjang FO connection (jika ada)"""
        
        return self.llm.answer_question(summary_question, context)
    
    def index_document(self, file_path: str) -> Tuple[bool, str]:
        """
        Index a new document into the system.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            doc, chunks_added = self.indexer.index_pdf(file_path)
            return True, f"Dokumen {doc.document_number} berhasil diindeks dengan {chunks_added} chunks."
        except Exception as e:
            return False, f"Gagal mengindeks dokumen: {str(e)}"
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        vs_stats = self.vector_store.get_stats()
        llm_info = self.llm.get_model_info()
        
        return {
            'vector_store': vs_stats,
            'llm': llm_info,
            'indexed_documents': len(self.vector_store.get_all_documents_info())
        }


class ConversationManager:
    """
    Manages multi-turn conversations with context memory.
    """
    
    def __init__(self, rag_chain: RAGChain, max_history: int = 5):
        self.rag = rag_chain
        self.max_history = max_history
        self.conversation_history: List[Dict[str, str]] = []
        self.current_context: str = ""
    
    def chat(self, user_message: str) -> str:
        """
        Process a chat message with conversation context.
        
        Args:
            user_message: User's message
            
        Returns:
            Assistant's response
        """
        # Add user message to history
        self.conversation_history.append({
            'role': 'user',
            'content': user_message
        })
        
        # Retrieve relevant context based on current message
        chunks = self.rag.retrieve(user_message, top_k=TOP_K_RETRIEVAL)
        self.current_context = self.rag._build_context(chunks)
        
        # Generate response with conversation history
        response = self.rag.llm.chat(
            messages=self.conversation_history[-self.max_history * 2:],  # Last N exchanges
            context=self.current_context
        )
        
        # Add assistant response to history
        self.conversation_history.append({
            'role': 'assistant',
            'content': response
        })
        
        # Trim history if too long
        if len(self.conversation_history) > self.max_history * 2:
            self.conversation_history = self.conversation_history[-self.max_history * 2:]
        
        return response
    
    def reset(self) -> None:
        """Reset conversation history"""
        self.conversation_history = []
        self.current_context = ""
    
    def get_history(self) -> List[Dict[str, str]]:
        """Get conversation history"""
        return self.conversation_history.copy()


if __name__ == "__main__":
    # Test RAG chain
    print("\n=== Testing RAG Chain ===\n")
    
    rag = RAGChain()
    
    # Check if we have indexed documents
    stats = rag.get_system_stats()
    print(f"System stats: {stats}")
    
    if stats['vector_store']['total_chunks'] == 0:
        print("\nNo documents indexed. Indexing sample documents...")
        from pathlib import Path
        for pdf_file in Path("misc").glob("*.pdf"):
            success, msg = rag.index_document(str(pdf_file))
            print(f"  {msg}")
    
    # Test queries
    test_queries = [
        "Apa nomor dokumen BAA yang ada?",
        "Sebutkan semua site name yang ada dalam dokumen!",
        "Berapa total panjang FO connection dalam meter?",
        "Kapan tanggal penandatanganan BAA?"
    ]
    
    print("\n=== Testing Queries ===\n")
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Q: {query}")
        result = rag.query(query)
        print(f"\nA: {result.answer}")
        print(f"\nProcessing time: {result.processing_time:.2f}s")
        print(f"Sources: {len(result.sources)}")
