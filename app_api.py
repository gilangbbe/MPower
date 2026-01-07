import os
import streamlit as st
import requests
from typing import Optional, Dict, Any, List
from datetime import datetime
import time

# ============== Configuration ==============
API_URL = os.getenv("API_URL", "http://localhost:8000")
APP_VERSION = "1.2.4"
COMPANY_NAME = "Tower Bersama Group"
DIVISION_NAME = "Marketing"

# ============== Page Configuration ==============
st.set_page_config(
    page_title=f"MPower | {COMPANY_NAME}",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'mailto:support@tbg.co.id',
        'About': f"MPower v{APP_VERSION}\nPowered by TBG AI"
    }
)

# ============== Custom CSS - Enterprise Design ==============
st.markdown("""
<style>
    /* Global Variables - Professional Palette (Light Mode Default) */
    :root {
        --primary-color: #0F172A;       /* Slate 900 */
        --secondary-color: #334155;     /* Slate 700 */
        --accent-color: #2563EB;        /* Blue 600 */
        --bg-color: #F8FAFC;            /* Slate 50 */
        --surface-color: #FFFFFF;
        --text-primary: #1E293B;        /* Slate 800 */
        --text-secondary: #64748B;      /* Slate 500 */
        --border-color: #E2E8F0;        /* Slate 200 */
        --success-color: #10B981;
        --error-color: #EF4444;
        --warning-color: #F59E0B;
        --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }

    /* Dark Mode Support */
    @media (prefers-color-scheme: dark) {
        :root {
            --primary-color: #F1F5F9;       /* Slate 100 */
            --secondary-color: #CBD5E1;     /* Slate 300 */
            --accent-color: #60A5FA;        /* Blue 400 */
            --bg-color: #0E1117;            /* Streamlit Dark BG */
            --surface-color: #262730;       /* Streamlit Dark Card */
            --text-primary: #FAFAFA;        /* White */
            --text-secondary: #94A3B8;      /* Slate 400 */
            --border-color: #334155;        /* Slate 700 */
            --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.2);
            --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.4);
        }
    }
    
    /* Base Styles */
    .stApp {
        background-color: var(--bg-color);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--text-primary);
    }
    
    /* Clean Header */
    header {
        background: transparent !important;
    }
    
    .app-header {
        background: var(--surface-color);
        border-bottom: 1px solid var(--border-color);
        padding: 1.5rem 2rem;
        margin: -1rem -1rem 2rem -1rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    .logo-text {
        font-size: 1.5rem;
        font-weight: 600;
        color: var(--primary-color);
        letter-spacing: -0.025em;
    }
    
    .sub-logo-text {
        font-size: 0.875rem;
        color: var(--text-secondary);
        font-weight: 400;
        margin-left: 0.75rem;
        padding-left: 0.75rem;
        border-left: 1px solid var(--border-color);
    }

    /* Cards & Containers */
    .card {
        background: var(--surface-color);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        padding: 1.5rem;
        box-shadow: var(--shadow-sm);
        margin-bottom: 1rem;
        transition: all 0.2s ease;
    }
    
    .card:hover {
        box-shadow: var(--shadow-md);
        border-color: var(--secondary-color);
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: var(--primary-color);
        line-height: 1.2;
    }
    
    .metric-label {
        font-size: 0.875rem;
        color: var(--text-secondary);
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 0.25rem;
    }
    
    /* Status Indicators */
    .status-badge {
        display: inline-flex;
        align-items: center;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 500;
        line-height: 1;
    }
    
    .status-healthy {
        background-color: #DCFCE7;
        color: #166534;
    }
    
    .status-error {
        background-color: #FEE2E2;
        color: #991B1B;
    }
    
    /* Chat Interface */
    .chat-message {
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 8px;
        font-size: 0.95rem;
        line-height: 1.6;
    }
    
    .user-message {
        background-color: var(--surface-color);
        border: 1px solid var(--border-color);
        margin-left: 2rem;
    }
    
    .assistant-message {
        background-color: transparent;
        border: 1px solid transparent;
        margin-right: 2rem;
        padding-left: 0;
    }
    
    /* Source Cards within Chat */
    .source-snippet {
        font-size: 0.85rem;
        color: var(--text-secondary);
        background: var(--bg-color);
        padding: 0.75rem;
        border-radius: 6px;
        margin-top: 0.5rem;
        border-left: 3px solid var(--accent-color);
    }
    
    /* Custom Footer */
    .app-footer {
        margin-top: 4rem;
        padding: 2rem 0;
        border-top: 1px solid var(--border-color);
        color: var(--text-secondary);
        font-size: 0.8rem;
        text-align: center;
    }

    /* Remove Streamlit default elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ============== API Client Functions ==============

def check_api_health() -> Dict[str, Any]:
    """Check API health status"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"status": "unhealthy", "error": "Bad response"}
    except requests.exceptions.ConnectionError:
        return {"status": "unreachable", "error": "Connection refused"}
    except requests.exceptions.Timeout:
        return {"status": "timeout", "error": "Request timeout"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

def get_system_stats() -> Optional[Dict[str, Any]]:
    """Get system statistics"""
    try:
        response = requests.get(f"{API_URL}/stats", timeout=10)
        return response.json() if response.status_code == 200 else None
    except:
        return None

def query_documents(question: str, top_k: int = 5) -> Optional[Dict[str, Any]]:
    """Query documents via API"""
    try:
        response = requests.post(
            f"{API_URL}/query/",
            json={"question": question, "top_k": top_k, "include_sources": True},
            timeout=120
        )
        if response.status_code == 200:
            return response.json()
        error_detail = response.json().get('detail', 'Unknown error')
        return {"error": error_detail}
    except requests.exceptions.Timeout:
        return {"error": "Request timeout"}
    except Exception as e:
        return {"error": str(e)}

def upload_document(file) -> Optional[Dict[str, Any]]:
    """Upload document via API"""
    try:
        files = {"file": (file.name, file.getvalue(), "application/pdf")}
        response = requests.post(f"{API_URL}/documents/upload", files=files, timeout=180)
        return response.json() if response.status_code == 200 else {"error": response.json().get('detail', 'Upload failed')}
    except Exception as e:
        return {"error": str(e)}

def list_documents() -> List[Dict]:
    """List all indexed documents"""
    try:
        response = requests.get(f"{API_URL}/documents/", timeout=10)
        return response.json() if response.status_code == 200 else []
    except:
        return []

def delete_document(doc_id: str) -> bool:
    """Delete a document"""
    try:
        response = requests.delete(f"{API_URL}/documents/{doc_id}", timeout=10)
        return response.status_code == 200
    except:
        return False

# ============== UI Components ==============

def render_header():
    """Render professional app header"""
    st.markdown(f"""
    <div class="app-header">
        <div style="display: flex; align-items: baseline;">
            <span class="logo-text">MPower</span>
            <span class="sub-logo-text">Intelligent Document Retrieval System</span>
        </div>
        <div style="font-size: 0.8rem; color: var(--text-secondary);">
            {COMPANY_NAME} • {DIVISION_NAME}
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar():
    """Render sidebar with system status and document management"""
    with st.sidebar:
        st.markdown(f"**{COMPANY_NAME}**", help="Internal Use Only")
        st.write("") # Spacer

        # System Status
        st.markdown("### System Status")
        health = check_api_health()
        
        if health.get("status") == "healthy":
            st.markdown('<div class="status-badge status-healthy">System Online</div>', unsafe_allow_html=True)
            
            # Simple text indicators
            components = health.get("components", {})
            st.caption(f"RAG Engine: {'Active' if components.get('rag_chain') else 'Inactive'}")
            st.caption(f"Vector DB: {'Active' if components.get('vector_store') else 'Inactive'}")
        else:
            st.markdown('<div class="status-badge status-error">System Offline</div>', unsafe_allow_html=True)
            st.error("Cannot connect to API server")
            st.stop()
        
        st.divider()
        
        # System Metrics Small
        stats = get_system_stats()
        if stats:
            st.caption(f"Indexed Documents: {stats.get('total_documents', 0)}")
            st.caption(f"Total Chunks: {stats.get('total_chunks', 0)}")
        
        st.divider()
        
        # Document Upload
        st.markdown("### Upload Documents")
        uploaded_files = st.file_uploader(
            "Select PDF Files",
            type=['pdf'],
            accept_multiple_files=True,
            help="Upload Activation Record (BAA) documents in PDF format"
        )
        
        if uploaded_files: 
            if st.button("Start Processing", type="primary", use_container_width=True):
                progress = st.progress(0)
                status = st.empty()
                
                for i, file in enumerate(uploaded_files):
                    status.text(f"Processing: {file.name}")
                    result = upload_document(file)
                    
                    if result and not result.get("error"):
                        st.balloons() # Maybe keep one subtle animation, or remove? Keeping for feedback but rarely.
                    else:
                        st.error(f"Failed: {file.name}")
                    
                    progress.progress((i + 1) / len(uploaded_files))
                
                status.text("Processing Complete")
                time.sleep(1)
                st.rerun()
        
        st.divider()
        
        # Document List Explorer
        st.markdown("### Document Index")
        docs = list_documents()
        
        if docs:
            for doc in docs:
                doc_num = doc.get('document_number', 'Unknown')
                display_name = doc_num[:20] + "..." if len(doc_num) > 20 else doc_num
                
                with st.expander(display_name):
                    st.caption(f"File: {doc.get('source_file', 'N/A').split('/')[-1]}")
                    if st.button("Delete", key=f"del_{doc_num}", use_container_width=True):
                        if delete_document(doc_num):
                            st.rerun()
        else:
            st.caption("No documents indexed.")

def render_welcome_screen():
    """Render plain welcome screen"""
    st.markdown("""
    <div style="text-align: center; margin: 4rem 0;">
        <h2 style="color: var(--primary-color);">Welcome to MPower</h2>
        <p style="color: var(--text-secondary); max-width: 600px; margin: 0 auto; line-height: 1.6;">
            Mulai bertanya tentang BAA
        </p>
    </div>
    """, unsafe_allow_html=True)

def render_quick_actions() -> Optional[str]:
    """Render simple text buttons for quick questions"""
    st.markdown("##### Quick Queries")
    
    quick_questions = [
        "Tampilkan semua nomor dokumen BAA",
        "Daftar semua ID dan nama site",
        "Apa tanggal aktivasi terbaru?",
        "Total panjang koneksi FO",
        "Daftar vendor/perusahaan yang terlibat",
        "Daftar semua System Key"
    ]
    
    cols = st.columns(3)
    for i, question in enumerate(quick_questions):
        with cols[i % 3]:
            # Using plain streamlit buttons
            if st.button(question, key=f"quick_{i}", use_container_width=True):
                return question
    return None

def render_sources(sources: List[Dict]):
    """Render source citations cleanly"""
    if not sources:
        return
    
    with st.expander(f"Reference Sources ({len(sources)})", expanded=False):
        for source in sources:
            similarity = source.get('similarity', 0)
            doc_num = source.get('document_number', 'Unknown')
            content = source.get('content', '')
            
            st.markdown(f"""
            <div class="source-snippet">
                <div style="display:flex; justify-content:space-between; margin-bottom:0.25rem;">
                    <strong>{doc_num}</strong>
                    <span style="font-size:0.75rem; color:var(--text-secondary);">Match: {similarity:.1%}</span>
                </div>
                {content[:300]}...
            </div>
            """, unsafe_allow_html=True)

def render_chat_interface():
    """Render the main chat interface"""
    
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    
    # Header area for chat
    col1, col2 = st.columns([8, 1])
    with col1:
        st.write("") # Alignment
    with col2:
        if st.button("Clear Chat", type="secondary", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    
    # Welcome if empty
    if not st.session_state.messages:
        render_welcome_screen()
        quick_question = render_quick_actions()
        if quick_question:
            st.session_state.messages.append({
                'role': 'user',
                'content': quick_question,
                'timestamp': datetime.now().isoformat()
            })
            st.rerun()
    
    # Message History
    for message in st.session_state.messages:
        role = message['role']
        content = message['content']
        
        if role == 'user':
            with st.chat_message("user"):  # No avatar arg lets Streamlit use default or None
                st.write(content)
        else:
            with st.chat_message("assistant"):
                st.write(content)
                
                if 'sources' in message and message['sources']:
                    render_sources(message['sources'])
                
                if 'processing_time' in message:
                    st.caption(f"Computed in {message['processing_time']:.2f}s")
    
    # Input Area
    if prompt := st.chat_input("Enter your query here..."):
        # Add user message
        st.session_state.messages.append({
            'role': 'user',
            'content': prompt,
            'timestamp': datetime.now().isoformat()
        })
        st.rerun()
        
    # Process last message if it was user
    if st.session_state.messages and st.session_state.messages[-1]['role'] == 'user':
        last_msg = st.session_state.messages[-1]
        
        # We need to rerun to show the user message first, code above handles display
        # BUT Streamlit execution model means we are here after the rerun.
        # Wait, the logic above:
        # 1. Input -> Append -> Rerun.
        # 2. Rerun -> Display History (including new user msg) -> Hit this block?
        # Actually, standard pattern is:
        # if prompt: append, display user msg, generate response, append response.
        
        # Let's fix the pattern to be standard Streamlit chat
        pass # The loop above handles display. We need to generate response effectively.

    # Correct placement for generation (after history display to push it down)
    if st.session_state.messages and st.session_state.messages[-1]['role'] == 'user':
        with st.chat_message("assistant"):
            with st.spinner("Analyzing documents..."):
                start_time = time.time()
                prompt = st.session_state.messages[-1]['content']
                result = query_documents(prompt)
                elapsed = time.time() - start_time
            
            if result and not result.get("error"):
                answer = result.get('answer', 'No response generated.')
                st.write(answer)
                
                sources = result.get('sources', [])
                render_sources(sources)
                st.caption(f"Response time: {elapsed:.2f}s")
                
                st.session_state.messages.append({
                    'role': 'assistant',
                    'content': answer,
                    'sources': sources,
                    'processing_time': elapsed,
                    'timestamp': datetime.now().isoformat()
                })
            else:
                error_msg = result.get('error', 'Unknown error') if result else 'Connection failed'
                st.error(f"Error: {error_msg}")
                # Don't append error state to history to allow retry? Or append?
                # Let's not append persistent errors to keep chat clean, just show toast/error
                
def render_analytics_tab():
    """Render clean analytics dashboard"""
    st.markdown("### System Analytics")
    
    stats = get_system_stats()
    
    if stats:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="card">
                <div class="metric-value">{stats.get('total_documents', 0)}</div>
                <div class="metric-label">Documents</div>
            </div>
            """, unsafe_allow_html=True)
            
        with col2:
            st.markdown(f"""
            <div class="card">
                <div class="metric-value">{stats.get('total_chunks', 0)}</div>
                <div class="metric-label">Chunks</div>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            st.markdown(f"""
            <div class="card">
                <div class="metric-value">{stats.get('memory_usage_mb', 0):.0f}</div>
                <div class="metric-label">Memory (MB)</div>
            </div>
            """, unsafe_allow_html=True)

        with col4:
            st.markdown(f"""
            <div class="card">
                <div class="metric-value">{stats.get('cpu_percent', 0):.1f}%</div>
                <div class="metric-label">CPU Usage</div>
            </div>
            """, unsafe_allow_html=True)
            
    st.markdown("#### Indexed Document List")
    docs = list_documents()
    
    if docs:
        # Use a clean dataframe or table for professional look
        data = []
        for doc in docs:
            data.append({
                "Document Number": doc.get('document_number', 'N/A'),
                "Source File": doc.get('source_file', 'N/A').split('/')[-1],
                "ID": doc.get('id', '')
            })
        
        if data:
            st.dataframe(data, use_container_width=True, hide_index=True)
            
            # Deletion Management
            with st.expander("Manage Documents"):
                doc_to_delete = st.selectbox("Select document to remove", [d['Document Number'] for d in data])
                if st.button("Delete Selected Document", type="primary"):
                    if delete_document(doc_to_delete):
                        st.success("Document deleted.")
                        time.sleep(1)
                        st.rerun()
    else:
        st.info("No documents found in index.")

def render_help_tab():
    """Render documentation"""
    st.markdown("### User Guide")
    
    st.markdown("""
    #### Getting Started
    1. **Upload**: Use the sidebar to upload PDF Activation Records.
    2. **Process**: Wait for the indexing confirmation.
    3. **Query**: Type your natural language question or select a quick query.
    
    #### Best Practices
    - Ask specific questions regarding Site IDs or specific dates.
    - Mention the context (e.g., "for site X").
    - The system is optimized for Indonesian language queries.
    
    #### Supported Queries
    - Site specifications and locations.
    - Activation dates and project details.
    - Vendor and operator information.
    - Technical specifications (FO length, etc).
    """)
    
    st.divider()
    
    st.caption(f"Support Contact: it-support@tbg.co.id | Ext: 1234")

def render_footer():
    """Render copyright footer"""
    st.markdown(f"""
    <div class="app-footer">
        &copy; 2024 {COMPANY_NAME}. All rights reserved.<br>
        <span style="opacity: 0.7;">MPower v{APP_VERSION} | {DIVISION_NAME}</span>
    </div>
    """, unsafe_allow_html=True)

# ============== Main Application ==============

def main():
    """Main application entry point"""
    
    render_header()
    render_sidebar()
    
    tab_chat, tab_analytics, tab_help = st.tabs([
        "Query Interface",
        "Analytics", 
        "Documentation"
    ])
    
    with tab_chat:
        render_chat_interface()
    
    with tab_analytics:
        render_analytics_tab()
    
    with tab_help:
        render_help_tab()
    
    render_footer()

if __name__ == "__main__":
    main()
