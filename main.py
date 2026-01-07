#!/usr/bin/env python3
"""
MPower
Main Entry Point

Usage:
    python main.py              # Run Streamlit web app
    python main.py --cli        # Run CLI mode
    python main.py --index      # Index documents from misc folder
    python main.py --test       # Run system tests
"""
import argparse
import sys
from pathlib import Path

# Ensure src is in path
sys.path.insert(0, str(Path(__file__).parent.absolute()))


def run_web_app():
    """Launch the Streamlit web application"""
    import subprocess
    subprocess.run([
        sys.executable, "-m", "streamlit", "run", "app_api.py",
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false"
    ])


def run_cli():
    """Run interactive CLI mode"""
    print("\n" + "="*60)
    print("    MPower - Intelligent Document Q&A System")
    print("    CLI Mode")
    print("="*60 + "\n")
    
    from src.rag_chain import RAGChain
    
    rag = RAGChain()
    
    # Check if documents are indexed
    stats = rag.get_system_stats()
    print(f"\n📊 Statistik Sistem:")
    print(f"   - Total chunks: {stats['vector_store']['total_chunks']}")
    print(f"   - Dokumen terindeks: {stats.get('indexed_documents', 0)}")
    
    if stats['vector_store']['total_chunks'] == 0:
        print("\n⚠️  Belum ada dokumen yang diindeks!")
        print("   Jalankan: python main.py --index")
        response = input("\n   Ingin mengindeks dokumen sample sekarang? (y/n): ")
        if response.lower() == 'y':
            index_documents()
            # Refresh stats
            stats = rag.get_system_stats()
    
    print("\n" + "-"*60)
    print("Ketik pertanyaan Anda (atau 'quit' untuk keluar)")
    print("-"*60 + "\n")
    
    while True:
        try:
            question = input("\n🤔 Pertanyaan: ").strip()
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Terima kasih telah menggunakan MPower!\n")
                break
            
            if not question:
                continue
            
            print("\n⏳ Memproses...")
            result = rag.query(question)
            
            print(f"\n💡 Jawaban:")
            print("-"*40)
            print(result.answer)
            print("-"*40)
            print(f"\n⏱️  Waktu: {result.processing_time:.2f}s | 📚 Sumber: {len(result.sources)}")
            
            # Show sources option
            if result.sources:
                show_sources = input("\nTampilkan sumber? (y/n): ").strip().lower()
                if show_sources == 'y':
                    print("\n📚 Sumber Informasi:")
                    for i, source in enumerate(result.sources, 1):
                        print(f"\n  [{i}] {source.get('document', 'Unknown')} "
                              f"(similarity: {source.get('similarity', 0):.2%})")
                        print(f"      {source.get('content', '')[:100]}...")
                        
        except KeyboardInterrupt:
            print("\n\n👋 Terima kasih!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


def index_documents():
    """Index all documents from misc folder"""
    print("\n📁 Mengindeks dokumen dari folder misc/...")
    
    from src.rag_chain import RAGChain
    
    rag = RAGChain()
    
    misc_path = Path("misc")
    if not misc_path.exists():
        print("❌ Folder misc/ tidak ditemukan!")
        return
    
    pdf_files = list(misc_path.glob("*.pdf"))
    
    if not pdf_files:
        print("❌ Tidak ada file PDF di folder misc/")
        return
    
    print(f"\n📄 Ditemukan {len(pdf_files)} file PDF:")
    
    for pdf_file in pdf_files:
        print(f"\n   Processing: {pdf_file.name}")
        success, msg = rag.index_document(str(pdf_file))
        if success:
            print(f"   ✅ {msg}")
        else:
            print(f"   ❌ {msg}")
    
    stats = rag.get_system_stats()
    print(f"\n📊 Setelah indexing:")
    print(f"   - Total chunks: {stats['vector_store']['total_chunks']}")
    print(f"   - Dokumen terindeks: {stats.get('indexed_documents', 0)}")


def run_tests():
    """Run system tests"""
    print("\n🧪 Running MPower System Tests...\n")
    
    # Test 1: Document Processor
    print("1️⃣  Testing Document Processor...")
    try:
        from src.document_processor import DocumentProcessor, preview_document
        processor = DocumentProcessor()
        
        test_pdf = Path("misc/BAA_Example.pdf")
        if test_pdf.exists():
            doc = processor.process_pdf(str(test_pdf))
            print(f"   ✅ Processed: {doc.document_number}")
            print(f"      - Tables: {len(doc.tables)}")
            print(f"      - Chunks: {len(doc.chunks)}")
        else:
            print("   ⚠️  No test PDF found")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 2: Embedding Model
    print("\n2️⃣  Testing Embedding Model...")
    try:
        from src.vector_store import EmbeddingModel
        embed = EmbeddingModel()
        
        test_texts = ["Ini adalah test", "Berita Acara Aktivasi"]
        embeddings = embed.embed(test_texts)
        print(f"   ✅ Embedding dimension: {len(embeddings[0])}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 3: Vector Store
    print("\n3️⃣  Testing Vector Store...")
    try:
        from src.vector_store import VectorStore
        vs = VectorStore()
        stats = vs.get_stats()
        print(f"   ✅ Collection: {stats['collection_name']}")
        print(f"      - Chunks: {stats['total_chunks']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 4: LLM Interface
    print("\n4️⃣  Testing LLM Interface...")
    try:
        from src.llm_interface import LlamaInterface
        llm = LlamaInterface()
        info = llm.get_model_info()
        print(f"   ✅ Model loaded: {Path(info['model_path']).name}")
        print(f"      - Context: {info['context_length']}")
        
        # Quick inference test
        print("   ⏳ Testing inference...")
        response = llm.answer_question(
            "Apa itu BAA?",
            "BAA adalah Berita Acara Aktivasi, dokumen yang digunakan untuk mencatat proses aktivasi link telekomunikasi."
        )
        print(f"   ✅ Inference works: {response[:50]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 5: RAG Chain
    print("\n5️⃣  Testing RAG Chain...")
    try:
        from src.rag_chain import RAGChain
        rag = RAGChain()
        stats = rag.get_system_stats()
        print(f"   ✅ RAG chain initialized")
        print(f"      - Indexed: {stats['indexed_documents']} docs")
        
        if stats['vector_store']['total_chunks'] > 0:
            print("   ⏳ Testing query...")
            result = rag.query("Sebutkan Site ID yang ada")
            print(f"   ✅ Query works ({result.processing_time:.2f}s)")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "="*50)
    print("🎉 Tests completed!")
    print("="*50 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="MPower - Intelligent Document Q&A System"
    )
    parser.add_argument(
        '--cli', action='store_true',
        help='Run in CLI mode'
    )
    parser.add_argument(
        '--index', action='store_true',
        help='Index documents from misc folder'
    )
    parser.add_argument(
        '--test', action='store_true',
        help='Run system tests'
    )
    parser.add_argument(
        '--web', action='store_true',
        help='Run web application (default)'
    )
    
    args = parser.parse_args()
    
    if args.cli:
        run_cli()
    elif args.index:
        index_documents()
    elif args.test:
        run_tests()
    else:
        run_web_app()


if __name__ == "__main__":
    main()
