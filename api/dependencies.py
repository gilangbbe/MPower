import os
import psutil
from typing import Optional
from functools import lru_cache
import threading

# Global lock for thread-safe initialization
_init_lock = threading.Lock()


class RAGSingleton:
    """
    Singleton wrapper for RAG system.
    Lazy-loads components to minimize startup memory.
    Thread-safe initialization.
    """
    _instance: Optional["RAGSingleton"] = None
    _rag_chain = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            with _init_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def initialize(self) -> None:
        """Initialize RAG components (lazy load)"""
        if self._initialized:
            return
            
        with _init_lock:
            if self._initialized:
                return
                
            # Import here to defer loading
            from src.rag_chain import RAGChain
            self._rag_chain = RAGChain()
            self._initialized = True
    
    @property
    def rag(self):
        """Get RAG chain, initialize if needed"""
        if not self._initialized:
            self.initialize()
        return self._rag_chain
    
    @property
    def is_ready(self) -> bool:
        """Check if system is initialized"""
        return self._initialized
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB"""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    
    def get_cpu_percent(self) -> float:
        """Get CPU usage percentage"""
        return psutil.cpu_percent(interval=0.1)


# Global singleton instance
rag_singleton = RAGSingleton()


@lru_cache(maxsize=1)
def get_rag_system() -> RAGSingleton:
    """
    FastAPI dependency for RAG system.
    Cached to ensure single initialization.
    """
    return rag_singleton


def get_system_stats() -> dict:
    """Get system resource statistics"""
    process = psutil.Process(os.getpid())
    
    return {
        "memory_rss_mb": process.memory_info().rss / 1024 / 1024,
        "memory_vms_mb": process.memory_info().vms / 1024 / 1024,
        "cpu_percent": process.cpu_percent(),
        "threads": process.num_threads(),
        "open_files": len(process.open_files()),
    }
