"""
RAG Retriever Module - UPDATED FOR MTP V2
Enhanced retriever supporting:
- Tender document search
- IS Code search
- Supporting document search
"""

from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGRetriever:
    """Enhanced retriever for tender docs and IS codes"""
    
    def __init__(self, embedding_manager):
        """
        Initialize RAG retriever
        
        Args:
            embedding_manager: Instance of EmbeddingManager
        """
        self.embedding_manager = embedding_manager
        
        # Collection names
        self.tender_collection = "tender_documents"
        self.is_code_collection = "is_code_documents"
        self.supporting_collection = "supporting_documents"
        
        logger.info("Initialized Enhanced RAGRetriever")
    
    def retrieve_from_tender_docs(self, query_terms: List[str], n_results: int = 5) -> List[Dict]:
        """
        Retrieve relevant chunks from tender + supporting documents
        
        Args:
            query_terms: List of words/phrases to search for
            n_results: Number of results per query term
            
        Returns:
            List of relevant document chunks
        """
        all_results = []
        
        # Search in tender documents
        for term in query_terms:
            try:
                results = self.embedding_manager.search_similar(
                    self.tender_collection,
                    term,
                    n_results
                )
                
                formatted = self._format_results(results, 'tender')
                all_results.extend(formatted)
                
            except Exception as e:
                logger.warning(f"Tender search failed for '{term}': {str(e)}")
        
        # Search in supporting documents (if collection exists)
        try:
            for term in query_terms:
                results = self.embedding_manager.search_similar(
                    self.supporting_collection,
                    term,
                    n_results
                )
                
                formatted = self._format_results(results, 'supporting')
                all_results.extend(formatted)
                
        except Exception as e:
            logger.debug(f"Supporting docs search skipped: {str(e)}")
        
        # Remove duplicates
        unique_results = self._deduplicate_results(all_results)
        
        logger.info(f"Retrieved {len(unique_results)} unique chunks from tender/supporting docs")
        return unique_results[:n_results * 2]  # Limit total results
    
    def retrieve_from_is_codes(self, query_terms: List[str], n_results: int = 5) -> List[Dict]:
        """
        Retrieve relevant chunks from IS code embeddings
        
        Args:
            query_terms: List of words/phrases to search for
            n_results: Number of results per query term
             
        Returns:
            List of relevant IS code chunks
        """
        all_results = []
        
        for term in query_terms:
            try:
                results = self.embedding_manager.search_similar(
                    self.is_code_collection,
                    term,
                    n_results
                )
                
                formatted = self._format_results(results, 'is_code')
                all_results.extend(formatted)
                
            except Exception as e:
                logger.warning(f"IS Code search failed for '{term}': {str(e)}")
        
        # Remove duplicates
        unique_results = self._deduplicate_results(all_results)
        
        logger.info(f"Retrieved {len(unique_results)} unique chunks from IS Codes")
        return unique_results[:n_results * 2]  # Limit total results
    
    def retrieve_for_phrase(self, vague_phrase: str, context: str = "", 
                          n_results: int = 5) -> List[Dict]:
        """
        Retrieve relevant reference documents for a vague phrase
        (Backward compatibility method)
        
        Args:
            vague_phrase: The vague phrase to search for
            context: Additional context around the phrase
            n_results: Number of results to return
            
        Returns:
            List of relevant document chunks
        """
        query = f"{vague_phrase} {context}".strip()
        
        # Try IS codes first
        results = self.retrieve_from_is_codes([query], n_results)
        
        return results
    
    def _format_results(self, results: Dict, source_type: str) -> List[Dict]:
        """
        Format search results into standardized format
        
        Args:
            results: Raw results from ChromaDB
            source_type: Type of source ('tender', 'is_code', 'supporting')
            
        Returns:
            List of formatted result dictionaries
        """
        formatted_results = []
        
        if results and 'documents' in results and results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i] if 'metadatas' in results else {}
                metadata['source_type'] = source_type
                
                formatted_results.append({
                    'text': doc,
                    'metadata': metadata,
                    'distance': results['distances'][0][i] if 'distances' in results else None,
                    'id': results['ids'][0][i] if 'ids' in results else None,
                    'source_type': source_type
                })
        
        return formatted_results
    
    def _deduplicate_results(self, results: List[Dict]) -> List[Dict]:
        """
        Remove duplicate results based on ID
        
        Args:
            results: List of result dictionaries
            
        Returns:
            Deduplicated list
        """
        seen_ids = set()
        unique_results = []
        
        for result in results:
            result_id = result.get('id')
            if result_id and result_id not in seen_ids:
                seen_ids.add(result_id)
                unique_results.append(result)
            elif not result_id:
                # Include results without ID
                unique_results.append(result)
        
        return unique_results
    
    def check_collection_status(self) -> Dict:
        """
        Check status of all collections
        
        Returns:
            Dictionary with collection status
        """
        status = {}
        
        for collection_name in [self.tender_collection, self.is_code_collection, 
                               self.supporting_collection]:
            stats = self.embedding_manager.get_collection_stats(collection_name)
            status[collection_name] = {
                'exists': stats['exists'],
                'count': stats['count']
            }
        
        return status
    
    def get_best_reference_document(self, results: List[Dict]) -> Optional[Dict]:
        """
        Get the most relevant reference document from results
        
        Args:
            results: List of retrieval results
            
        Returns:
            Best matching document or None
        """
        if not results:
            return None
        
        # Sort by distance (lower is better)
        sorted_results = sorted(
            results,
            key=lambda x: x.get('distance', float('inf'))
        )
        
        return sorted_results[0]


class TenderDocumentStore:
    """Store for tender documents"""
    
    def __init__(self, embedding_manager):
        self.embedding_manager = embedding_manager
        self.collection_name = "tender_documents"
    
    def initialize(self, reset: bool = False):
        """Initialize tender document collection"""
        self.embedding_manager.create_collection(self.collection_name, reset=reset)
    
    def add_tender_chunks(self, chunks: List[Dict]):
        """Add tender document chunks to the store"""
        self.embedding_manager.add_documents_to_collection(
            self.collection_name,
            chunks
        )
        logger.info(f"Added {len(chunks)} chunks to tender collection")


class ISCodeDocumentStore:
    """Store for IS Code documents"""
    
    def __init__(self, embedding_manager):
        self.embedding_manager = embedding_manager
        self.collection_name = "is_code_documents"
    
    def initialize(self, reset: bool = False):
        """Initialize IS Code collection"""
        self.embedding_manager.create_collection(self.collection_name, reset=reset)
        logger.info(f"Initialized IS Code collection (reset={reset})")
    
    def add_is_code_chunks(self, chunks: List[Dict]):
        """Add IS Code chunks to the store"""
        self.embedding_manager.add_documents_to_collection(
            self.collection_name,
            chunks
        )
        logger.info(f"Added {len(chunks)} chunks to IS Code collection")
    
    def check_embeddings_exist(self) -> bool:
        """Check if IS Code embeddings already exist"""
        stats = self.embedding_manager.get_collection_stats(self.collection_name)
        return stats['exists'] and stats['count'] > 0


if __name__ == "__main__":
    from ..embeddings.create_embeddings import EmbeddingManager
    
    # Test the retriever
    manager = EmbeddingManager()
    retriever = RAGRetriever(manager)
    
    # Check collection status
    status = retriever.check_collection_status()
    print("Collection Status:")
    for name, info in status.items():
        print(f"  {name}: {'✅' if info['exists'] else '❌'} ({info['count']} chunks)")