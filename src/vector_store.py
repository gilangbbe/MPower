import os
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from src.document_processor import DocumentChunk, BAADocument, DocumentProcessor
from src.config import (
    EMBEDDING_MODEL_NAME,
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    TOP_K_RETRIEVAL,
    SIMILARITY_THRESHOLD
)


class EmbeddingModel:
    """Handles text embedding using sentence-transformers"""
    
    _instance = None
    _model = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._model is None:
            print(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
            self._model = SentenceTransformer(EMBEDDING_MODEL_NAME)
            print("✓ Embedding model loaded")
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts"""
        embeddings = self._model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()
    
    def embed_single(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        return self.embed([text])[0]


class VectorStore:
    """
    ChromaDB-based vector store for document chunks.
    Provides persistent storage and semantic search capabilities.
    """
    
    def __init__(self, persist_directory: str = CHROMA_PERSIST_DIR):
        """Initialize the vector store with ChromaDB"""
        self.persist_directory = persist_directory
        self.embedding_model = EmbeddingModel()
        
        # Initialize ChromaDB with persistence
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION_NAME,
            metadata={"description": "MPower BAA Documents Collection"}
        )
        
        print(f"✓ Vector store initialized. Documents in collection: {self.collection.count()}")
    
    def add_documents(self, documents: List[BAADocument]) -> int:
        """
        Add multiple BAA documents to the vector store.
        
        Args:
            documents: List of BAADocument objects
            
        Returns:
            Number of chunks added
        """
        all_chunks = []
        for doc in documents:
            all_chunks.extend(doc.chunks)
        
        return self.add_chunks(all_chunks)
    
    def add_chunks(self, chunks: List[DocumentChunk]) -> int:
        """
        Add document chunks to the vector store.
        
        Args:
            chunks: List of DocumentChunk objects
            
        Returns:
            Number of chunks added
        """
        if not chunks:
            return 0
        
        # Prepare data for ChromaDB
        ids = []
        documents = []
        metadatas = []
        
        for chunk in chunks:
            # Skip if already exists
            existing = self.collection.get(ids=[chunk.chunk_id])
            if existing['ids']:
                continue
                
            ids.append(chunk.chunk_id)
            documents.append(chunk.content)
            
            # Clean metadata (ChromaDB doesn't support nested dicts)
            clean_metadata = {}
            for key, value in chunk.metadata.items():
                if isinstance(value, (str, int, float, bool)):
                    clean_metadata[key] = value
                elif isinstance(value, dict):
                    # Flatten dict values
                    for k, v in value.items():
                        if isinstance(v, (str, int, float, bool)):
                            clean_metadata[f"{key}_{k}"] = v
            clean_metadata['chunk_type'] = chunk.chunk_type
            metadatas.append(clean_metadata)
        
        if ids:
            # Generate embeddings
            embeddings = self.embedding_model.embed(documents)
            
            # Add to collection
            self.collection.add(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas
            )
            print(f"✓ Added {len(ids)} chunks to vector store")
        
        return len(ids)
    
    def search(
        self,
        query: str,
        top_k: int = TOP_K_RETRIEVAL,
        filter_metadata: Optional[Dict[str, Any]] = None,
        include_distances: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant document chunks.
        
        Args:
            query: Search query text
            top_k: Number of results to return
            filter_metadata: Optional metadata filter
            include_distances: Include similarity scores
            
        Returns:
            List of matching chunks with metadata
        """
        # Generate query embedding
        query_embedding = self.embedding_model.embed_single(query)
        
        # Build query parameters
        query_params = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"]
        }
        
        if filter_metadata:
            query_params["where"] = filter_metadata
        
        # Execute search
        results = self.collection.query(**query_params)
        
        # Format results
        formatted_results = []
        if results['ids'] and results['ids'][0]:
            for i, chunk_id in enumerate(results['ids'][0]):
                result = {
                    'chunk_id': chunk_id,
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                }
                if include_distances and results['distances']:
                    # ChromaDB returns L2 distance, convert to similarity
                    distance = results['distances'][0][i]
                    similarity = 1 / (1 + distance)  # Convert distance to similarity
                    result['similarity'] = similarity
                    result['distance'] = distance
                
                formatted_results.append(result)
        
        return formatted_results
    
    def search_by_site_id(self, site_id: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """Search for chunks related to a specific Site ID"""
        # First try exact metadata match
        results = self.collection.get(
            where={"site_id": site_id},
            include=["documents", "metadatas"]
        )
        
        if results['ids']:
            return [{
                'chunk_id': results['ids'][i],
                'content': results['documents'][i],
                'metadata': results['metadatas'][i] if results['metadatas'] else {}
            } for i in range(len(results['ids']))]
        
        # Fallback to semantic search
        return self.search(f"Site ID {site_id}", top_k=top_k)
    
    def search_by_systemkey(self, systemkey: str) -> List[Dict[str, Any]]:
        """Search for chunks related to a specific Systemkey"""
        results = self.collection.get(
            where={"systemkey": systemkey},
            include=["documents", "metadatas"]
        )
        
        if results['ids']:
            return [{
                'chunk_id': results['ids'][i],
                'content': results['documents'][i],
                'metadata': results['metadatas'][i] if results['metadatas'] else {}
            } for i in range(len(results['ids']))]
        
        # Fallback to semantic search
        return self.search(f"Systemkey {systemkey}", top_k=5)
    
    def get_all_documents_info(self) -> List[Dict[str, Any]]:
        """Get summary info about all indexed documents"""
        results = self.collection.get(
            where={"chunk_type": "metadata"},
            include=["documents", "metadatas"]
        )
        
        documents_info = []
        for i in range(len(results['ids'])):
            documents_info.append({
                'document_number': results['metadatas'][i].get('document_number', 'Unknown'),
                'source': results['metadatas'][i].get('source', 'Unknown'),
                'content': results['documents'][i]
            })
        
        return documents_info
    
    def delete_document(self, document_number: str) -> int:
        """Delete all chunks from a specific document"""
        results = self.collection.get(
            where={"document_number": document_number}
        )
        
        if results['ids']:
            self.collection.delete(ids=results['ids'])
            return len(results['ids'])
        return 0
    
    def clear_all(self) -> None:
        """Clear all documents from the vector store"""
        # Delete and recreate collection
        self.client.delete_collection(CHROMA_COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION_NAME,
            metadata={"description": "MPower BAA Documents Collection"}
        )
        print("✓ Vector store cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        return {
            'total_chunks': self.collection.count(),
            'collection_name': CHROMA_COLLECTION_NAME,
            'persist_directory': self.persist_directory
        }


class DocumentIndexer:
    """
    High-level interface for indexing documents into the vector store.
    Combines document processing and vector storage.
    """
    
    def __init__(self):
        self.processor = DocumentProcessor()
        self.vector_store = VectorStore()
    
    def index_pdf(self, file_path: str) -> Tuple[BAADocument, int]:
        """
        Process and index a single PDF document.
        
        Returns:
            Tuple of (BAADocument, number of chunks indexed)
        """
        document = self.processor.process_pdf(file_path)
        chunks_added = self.vector_store.add_documents([document])
        return document, chunks_added
    
    def index_directory(self, directory_path: str) -> Tuple[int, int]:
        """
        Index all PDF files in a directory.
        
        Returns:
            Tuple of (documents processed, total chunks indexed)
        """
        pdf_files = list(Path(directory_path).glob("*.pdf"))
        total_chunks = 0
        
        for pdf_file in pdf_files:
            try:
                _, chunks = self.index_pdf(str(pdf_file))
                total_chunks += chunks
            except Exception as e:
                print(f"Error indexing {pdf_file}: {e}")
        
        return len(pdf_files), total_chunks
    
    def search(self, query: str, top_k: int = TOP_K_RETRIEVAL) -> List[Dict[str, Any]]:
        """Search indexed documents"""
        return self.vector_store.search(query, top_k)


if __name__ == "__main__":
    # Test the vector store
    print("\n=== Testing Vector Store ===\n")
    
    indexer = DocumentIndexer()
    
    # Index sample documents
    print("Indexing sample documents...")
    from pathlib import Path
    sample_docs = list(Path("misc").glob("*.pdf"))
    
    for doc_path in sample_docs:
        doc, chunks = indexer.index_pdf(str(doc_path))
        print(f"  Indexed {doc.document_number}: {chunks} chunks")
    
    # Test search
    print("\n=== Testing Search ===\n")
    
    test_queries = [
        "Site ID 08KSADAWD",
        "Kapan tanggal aktivasi untuk TANAHABANG?",
        "Berapa total FO connection meter?",
        "Systemkey 23NDSDAWDASD"
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        results = indexer.search(query, top_k=2)
        for r in results:
            print(f"  [{r.get('similarity', 0):.3f}] {r['content'][:100]}...")
    
    print(f"\n\nVector Store Stats: {indexer.vector_store.get_stats()}")
