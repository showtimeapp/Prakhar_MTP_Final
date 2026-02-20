# """
# Streamlit Frontend - MTP V2 COMPLETE WORKFLOW
# Full pipeline with all 8 steps as specified
# """

# import streamlit as st
# import sys
# import os
# from pathlib import Path
# import json
# import pandas as pd
# from datetime import datetime
# import logging

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# # Add src to path
# sys.path.append(str(Path(__file__).parent.parent))

# from preprocessing.pdf_to_text import PDFExtractor
# from preprocessing.chunk_text import TextChunker
# from embeddings.create_embeddings import EmbeddingManager
# from detection.vagueness_detector import VaguenessDetector
# from rag.retriever import RAGRetriever, ISCodeDocumentStore, TenderDocumentStore
# from rag.rag_validator import RAGValidator

# # Page config
# st.set_page_config(
#     page_title="MTP v2 - Vagueness Detection",
#     page_icon="📄",
#     layout="wide"
# )

# # Custom CSS
# st.markdown("""
# <style>
#     .vague-box {
#         background-color: #ffebee;
#         padding: 15px;
#         border-left: 4px solid #f44336;
#         margin: 10px 0;
#         border-radius: 5px;
#     }
#     .clear-box {
#         background-color: #e8f5e9;
#         padding: 15px;
#         border-left: 4px solid #4caf50;
#         margin: 10px 0;
#         border-radius: 5px;
#     }
#     .step-header {
#         background-color: #e3f2fd;
#         padding: 10px;
#         border-radius: 5px;
#         font-weight: bold;
#         margin: 10px 0;
#     }
# </style>
# """, unsafe_allow_html=True)


# def initialize_session_state():
#     """Initialize session state variables"""
#     defaults = {
#         'embedding_manager': None,
#         'detector': None,
#         'retriever': None,
#         'rag_validator': None,
#         'is_code_store': None,
#         'tender_store': None,
#         'is_codes_loaded': False,
#         'tender_docs_loaded': False,
#         'detection_results': [],
#         'validation_results': None,
#         'api_key_entered': False
#     }
    
#     for key, value in defaults.items():
#         if key not in st.session_state:
#             st.session_state[key] = value


# def setup_sidebar():
#     """Setup sidebar configuration"""
#     st.sidebar.title("⚙️ Configuration")
    
#     # API Key
#     api_key = st.sidebar.text_input(
#         "Groq API Key",
#         type="password",
#         help="Get your key from https://console.groq.com/keys (60 RPM - no frequent limits!)"
#     )
    
#     if api_key:
#         st.session_state.api_key_entered = True
    
#     # Model selection
#     model = st.sidebar.selectbox(
#         "Kimi Model (via Groq)",
#         [
#             "moonshotai/kimi-k2-instruct",
#             "llama-3.3-70b-versatile",
#             "mixtral-8x7b-32768"
#         ],
#         index=0,
#         help="Kimi K2 recommended: 60 RPM, much better than Gemini limits!"
#     )
    
#     # Combined threshold
#     st.sidebar.subheader("Detection Parameters")
#     threshold = st.sidebar.slider(
#         "Combined Vagueness Threshold",
#         0.0, 1.0, 0.5, 0.05,
#         help="Threshold for flagging chunks (rule + Kimi combined)"
#     )
    
#     # Chunking parameters
#     st.sidebar.subheader("Chunking Parameters")
#     chunk_size = st.sidebar.slider("Chunk Size", 300, 1000, 500, 50)
#     overlap = st.sidebar.slider("Overlap", 50, 200, 100, 25)
    
#     return api_key, model, threshold, chunk_size, overlap


# def initialize_components(api_key, model, threshold):
#     """Initialize all system components"""
#     if not api_key:
#         st.error("⚠️ Please enter Groq API key in sidebar")
#         return False
    
#     try:
#         with st.spinner("Initializing components..."):
#             # Embedding manager
#             if st.session_state.embedding_manager is None:
#                 st.session_state.embedding_manager = EmbeddingManager()
            
#             # Detector
#             if st.session_state.detector is None:
#                 st.session_state.detector = VaguenessDetector(
#                     api_key, model, combined_threshold=threshold
#                 )
            
#             # Retriever
#             if st.session_state.retriever is None:
#                 st.session_state.retriever = RAGRetriever(st.session_state.embedding_manager)
            
#             # RAG Validator
#             if st.session_state.rag_validator is None:
#                 st.session_state.rag_validator = RAGValidator(
#                     api_key, st.session_state.retriever, model
#                 )
            
#             # Document stores
#             if st.session_state.is_code_store is None:
#                 st.session_state.is_code_store = ISCodeDocumentStore(st.session_state.embedding_manager)
            
#             if st.session_state.tender_store is None:
#                 st.session_state.tender_store = TenderDocumentStore(st.session_state.embedding_manager)
        
#         return True
#     except Exception as e:
#         st.error(f"Error initializing: {str(e)}")
#         return False


# def step1_upload_is_codes():
#     """STEP 1: Upload IS Codes and create embeddings"""
#     st.header("📚 Step 1: Upload IS Codes")
    
#     st.info("""
#     Upload IS Code PDFs once. Embeddings are stored persistently and reused for all analyses.
#     """)
    
#     # Check if already loaded
#     if st.session_state.is_code_store:
#         if st.session_state.is_code_store.check_embeddings_exist():
#             st.success("✅ IS Code embeddings already exist!")
            
#             col1, col2 = st.columns(2)
#             with col1:
#                 if st.button("Use Existing Embeddings"):
#                     st.session_state.is_codes_loaded = True
#                     st.success("Using existing IS Code embeddings")
#             with col2:
#                 if st.button("Re-upload & Replace"):
#                     st.session_state.is_codes_loaded = False
#                     st.warning("Please upload new IS Codes below")
    
#     if not st.session_state.is_codes_loaded:
#         is_code_files = st.file_uploader(
#             "Upload IS Code PDFs",
#             type=['pdf'],
#             accept_multiple_files=True,
#             key="is_codes"
#         )
        
#         if is_code_files and st.button("Process IS Codes", type="primary"):
#             process_is_codes(is_code_files)


# def process_is_codes(files):
#     """Process and embed IS Codes"""
#     progress_bar = st.progress(0)
#     status = st.empty()
    
#     try:
#         status.text("Extracting text from PDFs...")
#         extractor = PDFExtractor(use_parallel=True)
        
#         all_docs = []
#         for i, file in enumerate(files):
#             temp_path = f"temp_is_{i}.pdf"
#             with open(temp_path, "wb") as f:
#                 f.write(file.getbuffer())
            
#             doc = extractor.extract_from_file(temp_path)
#             if doc:
#                 all_docs.append(doc)
#             os.remove(temp_path)
            
#             progress_bar.progress((i + 1) / (len(files) * 2))
        
#         status.text("Chunking documents...")
#         chunker = TextChunker(chunk_size=500, overlap=100)
#         all_chunks = []
#         for doc in all_docs:
#             chunks = chunker.chunk_document(doc)
#             all_chunks.extend(chunks)
        
#         progress_bar.progress(0.75)
        
#         status.text("Creating embeddings and storing...")
#         st.session_state.is_code_store.initialize(reset=True)
#         st.session_state.is_code_store.add_is_code_chunks(all_chunks)
        
#         progress_bar.progress(1.0)
#         st.session_state.is_codes_loaded = True
        
#         status.text("")
#         st.success(f"✅ Processed {len(files)} IS Code files ({len(all_chunks)} chunks)")
        
#     except Exception as e:
#         st.error(f"Error processing IS Codes: {str(e)}")


# def step2_upload_tender():
#     """STEP 2: Upload tender documents and select pages"""
#     st.header("📄 Step 2: Upload Tender Documents")
    
#     tender_files = st.file_uploader(
#         "Upload Tender Documents (PDF)",
#         type=['pdf'],
#         accept_multiple_files=True,
#         key="tender_files"
#     )
    
#     if tender_files:
#         col1, col2 = st.columns([1, 4])
#         with col1:
#             if st.button("Load Documents"):
#                 load_tender_documents(tender_files)
        
#         # Document and page selection
#         if 'extracted_documents' in st.session_state and st.session_state.extracted_documents:
#             st.divider()
#             select_document_and_pages()


# def load_tender_documents(files):
#     """Load tender documents"""
#     progress = st.progress(0)
#     status = st.empty()
    
#     try:
#         status.text("Loading documents...")
#         extractor = PDFExtractor(use_parallel=True)
        
#         all_docs = []
#         for i, file in enumerate(files):
#             temp_path = f"temp_tender_{i}.pdf"
#             with open(temp_path, "wb") as f:
#                 f.write(file.getbuffer())
            
#             doc = extractor.extract_from_file(temp_path)
#             if doc:
#                 all_docs.append(doc)
#             os.remove(temp_path)
            
#             progress.progress((i + 1) / len(files))
        
#         st.session_state.extracted_documents = all_docs
#         status.text("")
#         st.success(f"✅ Loaded {len(all_docs)} documents")
        
#     except Exception as e:
#         st.error(f"Error: {str(e)}")


# def select_document_and_pages():
#     """UI for selecting document and page range"""
#     st.subheader("Select Document and Pages")
    
#     docs = st.session_state.extracted_documents
#     doc_options = [f"{i+1}. {doc['filename']} ({doc['total_pages']} pages)" 
#                   for i, doc in enumerate(docs)]
    
#     selected_idx = st.selectbox("Select Document", range(len(doc_options)),
#                                 format_func=lambda x: doc_options[x])
    
#     selected_doc = docs[selected_idx]
#     total_pages = selected_doc['total_pages']
    
#     col1, col2, col3 = st.columns(3)
    
#     with col1:
#         page_type = st.radio("Selection Type", 
#                             ["Single Page", "Page Range", "All Pages"])
    
#     with col2:
#         if page_type == "Single Page":
#             page = st.number_input("Page", 1, total_pages, 1)
#             start, end = page, page
#         elif page_type == "Page Range":
#             start = st.number_input("Start", 1, total_pages, 1)
#         else:
#             start, end = 1, total_pages
    
#     with col3:
#         if page_type == "Page Range":
#             end = st.number_input("End", start, total_pages, min(start+4, total_pages))
    
#     st.info(f"📊 Will analyze **{end-start+1} pages** from **{selected_doc['filename']}**")
    
#     if st.button("▶️ START ANALYSIS", type="primary"):
#         run_complete_analysis(selected_doc, start, end)


# def run_complete_analysis(doc, start_page, end_page):
#     """Run complete 8-step analysis workflow"""
    
#     st.markdown("---")
#     st.header("🔄 Analysis Pipeline")
    
#     # Step 3: Chunk text
#     st.markdown("### ✅ Step 3: Chunk Text")
#     chunks = step3_chunk_text(doc, start_page, end_page)
#     if not chunks:
#         st.error("Failed to chunk text")
#         return
    
#     st.markdown("---")
    
#     # Step 4-5: Detection (Rule + Groq Kimi + Combined)
#     st.markdown("### ✅ Step 4-5: Vagueness Detection (Rule + Groq Kimi)")
#     detection_results = step45_detect_vagueness(chunks)
#     if not detection_results:
#         st.error("Failed to detect vagueness")
#         return
    
#     st.markdown("---")
    
#     # Step 6: First RAG validation
#     st.markdown("### ✅ Step 6: First RAG Validation (Tender Context)")
#     validation_results = step6_first_rag_validation(detection_results)
    
#     st.markdown("---")
    
#     # Step 7: Second RAG (IS Codes)
#     if validation_results:
#         st.markdown("### ✅ Step 7: Second RAG (IS Code Recommendations)")
#         step7_second_rag_recommendations(validation_results)
        
#         st.markdown("---")
        
#         # Step 8: Display final output
#         st.markdown("### ✅ Step 8: Final Output")
#         step8_display_final_output(validation_results)


# def step3_chunk_text(doc, start_page, end_page):
#     """Step 3: Break into chunks"""
#     st.markdown('<div class="step-header">STEP 3: Break into Chunks</div>', 
#                 unsafe_allow_html=True)
    
#     try:
#         # Extract selected pages
#         selected_pages = [p for p in doc['pages'] 
#                          if start_page <= p['page_num'] <= end_page]
        
#         selected_text = "\n\n".join([p['text'] for p in selected_pages])
        
#         # Chunk
#         chunker = TextChunker(chunk_size=500, overlap=100)
#         metadata = {
#             'filename': doc['filename'],
#             'start_page': start_page,
#             'end_page': end_page
#         }
        
#         chunks = chunker.chunk_by_sentences(selected_text, metadata)
        
#         st.success(f"Created **{len(chunks)}** chunks from {end_page-start_page+1} pages")
        
#         # Show sample (without nested expander)
#         st.markdown("**Sample Chunk:**")
#         st.info(f"**Chunk 0:** {chunks[0]['text'][:200]}...")
        
#         return chunks
        
#     except Exception as e:
#         st.error(f"Error chunking: {str(e)}")
#         import traceback
#         st.error(traceback.format_exc())
#         return []


# def step45_detect_vagueness(chunks):
#     """Steps 4-5: Rule + Groq Kimi detection with combined scoring"""
#     st.markdown('<div class="step-header">STEPS 4-5: Vagueness Detection</div>', 
#                 unsafe_allow_html=True)
    
#     if not st.session_state.detector:
#         st.error("Detector not initialized")
#         return []
    
#     progress = st.progress(0)
#     status = st.empty()
    
#     try:
#         status.text(f"Analyzing {len(chunks)} chunks...")
#         results = st.session_state.detector.detect_batch(chunks)
        
#         progress.progress(1.0)
#         status.text("")
        
#         # Summary
#         flagged = [r for r in results if r['is_vague']]
        
#         col1, col2, col3 = st.columns(3)
#         col1.metric("Total Chunks", len(results))
#         col2.metric("Flagged as Vague", len(flagged))
#         col3.metric("Flagging Rate", f"{len(flagged)/len(results)*100:.1f}%")
        
#         # Show sample results (without nested expanders)
#         st.subheader("Sample Detection Results")
        
#         for i, result in enumerate(flagged[:3]):
#             st.markdown("---")
#             st.markdown(f"**Chunk {result['chunk_id']}** - Combined Score: {result['combined_score']:.2f}")
            
#             col1, col2 = st.columns(2)
#             with col1:
#                 st.write(f"🔴 Rule Score: {result['rule_based']['score']:.2f}")
#                 keywords_display = ', '.join(result['rule_based']['matched_keywords'][:3])
#                 if len(result['rule_based']['matched_keywords']) > 3:
#                     keywords_display += "..."
#                 st.write(f"Keywords: {keywords_display}")
            
#             with col2:
#                 st.write(f"🔵 Kimi Score: {result['groq_analysis']['score']:.2f}")
#                 phrases_display = ', '.join(result['groq_analysis']['vague_phrases'][:3])
#                 if len(result['groq_analysis']['vague_phrases']) > 3:
#                     phrases_display += "..."
#                 st.write(f"Phrases: {phrases_display}")
            
#             st.markdown(f'<div class="vague-box">{result["highlighted_text"]}</div>', 
#                        unsafe_allow_html=True)
        
#         st.session_state.detection_results = results
#         return results
        
#     except Exception as e:
#         st.error(f"Detection error: {str(e)}")
#         import traceback
#         st.error(traceback.format_exc())
#         return []


# def step6_first_rag_validation(detection_results):
#     """Step 6: First RAG validation"""
#     st.markdown('<div class="step-header">STEP 6: First RAG Validation</div>', 
#                 unsafe_allow_html=True)
    
#     flagged = [r for r in detection_results if r['is_vague']]
    
#     if not flagged:
#         st.info("No chunks flagged - skipping validation")
#         return None
    
#     st.info(f"Validating {len(flagged)} flagged chunks with tender document context...")
    
#     try:
#         progress = st.progress(0)
#         validation_results = st.session_state.rag_validator.validate_batch(flagged)
#         progress.progress(1.0)
        
#         # Summary
#         col1, col2 = st.columns(2)
#         col1.metric("Cleared by Context", validation_results['cleared_count'])
#         col2.metric("Still Ambiguous", validation_results['chunks_still_ambiguous'])
        
#         # Show cleared chunks with retrieved context
#         if validation_results['chunks_cleared_by_context']:
#             st.subheader("✅ Chunks Cleared (No Longer Ambiguous)")
            
#             for i, cleared in enumerate(validation_results['chunks_cleared_by_context'][:2]):
#                 st.markdown("---")
#                 st.markdown(f"**Cleared Chunk {cleared['chunk_id']}:**")
#                 st.markdown(f'<div class="clear-box">{cleared["chunk_text"]}</div>', 
#                            unsafe_allow_html=True)
                
#                 # Show reasoning
#                 st.write(f"**Kimi's Reasoning:** {cleared['kimi_reasoning']['reasoning']}")
                
#                 # Show retrieved chunks that provided context
#                 if cleared.get('retrieved_chunks_count', 0) > 0:
#                     with st.expander(f"📄 View {cleared['retrieved_chunks_count']} Retrieved Chunks (Tender Context)", expanded=False):
#                         for j, ctx_chunk in enumerate(cleared.get('retrieved_context', [])[:3]):
#                             st.markdown(f"**Retrieved Chunk {j+1}:**")
#                             source = ctx_chunk.get('metadata', {}).get('filename', 'Unknown')
#                             st.caption(f"Source: {source}")
#                             st.info(ctx_chunk.get('text', '')[:300] + "..." if len(ctx_chunk.get('text', '')) > 300 else ctx_chunk.get('text', ''))
        
#         # Show chunks that are still ambiguous
#         if validation_results.get('chunks_cleared_by_context') and validation_results['chunks_still_ambiguous'] > 0:
#             st.subheader("⚠️ Chunks Still Ambiguous (Proceeding to Second RAG)")
#             st.info(f"{validation_results['chunks_still_ambiguous']} chunks remain ambiguous even with tender context. These will get IS Code recommendations.")
        
#         st.session_state.validation_results = validation_results
#         return validation_results
        
#     except Exception as e:
#         st.error(f"Validation error: {str(e)}")
#         import traceback
#         st.error(traceback.format_exc())
#         return None


# def step7_second_rag_recommendations(validation_results):
#     """Step 7: Second RAG with IS Codes"""
#     st.markdown('<div class="step-header">STEP 7: IS Code Recommendations</div>', 
#                 unsafe_allow_html=True)
    
#     recommendations = validation_results.get('final_recommendations', [])
    
#     if not recommendations:
#         st.info("No recommendations needed")
#         return
    
#     st.success(f"Generated {len(recommendations)} recommendations from IS Codes")
    
#     # Show sample recommendations (without nested expanders)
#     for i, rec in enumerate(recommendations[:2]):
#         st.markdown("---")
#         st.subheader(f"Recommendation {i+1}")
        
#         col1, col2 = st.columns([1, 1])
        
#         with col1:
#             st.markdown("**Original (Ambiguous):**")
#             st.markdown(f'<div class="vague-box">{rec["original_chunk"]}</div>', 
#                        unsafe_allow_html=True)
#             st.write(f"**Ambiguous Words:** {', '.join(rec['ambiguous_words'])}")
        
#         with col2:
#             st.markdown("**Recommended Replacement:**")
#             st.markdown(f'<div class="clear-box">{rec["recommended_replacement"]}</div>', 
#                        unsafe_allow_html=True)
#             st.write(f"**IS Code Reference:** {rec['is_code_reference']}")
        
#         # Show changes made
#         st.markdown("**Changes Made:**")
#         for change in rec['specific_changes']:
#             st.write(f"- {change}")
        
#         st.markdown(f"**Explanation:** {rec['explanation']}")
        
#         # Show retrieved IS Code chunks
#         if rec.get('is_code_chunks_retrieved', 0) > 0:
#             with st.expander(f"📚 View {rec['is_code_chunks_retrieved']} Retrieved IS Code Chunks", expanded=False):
#                 for j, is_chunk in enumerate(rec.get('is_code_context', [])[:3]):
#                     st.markdown(f"**IS Code Chunk {j+1}:**")
#                     source = is_chunk.get('metadata', {}).get('filename', 'Unknown IS Code')
#                     st.caption(f"Source: {source}")
#                     st.info(is_chunk.get('text', '')[:400] + "..." if len(is_chunk.get('text', '')) > 400 else is_chunk.get('text', ''))
#                     st.write("")


# def step8_display_final_output(validation_results):
#     """Step 8: Display final output for each chunk"""
#     st.markdown('<div class="step-header">STEP 8: Final Output</div>', 
#                 unsafe_allow_html=True)
    
#     if not validation_results:
#         st.warning("No validation results available")
#         return
    
#     st.info("""
#     Final output includes:
#     - Original chunk
#     - Ambiguous words identified
#     - Recommended replacement text
#     - IS Code reference
#     - Retrieved context verification
#     """)
    
#     recommendations = validation_results.get('final_recommendations', [])
    
#     # Summary statistics
#     st.subheader("📊 Summary")
#     col1, col2, col3 = st.columns(3)
#     col1.metric("Total Recommendations", len(recommendations))
    
#     total_is_chunks = sum(rec.get('is_code_chunks_retrieved', 0) for rec in recommendations)
#     col2.metric("Total IS Code Chunks Retrieved", total_is_chunks)
    
#     avg_chunks = total_is_chunks / len(recommendations) if recommendations else 0
#     col3.metric("Avg IS Chunks per Recommendation", f"{avg_chunks:.1f}")
    
#     # Create downloadable report
#     report_data = []
#     for rec in recommendations:
#         report_data.append({
#             'Chunk ID': rec['chunk_id'],
#             'Original Text': rec['original_chunk'],
#             'Ambiguous Words': ', '.join(rec['ambiguous_words']),
#             'Recommended Replacement': rec['recommended_replacement'],
#             'IS Code Reference': rec['is_code_reference'],
#             'Explanation': rec['explanation'],
#             'IS Chunks Retrieved': rec.get('is_code_chunks_retrieved', 0)
#         })
    
#     df = pd.DataFrame(report_data)
    
#     # Display table
#     st.subheader("📋 Recommendations Table")
#     st.dataframe(df, use_container_width=True)
    
#     # Detailed view with retrieved chunks
#     st.subheader("🔍 Detailed View with Retrieved Context")
    
#     for i, rec in enumerate(recommendations):
#         with st.expander(f"📄 Recommendation {i+1}: Chunk {rec['chunk_id']}", expanded=False):
#             col1, col2 = st.columns([1, 1])
            
#             with col1:
#                 st.markdown("**Original (Ambiguous):**")
#                 st.markdown(f'<div class="vague-box">{rec["original_chunk"]}</div>', 
#                            unsafe_allow_html=True)
#                 st.write(f"**Ambiguous:** {', '.join(rec['ambiguous_words'])}")
            
#             with col2:
#                 st.markdown("**Recommended Replacement:**")
#                 st.markdown(f'<div class="clear-box">{rec["recommended_replacement"]}</div>', 
#                            unsafe_allow_html=True)
#                 st.write(f"**Reference:** {rec['is_code_reference']}")
            
#             # Show retrieved IS Code chunks that were used
#             st.markdown("---")
#             st.markdown(f"**📚 Retrieved IS Code Chunks ({rec.get('is_code_chunks_retrieved', 0)} chunks):**")
            
#             if rec.get('is_code_context'):
#                 for j, is_chunk in enumerate(rec.get('is_code_context', [])):
#                     st.markdown(f"**Chunk {j+1}:**")
#                     source = is_chunk.get('metadata', {}).get('filename', 'Unknown')
#                     page = is_chunk.get('metadata', {}).get('page', 'N/A')
#                     st.caption(f"📄 Source: {source} | Page: {page}")
#                     st.info(is_chunk.get('text', ''))
#                     st.write("")
#             else:
#                 st.write("_No retrieved chunks available_")
    
#     # Export options
#     st.subheader("💾 Export Results")
    
#     col1, col2 = st.columns(2)
    
#     with col1:
#         csv = df.to_csv(index=False)
#         st.download_button(
#             "📥 Download CSV",
#             csv,
#             f"vagueness_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
#             "text/csv",
#             help="Download summary report as CSV"
#         )
    
#     with col2:
#         json_str = json.dumps(report_data, indent=2)
#         st.download_button(
#             "📥 Download JSON",
#             json_str,
#             f"vagueness_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
#             "application/json",
#             help="Download detailed report with all data"
#         )


# def main():
#     """Main application"""
#     st.title("📄 MTP v2: Vagueness Detection System")
#     st.markdown("*Complete 8-step workflow with RAG validation*")
    
#     initialize_session_state()
    
#     api_key, model, threshold, chunk_size, overlap = setup_sidebar()
    
#     if api_key:
#         if initialize_components(api_key, model, threshold):
#             # Main workflow tabs
#             tab1, tab2 = st.tabs(["📚 Setup: IS Codes", "📄 Analysis: Tender Documents"])
            
#             with tab1:
#                 step1_upload_is_codes()
            
#             with tab2:
#                 if not st.session_state.is_codes_loaded:
#                     st.warning("⚠️ Please upload and process IS Codes first (Tab 1)")
#                 else:
#                     step2_upload_tender()
#     else:
#         st.warning("👈 Please enter Groq API Key in sidebar to begin")
    
#     # Footer
#     st.markdown("---")
#     st.markdown("""
#     <div style='text-align: center; color: gray; font-size: 12px;'>
#         MTP Version 2 - Complete Workflow Implementation<br>
#         Multi-step Detection • Two-stage RAG Validation • IS Code Recommendations
#     </div>
#     """, unsafe_allow_html=True)


# if __name__ == "__main__":
#     main()STEP 6: First RAG Validation

"""
Streamlit Frontend - MTP V2 COMPLETE WORKFLOW
Full pipeline with all 8 steps as specified
"""

import streamlit as st
import sys
import os
from pathlib import Path
import json
import pandas as pd
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from preprocessing.pdf_to_text import PDFExtractor
from preprocessing.chunk_text import TextChunker
from embeddings.create_embeddings import EmbeddingManager
from detection.vagueness_detector import VaguenessDetector
from rag.retriever import RAGRetriever, ISCodeDocumentStore, TenderDocumentStore
from rag.rag_validator import RAGValidator

# Page config
st.set_page_config(
    page_title="MTP v2 - Vagueness Detection",
    page_icon="📄",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .vague-box {
        background-color: #ffebee;
        padding: 15px;
        border-left: 4px solid #f44336;
        margin: 10px 0;
        border-radius: 5px;
    }
    .clear-box {
        background-color: #e8f5e9;
        padding: 15px;
        border-left: 4px solid #4caf50;
        margin: 10px 0;
        border-radius: 5px;
    }
    .step-header {
        background-color: #e3f2fd;
        padding: 10px;
        border-radius: 5px;
        font-weight: bold;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables"""
    defaults = {
        'embedding_manager': None,
        'detector': None,
        'retriever': None,
        'rag_validator': None,
        'is_code_store': None,
        'tender_store': None,
        'is_codes_loaded': False,
        'tender_docs_loaded': False,
        'detection_results': [],
        'validation_results': None,
        'api_key_entered': False
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def setup_sidebar():
    """Setup sidebar configuration"""
    st.sidebar.title("⚙️ Configuration")
    
    # API Key
    api_key = st.sidebar.text_input(
        "Groq API Key",
        type="password",
        help="Get your key from https://console.groq.com/keys (60 RPM - no frequent limits!)"
    )
    
    if api_key:
        st.session_state.api_key_entered = True
    
    # Model selection
    model = st.sidebar.selectbox(
        "Kimi Model (via Groq)",
        [
            "moonshotai/kimi-k2-instruct",
            "llama-3.3-70b-versatile",
            "mixtral-8x7b-32768"
        ],
        index=0,
        help="Kimi K2 recommended: 60 RPM, much better than Gemini limits!"
    )
    
    # Combined threshold
    st.sidebar.subheader("Detection Parameters")
    threshold = st.sidebar.slider(
        "Combined Vagueness Threshold",
        0.0, 1.0, 0.5, 0.05,
        help="Threshold for flagging chunks (rule + Kimi combined)"
    )
    
    # Chunking parameters
    st.sidebar.subheader("Chunking Parameters")
    chunk_size = st.sidebar.slider("Chunk Size", 300, 1000, 500, 50)
    overlap = st.sidebar.slider("Overlap", 50, 200, 100, 25)
    
    return api_key, model, threshold, chunk_size, overlap


def initialize_components(api_key, model, threshold):
    """Initialize all system components"""
    if not api_key:
        st.error("⚠️ Please enter Groq API key in sidebar")
        return False
    
    try:
        with st.spinner("Initializing components..."):
            # Embedding manager
            if st.session_state.embedding_manager is None:
                st.session_state.embedding_manager = EmbeddingManager()
            
            # Detector
            if st.session_state.detector is None:
                st.session_state.detector = VaguenessDetector(
                    api_key, model, combined_threshold=threshold
                )
            
            # Retriever
            if st.session_state.retriever is None:
                st.session_state.retriever = RAGRetriever(st.session_state.embedding_manager)
            
            # RAG Validator
            if st.session_state.rag_validator is None:
                st.session_state.rag_validator = RAGValidator(
                    api_key, st.session_state.retriever, model
                )
            
            # Document stores
            if st.session_state.is_code_store is None:
                st.session_state.is_code_store = ISCodeDocumentStore(st.session_state.embedding_manager)
            
            if st.session_state.tender_store is None:
                st.session_state.tender_store = TenderDocumentStore(st.session_state.embedding_manager)
        
        return True
    except Exception as e:
        st.error(f"Error initializing: {str(e)}")
        return False


def step1_upload_is_codes():
    """STEP 1: Upload IS Codes and create embeddings"""
    st.header("📚 Step 1: Upload IS Codes")
    
    st.info("""
    Upload IS Code PDFs once. Embeddings are stored persistently and reused for all analyses.
    """)
    
    # Check if already loaded
    if st.session_state.is_code_store:
        if st.session_state.is_code_store.check_embeddings_exist():
            st.success("✅ IS Code embeddings already exist!")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Use Existing Embeddings"):
                    st.session_state.is_codes_loaded = True
                    st.success("Using existing IS Code embeddings")
            with col2:
                if st.button("Re-upload & Replace"):
                    st.session_state.is_codes_loaded = False
                    st.warning("Please upload new IS Codes below")
    
    if not st.session_state.is_codes_loaded:
        is_code_files = st.file_uploader(
            "Upload IS Code PDFs",
            type=['pdf'],
            accept_multiple_files=True,
            key="is_codes"
        )
        
        if is_code_files and st.button("Process IS Codes", type="primary"):
            process_is_codes(is_code_files)


def process_is_codes(files):
    """Process and embed IS Codes"""
    progress_bar = st.progress(0)
    status = st.empty()
    
    try:
        status.text("Extracting text from PDFs...")
        extractor = PDFExtractor(use_parallel=True)
        
        all_docs = []
        for i, file in enumerate(files):
            temp_path = f"temp_is_{i}.pdf"
            with open(temp_path, "wb") as f:
                f.write(file.getbuffer())
            
            doc = extractor.extract_from_file(temp_path)
            if doc:
                all_docs.append(doc)
            os.remove(temp_path)
            
            progress_bar.progress((i + 1) / (len(files) * 2))
        
        status.text("Chunking documents...")
        chunker = TextChunker(chunk_size=500, overlap=20)
        all_chunks = []
        for doc in all_docs:
            chunks = chunker.chunk_document(doc)
            all_chunks.extend(chunks)
        
        progress_bar.progress(0.75)
        
        status.text("Creating embeddings and storing...")
        st.session_state.is_code_store.initialize(reset=True)
        st.session_state.is_code_store.add_is_code_chunks(all_chunks)
        
        progress_bar.progress(1.0)
        st.session_state.is_codes_loaded = True
        
        status.text("")
        st.success(f"✅ Processed {len(files)} IS Code files ({len(all_chunks)} chunks)")
        
    except Exception as e:
        st.error(f"Error processing IS Codes: {str(e)}")


def step2_upload_tender():
    """STEP 2: Upload tender documents and select pages"""
    st.header("📄 Step 2: Upload Tender Documents")
    
    tender_files = st.file_uploader(
        "Upload Tender Documents (PDF)",
        type=['pdf'],
        accept_multiple_files=True,
        key="tender_files"
    )
    
    if tender_files:
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Load Documents"):
                load_tender_documents(tender_files)
        
        # Document and page selection
        if 'extracted_documents' in st.session_state and st.session_state.extracted_documents:
            st.divider()
            select_document_and_pages()


def load_tender_documents(files):
    """Load tender documents and create embeddings for RAG search"""
    progress = st.progress(0)
    status = st.empty()
    
    try:
        status.text("Loading documents...")
        extractor = PDFExtractor(use_parallel=True)
        
        all_docs = []
        for i, file in enumerate(files):
            # Use actual filename instead of temp
            filename = file.name
            temp_path = f"temp_tender_{filename}"
            with open(temp_path, "wb") as f:
                f.write(file.getbuffer())
            
            doc = extractor.extract_from_file(temp_path)
            if doc:
                # Ensure filename is stored in metadata
                doc['filename'] = filename
                all_docs.append(doc)
            os.remove(temp_path)
            
            progress.progress((i + 1) / (len(files) * 2))
        
        st.session_state.extracted_documents = all_docs
        logger.info(f"Extracted {len(all_docs)} tender documents")
        
        # NEW: Create embeddings for tender documents (for RAG search)
        status.text("Creating embeddings for tender documents...")
        chunker = TextChunker(chunk_size=300, overlap=10)
        all_tender_chunks = []
        
        for doc in all_docs:
            # Chunk the entire document for RAG
            doc_chunks = chunker.chunk_document(doc)
            logger.info(f"Chunked {doc['filename']}: {len(doc_chunks)} chunks")
            all_tender_chunks.extend(doc_chunks)
        
        logger.info(f"Total tender chunks for embedding: {len(all_tender_chunks)}")
        progress.progress(0.75)
        
        # Store in tender_documents collection
        status.text("Storing tender document embeddings...")
        
        # Check if tender_store exists
        if st.session_state.tender_store is None:
            st.error("❌ Tender store not initialized. Please restart the app.")
            return
        
        # Initialize and add chunks
        st.session_state.tender_store.initialize(reset=True)
        st.session_state.tender_store.add_tender_chunks(all_tender_chunks)
        
        # Verify embeddings were created
        tender_collection_stats = st.session_state.embedding_manager.get_collection_stats("tender_documents")
        logger.info(f"Tender collection stats: {tender_collection_stats}")
        
        progress.progress(1.0)
        status.text("")
        
        st.success(f"✅ Loaded {len(all_docs)} documents")
        st.success(f"✅ Created {len(all_tender_chunks)} searchable chunks for First RAG validation")
        st.info(f"💡 Tender collection now has {tender_collection_stats['count']} embedded chunks")
        
    except Exception as e:
        st.error(f"Error loading tender documents: {str(e)}")
        import traceback
        st.error(traceback.format_exc())
        logger.error(f"Full error: {traceback.format_exc()}")


def select_document_and_pages():
    """UI for selecting document and page range"""
    st.subheader("Select Document and Pages")
    
    docs = st.session_state.extracted_documents
    doc_options = [f"{i+1}. {doc['filename']} ({doc['total_pages']} pages)" 
                  for i, doc in enumerate(docs)]
    
    selected_idx = st.selectbox("Select Document", range(len(doc_options)),
                                format_func=lambda x: doc_options[x])
    
    selected_doc = docs[selected_idx]
    total_pages = selected_doc['total_pages']
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        page_type = st.radio("Selection Type", 
                            ["Single Page", "Page Range", "All Pages"])
    
    with col2:
        if page_type == "Single Page":
            page = st.number_input("Page", 1, total_pages, 1)
            start, end = page, page
        elif page_type == "Page Range":
            start = st.number_input("Start", 1, total_pages, 1)
        else:
            start, end = 1, total_pages
    
    with col3:
        if page_type == "Page Range":
            end = st.number_input("End", start, total_pages, min(start+4, total_pages))
    
    st.info(f"📊 Will analyze **{end-start+1} pages** from **{selected_doc['filename']}**")
    
    if st.button("▶️ START ANALYSIS", type="primary"):
        run_complete_analysis(selected_doc, start, end)


def run_complete_analysis(doc, start_page, end_page):
    """Run complete 8-step analysis workflow"""
    
    st.markdown("---")
    st.header("🔄 Analysis Pipeline")
    
    # Step 3: Chunk text
    st.markdown("### ✅ Step 3: Chunk Text")
    chunks = step3_chunk_text(doc, start_page, end_page)
    if not chunks:
        st.error("Failed to chunk text")
        return
    
    st.markdown("---")
    
    # Step 4-5: Detection (Rule + Groq Kimi + Combined)
    st.markdown("### ✅ Step 4-5: Vagueness Detection (Rule + Groq Kimi)")
    detection_results = step45_detect_vagueness(chunks)
    if not detection_results:
        st.error("Failed to detect vagueness")
        return
    
    st.markdown("---")
    
    # Step 6: First RAG validation
    st.markdown("### ✅ Step 6: First RAG Validation (Tender Context)")
    validation_results = step6_first_rag_validation(detection_results)
    
    st.markdown("---")
    
    # Step 7: Second RAG (IS Codes)
    if validation_results:
        st.markdown("### ✅ Step 7: Second RAG (IS Code Recommendations)")
        step7_second_rag_recommendations(validation_results)
        
        st.markdown("---")
        
        # Step 8: Display final output
        st.markdown("### ✅ Step 8: Final Output")
        step8_display_final_output(validation_results)


def step3_chunk_text(doc, start_page, end_page):
    """Step 3: Break into chunks"""
    st.markdown('<div class="step-header">STEP 3: Break into Chunks</div>', 
                unsafe_allow_html=True)
    
    try:
        # Extract selected pages
        selected_pages = [p for p in doc['pages'] 
                         if start_page <= p['page_num'] <= end_page]
        
        selected_text = "\n\n".join([p['text'] for p in selected_pages])
        
        # Chunk
        chunker = TextChunker(chunk_size=300, overlap=10)
        metadata = {
            'filename': doc['filename'],
            'start_page': start_page,
            'end_page': end_page
        }
        
        chunks = chunker.chunk_by_sentences(selected_text, metadata)
        
        st.success(f"Created **{len(chunks)}** chunks from {end_page-start_page+1} pages")
        
        # Show sample (without nested expander)
        st.markdown("**Sample Chunk:**")
        st.info(f"**Chunk 0:** {chunks[0]['text'][:200]}...")
        
        return chunks
        
    except Exception as e:
        st.error(f"Error chunking: {str(e)}")
        import traceback
        st.error(traceback.format_exc())
        return []


def step45_detect_vagueness(chunks):
    """Steps 4-5: Rule + Groq Kimi detection with combined scoring"""
    st.markdown('<div class="step-header">STEPS 4-5: Vagueness Detection</div>', 
                unsafe_allow_html=True)
    
    if not st.session_state.detector:
        st.error("Detector not initialized")
        return []
    
    progress = st.progress(0)
    status = st.empty()
    
    try:
        status.text(f"Analyzing {len(chunks)} chunks...")
        results = st.session_state.detector.detect_batch(chunks)
        
        progress.progress(1.0)
        status.text("")
        
        # Summary
        flagged = [r for r in results if r['is_vague']]
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Chunks", len(results))
        col2.metric("Flagged as Vague", len(flagged))
        col3.metric("Flagging Rate", f"{len(flagged)/len(results)*100:.1f}%")
        
        # Show sample results (without nested expanders)
        st.subheader("Detection Results")
        
        for i, result in enumerate(flagged[:]):
            st.markdown("---")
            st.markdown(f"**Chunk {result['chunk_id']}** - Combined Score: {result['combined_score']:.2f}")
            
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"🔴 Rule Score: {result['rule_based']['score']:.2f}")
                keywords_display = ', '.join(result['rule_based']['matched_keywords'][:3])
                if len(result['rule_based']['matched_keywords']) > 3:
                    keywords_display += "..."
                st.write(f"Keywords: {keywords_display}")
            
            with col2:
                st.write(f"🔵 Kimi Score: {result['groq_analysis']['score']:.2f}")
                phrases_display = ', '.join(result['groq_analysis']['vague_phrases'][:3])
                if len(result['groq_analysis']['vague_phrases']) > 3:
                    phrases_display += "..."
                st.write(f"Phrases: {phrases_display}")
            
            st.markdown(f'<div class="vague-box">{result["highlighted_text"]}</div>', 
                       unsafe_allow_html=True)
        
        st.session_state.detection_results = results
        return results
        
    except Exception as e:
        st.error(f"Detection error: {str(e)}")
        import traceback
        st.error(traceback.format_exc())
        return []


def step6_first_rag_validation(detection_results):
    """Step 6: First RAG validation"""
    st.markdown('<div class="step-header">STEP 6: First RAG Validation</div>', 
                unsafe_allow_html=True)
    
    flagged = [r for r in detection_results if r['is_vague']]
    
    if not flagged:
        st.info("No chunks flagged - skipping validation")
        return None
    
    st.info(f"Validating {len(flagged)} flagged chunks with tender document context...")
    
    try:
        progress = st.progress(0)
        validation_results = st.session_state.rag_validator.validate_batch(flagged)
        progress.progress(1.0)
        
        # Summary
        col1, col2 = st.columns(2)
        col1.metric("Cleared by Context", validation_results['cleared_count'])
        col2.metric("Still Ambiguous", validation_results['chunks_still_ambiguous'])
        
        # Show cleared chunks with retrieved context
        if validation_results['chunks_cleared_by_context']:
            st.subheader("✅ Chunks Cleared (No Longer Ambiguous)")
            
            for i, cleared in enumerate(validation_results['chunks_cleared_by_context'][:2]):
                st.markdown("---")
                st.markdown(f"**Cleared Chunk {cleared['chunk_id']}:**")
                st.markdown(f'<div class="clear-box">{cleared["chunk_text"]}</div>', 
                           unsafe_allow_html=True)
                
                # Show reasoning
                st.write(f"**Kimi's Reasoning:** {cleared['kimi_reasoning']['reasoning']}")
                
                # Show retrieved chunks that provided context
                if cleared.get('retrieved_chunks_count', 0) > 0:
                    with st.expander(f"📄 View {cleared['retrieved_chunks_count']} Retrieved Chunks (Tender Context)", expanded=False):
                        for j, ctx_chunk in enumerate(cleared.get('retrieved_context', [])[:3]):
                            st.markdown(f"**Retrieved Chunk {j+1}:**")
                            source = ctx_chunk.get('metadata', {}).get('filename', 'Unknown')
                            st.caption(f"Source: {source}")
                            st.info(ctx_chunk.get('text', '')[:300] + "..." if len(ctx_chunk.get('text', '')) > 300 else ctx_chunk.get('text', ''))
        
        # Show chunks that are still ambiguous
        if validation_results.get('chunks_cleared_by_context') and validation_results['chunks_still_ambiguous'] > 0:
            st.subheader("⚠️ Chunks Still Ambiguous (Proceeding to Second RAG)")
            st.info(f"{validation_results['chunks_still_ambiguous']} chunks remain ambiguous even with tender context. These will get IS Code recommendations.")
        
        st.session_state.validation_results = validation_results
        return validation_results
        
    except Exception as e:
        st.error(f"Validation error: {str(e)}")
        import traceback
        st.error(traceback.format_exc())
        return None


def step7_second_rag_recommendations(validation_results):
    """Step 7: Second RAG with IS Codes"""
    st.markdown('<div class="step-header">STEP 7: IS Code Recommendations (RAG-Based)</div>', 
                unsafe_allow_html=True)
    
    recommendations = validation_results.get('final_recommendations', [])
    
    if not recommendations:
        st.info("No recommendations needed")
        return
    
    st.success(f"Generated {len(recommendations)} recommendations from IS Codes (extracted via RAG)")
    st.info("💡 All recommendations are built directly from retrieved IS Code text, not generated by AI")
    
    # Show sample recommendations
    for i, rec in enumerate(recommendations[:2]):
        st.markdown("---")
        st.subheader(f"Recommendation {i+1}")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("**Original (Ambiguous):**")
            st.markdown(f'<div class="vague-box">{rec["original_chunk"]}</div>', 
                       unsafe_allow_html=True)
            st.write(f"**Ambiguous Words:** {', '.join(rec['ambiguous_words'])}")
        
        with col2:
            st.markdown("**Recommended Replacement (from IS Codes):**")
            st.markdown(f'<div class="clear-box">{rec["recommended_replacement"]}</div>', 
                       unsafe_allow_html=True)
            
            # Show IS Code reference
            st.write(f"**IS Code Reference:** {rec['is_code_reference']}")
            
            # Show source files
            if rec.get('is_code_source_files'):
                st.write(f"**Source Files:** {', '.join(rec['is_code_source_files'])}")
        
        # Show changes made
        st.markdown("**Changes Made:**")
        for change in rec['specific_changes']:
            st.write(f"- {change}")
        
        st.markdown(f"**Explanation:** {rec['explanation']}")
        
        # Show retrieved IS Code chunks
        if rec.get('is_code_chunks_retrieved', 0) > 0:
            with st.expander(f"📚 View {rec['is_code_chunks_retrieved']} Retrieved IS Code Chunks", expanded=False):
                for j, is_chunk in enumerate(rec.get('is_code_context', [])[:5]):
                    st.markdown(f"**IS Code Chunk {j+1}:**")
                    source = is_chunk.get('metadata', {}).get('filename', 'Unknown IS Code')
                    st.caption(f"📄 Source: {source}")
                    st.info(is_chunk.get('text', '')[:400] + "..." if len(is_chunk.get('text', '')) > 400 else is_chunk.get('text', ''))
                    st.write("")


def step8_display_final_output(validation_results):
    """Step 8: Display final output for each chunk"""
    st.markdown('<div class="step-header">STEP 8: Final Output (RAG-Based Recommendations)</div>', 
                unsafe_allow_html=True)
    
    if not validation_results:
        st.warning("No validation results available")
        return
    
    st.info("""
    Final output includes:
    - Original chunk
    - Ambiguous words identified
    - Recommended replacement text (extracted from IS Codes via RAG)
    - IS Code reference
    - Source files used
    - Retrieved context verification
    """)
    
    recommendations = validation_results.get('final_recommendations', [])
    
    # Summary statistics
    st.subheader("📊 Summary")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Recommendations", len(recommendations))
    
    total_is_chunks = sum(rec.get('is_code_chunks_retrieved', 0) for rec in recommendations)
    col2.metric("Total IS Code Chunks Retrieved", total_is_chunks)
    
    # Count unique source files
    all_source_files = set()
    for rec in recommendations:
        all_source_files.update(rec.get('is_code_source_files', []))
    col3.metric("Unique IS Code Files Used", len(all_source_files))
    
    # Create downloadable report
    report_data = []
    for rec in recommendations:
        report_data.append({
            'Chunk ID': rec['chunk_id'],
            'Original Text': rec['original_chunk'],
            'Ambiguous Words': ', '.join(rec['ambiguous_words']),
            'Recommended Replacement': rec['recommended_replacement'],
            'IS Code Reference': rec['is_code_reference'],
            'Source Files': ', '.join(rec.get('is_code_source_files', [])),
            'Explanation': rec['explanation'],
            'IS Chunks Retrieved': rec.get('is_code_chunks_retrieved', 0)
        })
    
    df = pd.DataFrame(report_data)
    
    # Display table
    st.subheader("📋 Recommendations Table")
    st.dataframe(df, use_container_width=True)
    
    # Detailed view with retrieved chunks
    st.subheader("🔍 Detailed View with Retrieved Context")
    
    for i, rec in enumerate(recommendations):
        with st.expander(f"📄 Recommendation {i+1}: Chunk {rec['chunk_id']}", expanded=False):
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.markdown("**Original (Ambiguous):**")
                st.markdown(f'<div class="vague-box">{rec["original_chunk"]}</div>', 
                           unsafe_allow_html=True)
                st.write(f"**Ambiguous:** {', '.join(rec['ambiguous_words'])}")
            
            with col2:
                st.markdown("**Recommended Replacement (from IS Codes):**")
                st.markdown(f'<div class="clear-box">{rec["recommended_replacement"]}</div>', 
                           unsafe_allow_html=True)
                st.write(f"**IS Code Reference:** {rec['is_code_reference']}")
                
                # Show source files prominently
                if rec.get('is_code_source_files'):
                    st.write(f"**📄 Source Files:**")
                    for source_file in rec.get('is_code_source_files', []):
                        st.write(f"  • {source_file}")
            
            # Show retrieved IS Code chunks that were used
            st.markdown("---")
            st.markdown(f"**📚 Retrieved IS Code Chunks ({rec.get('is_code_chunks_retrieved', 0)} chunks):**")
            
            if rec.get('is_code_context'):
                for j, is_chunk in enumerate(rec.get('is_code_context', [])):
                    st.markdown(f"**Chunk {j+1}:**")
                    source = is_chunk.get('metadata', {}).get('filename', 'Unknown')
                    page = is_chunk.get('metadata', {}).get('page', 'N/A')
                    st.caption(f"📄 Source: {source} | Page: {page}")
                    st.info(is_chunk.get('text', ''))
                    st.write("")
            else:
                st.write("_No retrieved chunks available_")
    
    # Export options
    st.subheader("💾 Export Results")
    
    col1, col2 = st.columns(2)
    
    with col1:
        csv = df.to_csv(index=False)
        st.download_button(
            "📥 Download CSV",
            csv,
            f"vagueness_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv",
            help="Download summary report as CSV with source files"
        )
    
    with col2:
        json_str = json.dumps(report_data, indent=2)
        st.download_button(
            "📥 Download JSON",
            json_str,
            f"vagueness_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "application/json",
            help="Download detailed report with all data including source files"
        )


def main():
    """Main application"""
    st.title("📄 MTP v2: Vagueness Detection System")
    st.markdown("*Complete 8-step workflow with RAG validation*")
    
    initialize_session_state()
    
    api_key, model, threshold, chunk_size, overlap = setup_sidebar()
    
    if api_key:
        if initialize_components(api_key, model, threshold):
            # Main workflow tabs
            tab1, tab2 = st.tabs(["📚 Setup: IS Codes", "📄 Analysis: Tender Documents"])
            
            with tab1:
                step1_upload_is_codes()
            
            with tab2:
                if not st.session_state.is_codes_loaded:
                    st.warning("⚠️ Please upload and process IS Codes first (Tab 1)")
                else:
                    step2_upload_tender()
    else:
        st.warning("👈 Please enter Groq API Key in sidebar to begin")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: gray; font-size: 12px;'>
        MTP Version 2 - Complete Workflow Implementation<br>
        Multi-step Detection • Two-stage RAG Validation • IS Code Recommendations
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()


