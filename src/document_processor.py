import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
import pdfplumber
from datetime import datetime


@dataclass
class DocumentChunk:
    """Represents a chunk of document content"""
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    chunk_id: str = ""
    chunk_type: str = "text"  # text, table, header


@dataclass  
class TableData:
    """Represents extracted table data"""
    headers: List[str]
    rows: List[List[str]]
    page_number: int
    table_index: int


@dataclass
class BAADocument:
    """Represents a parsed BAA (Berita Acara Aktivasi) document"""
    file_path: str
    document_number: str = ""
    signing_date: str = ""
    supplier_info: Dict[str, str] = field(default_factory=dict)
    client_info: Dict[str, str] = field(default_factory=dict)
    company: str = ""
    ring_id: str = ""
    tables: List[TableData] = field(default_factory=list)
    full_text: str = ""
    chunks: List[DocumentChunk] = field(default_factory=list)


class DocumentProcessor:
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
    def process_pdf(self, file_path: str) -> BAADocument:
        """
        Process a PDF document and extract all relevant information.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            BAADocument object with extracted content
        """
        doc = BAADocument(file_path=file_path)
        
        with pdfplumber.open(file_path) as pdf:
            all_text = []
            all_tables = []
            
            for page_num, page in enumerate(pdf.pages, 1):
                # Extract text
                text = page.extract_text() or ""
                all_text.append(text)
                
                # Extract tables
                tables = page.extract_tables()
                for table_idx, table in enumerate(tables):
                    if table and len(table) > 1:
                        table_data = self._process_table(table, page_num, table_idx)
                        if table_data:
                            all_tables.append(table_data)
            
            doc.full_text = "\n\n".join(all_text)
            doc.tables = all_tables
            
            # Extract metadata from document
            self._extract_baa_metadata(doc)
            
            # Create chunks for RAG
            doc.chunks = self._create_chunks(doc)
            
        return doc
    
    def _process_table(self, table: List[List], page_num: int, table_idx: int) -> Optional[TableData]:
        """Process a raw table into structured TableData"""
        if not table or len(table) < 2:
            return None
            
        # Clean headers
        headers = []
        for cell in table[0]:
            if cell:
                # Clean up header text
                clean_header = str(cell).replace('\n', ' ').strip()
                headers.append(clean_header)
            else:
                headers.append("")
        
        # Process rows
        rows = []
        for row in table[1:]:
            cleaned_row = []
            for cell in row:
                if cell is not None:
                    clean_cell = str(cell).replace('\n', ' ').strip()
                    cleaned_row.append(clean_cell)
                else:
                    cleaned_row.append("")
            rows.append(cleaned_row)
        
        return TableData(
            headers=headers,
            rows=rows,
            page_number=page_num,
            table_index=table_idx
        )
    
    def _extract_baa_metadata(self, doc: BAADocument) -> None:
        """Extract BAA-specific metadata from document text"""
        text = doc.full_text
        
        # Extract document number
        nomor_match = re.search(r'NOMOR[:\s]+([A-Z0-9\-/]+)', text, re.IGNORECASE)
        if nomor_match:
            doc.document_number = nomor_match.group(1)
        
        # Extract Ring ID
        ring_id_match = re.search(r'Ring ID[:\s]+([A-Z0-9\-]+)', text, re.IGNORECASE)
        if ring_id_match:
            doc.ring_id = ring_id_match.group(1)
            
        # Extract Company/Perusahaan
        company_match = re.search(r'Perusahaan[:\s]+([^\n]+)', text, re.IGNORECASE)
        if company_match:
            doc.company = company_match.group(1).strip()
            
        # Extract supplier info
        supplier_match = re.search(
            r'(?:1\.\s*)?Nama\s*/\s*NIK\s*:\s*([^/\n]+)/\s*(\d+).*?Jabatan\s*:\s*([^\n]+).*?Lokasi Kerja\s*:\s*([^\n]+)',
            text, re.IGNORECASE | re.DOTALL
        )
        if supplier_match:
            doc.supplier_info = {
                'nama': supplier_match.group(1).strip(),
                'nik': supplier_match.group(2).strip(),
                'jabatan': supplier_match.group(3).strip(),
                'lokasi': supplier_match.group(4).strip()
            }
    
    def _create_chunks(self, doc: BAADocument) -> List[DocumentChunk]:
        """Create document chunks for RAG indexing"""
        chunks = []
        
        # Create metadata chunk (always include for context)
        metadata_content = self._create_metadata_chunk_content(doc)
        if metadata_content:
            chunks.append(DocumentChunk(
                content=metadata_content,
                metadata={
                    'source': doc.file_path,
                    'document_number': doc.document_number,
                    'chunk_type': 'metadata'
                },
                chunk_id=f"{doc.document_number}_metadata",
                chunk_type="metadata"
            ))
        
        # Create table chunks - each row as searchable content
        for table in doc.tables:
            table_chunks = self._create_table_chunks(doc, table)
            chunks.extend(table_chunks)
        
        # Create text chunks for narrative content
        text_chunks = self._create_text_chunks(doc)
        chunks.extend(text_chunks)
        
        return chunks
    
    def _create_metadata_chunk_content(self, doc: BAADocument) -> str:
        """Create a summary metadata chunk"""
        lines = [
            f"Dokumen: Berita Acara Aktivasi",
            f"Nomor Dokumen: {doc.document_number}",
            f"Perusahaan: {doc.company}",
            f"Ring ID: {doc.ring_id}",
        ]
        
        if doc.supplier_info:
            lines.append(f"Supplier: {doc.supplier_info.get('nama', 'N/A')} ({doc.supplier_info.get('jabatan', 'N/A')})")
            lines.append(f"Lokasi Supplier: {doc.supplier_info.get('lokasi', 'N/A')}")
            
        return "\n".join(lines)
    
    def _create_table_chunks(self, doc: BAADocument, table: TableData) -> List[DocumentChunk]:
        """Create searchable chunks from table data"""
        chunks = []
        
        # Create a chunk for each row with headers as context
        for row_idx, row in enumerate(table.rows):
            if not any(row):  # Skip empty rows
                continue
                
            # Create readable format: "Header1: Value1, Header2: Value2, ..."
            row_content_parts = []
            row_data = {}
            
            for header, value in zip(table.headers, row):
                if header and value:
                    row_content_parts.append(f"{header}: {value}")
                    row_data[header] = value
            
            if row_content_parts:
                content = f"[Data Site/Link]\n" + "\n".join(row_content_parts)
                
                # Extract key identifiers for metadata
                systemkey = row_data.get('Systemkey', '')
                site_id = row_data.get('Origin Site ID', '')
                site_name = row_data.get('Origin Site Name', '')
                
                chunks.append(DocumentChunk(
                    content=content,
                    metadata={
                        'source': doc.file_path,
                        'document_number': doc.document_number,
                        'chunk_type': 'table_row',
                        'page': table.page_number,
                        'systemkey': systemkey,
                        'site_id': site_id,
                        'site_name': site_name,
                        'row_data': row_data
                    },
                    chunk_id=f"{doc.document_number}_table{table.table_index}_row{row_idx}",
                    chunk_type="table"
                ))
        
        return chunks
    
    def _create_text_chunks(self, doc: BAADocument) -> List[DocumentChunk]:
        """Create overlapping text chunks from narrative content"""
        chunks = []
        text = doc.full_text
        
        # Split into sentences/paragraphs first
        paragraphs = text.split('\n\n')
        current_chunk = ""
        chunk_idx = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            if len(current_chunk) + len(para) <= self.chunk_size:
                current_chunk += para + "\n"
            else:
                if current_chunk:
                    chunks.append(DocumentChunk(
                        content=current_chunk.strip(),
                        metadata={
                            'source': doc.file_path,
                            'document_number': doc.document_number,
                            'chunk_type': 'text'
                        },
                        chunk_id=f"{doc.document_number}_text_{chunk_idx}",
                        chunk_type="text"
                    ))
                    chunk_idx += 1
                    
                    # Keep overlap
                    overlap_text = current_chunk[-self.chunk_overlap:] if len(current_chunk) > self.chunk_overlap else current_chunk
                    current_chunk = overlap_text + para + "\n"
                else:
                    current_chunk = para + "\n"
        
        # Add remaining content
        if current_chunk.strip():
            chunks.append(DocumentChunk(
                content=current_chunk.strip(),
                metadata={
                    'source': doc.file_path,
                    'document_number': doc.document_number,
                    'chunk_type': 'text'
                },
                chunk_id=f"{doc.document_number}_text_{chunk_idx}",
                chunk_type="text"
            ))
        
        return chunks
    
    def process_multiple_pdfs(self, file_paths: List[str]) -> List[BAADocument]:
        """Process multiple PDF files"""
        documents = []
        for path in file_paths:
            try:
                doc = self.process_pdf(path)
                documents.append(doc)
                print(f"✓ Processed: {Path(path).name}")
            except Exception as e:
                print(f"✗ Error processing {path}: {e}")
        return documents


# Utility function for quick testing
def preview_document(file_path: str) -> None:
    """Preview document structure for debugging"""
    processor = DocumentProcessor()
    doc = processor.process_pdf(file_path)
    
    print(f"\n{'='*60}")
    print(f"Document: {doc.document_number}")
    print(f"Company: {doc.company}")
    print(f"Ring ID: {doc.ring_id}")
    print(f"Supplier: {doc.supplier_info}")
    print(f"\nTables found: {len(doc.tables)}")
    
    for table in doc.tables:
        print(f"\n  Table on page {table.page_number}:")
        print(f"  Headers: {table.headers}")
        print(f"  Rows: {len(table.rows)}")
    
    print(f"\nChunks created: {len(doc.chunks)}")
    for chunk in doc.chunks[:3]:
        print(f"\n  [{chunk.chunk_type}] {chunk.chunk_id}")
        print(f"  Content: {chunk.content[:200]}...")


if __name__ == "__main__":
    # Test with sample document
    import sys
    if len(sys.argv) > 1:
        preview_document(sys.argv[1])
    else:
        preview_document("misc/BAA_Example.pdf")
