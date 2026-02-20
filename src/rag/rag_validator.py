# """
# RAG Validation Agent - UPDATED FOR MTP V2 with Groq Kimi AI
# Two-stage RAG validation:
# 1. First RAG: Search tender + supporting docs, ask Groq if still ambiguous
# 2. Second RAG: Search IS code embeddings, get clear replacement
# """

# from groq import Groq
# from typing import Dict, List, Optional, Tuple
# import json
# import logging

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)


# class RAGValidator:
#     """Two-stage RAG validation for ambiguous chunks using Groq Kimi AI"""
    
#     def __init__(self, api_key: str, retriever, model_name: str = "moonshotai/kimi-k2-instruct"):
#         """
#         Initialize RAG validator
        
#         Args:
#             api_key: Groq API key
#             retriever: RAGRetriever instance
#             model_name: Groq model to use (kimi-k2-instruct - 60 RPM)
#         """
#         self.client = Groq(api_key=api_key)
#         self.model_name = model_name
#         self.retriever = retriever
        
#         logger.info(f"Initialized RAGValidator with Groq {model_name}")
#         logger.info(f"Rate limit: 60 requests/minute")
    
#     def first_rag_validation(self, flagged_chunk: Dict) -> Tuple[bool, Dict]:
#         """
#         First RAG validation: Search tender + supporting docs
        
#         Steps:
#         1. Extract ambiguous words from flagged chunk
#         2. RAG search in tender + supporting documents
#         3. Ask Gemini: "Is it still ambiguous after considering context?"
#         4. If NO -> remove from flagged, return (False, result)
#         5. If YES -> continue to second RAG, return (True, result)
        
#         Args:
#             flagged_chunk: Chunk flagged as vague
            
#         Returns:
#             Tuple of (still_ambiguous, validation_result)
#         """
#         chunk_text = flagged_chunk['text']
        
#         # Extract ambiguous words
#         ambiguous_words = self._extract_ambiguous_words(flagged_chunk)
        
#         logger.info(f"First RAG: Validating chunk {flagged_chunk['chunk_id']}")
#         logger.info(f"Ambiguous words: {ambiguous_words}")
        
#         # RAG search in tender documents
#         retrieved_context = self.retriever.retrieve_from_tender_docs(
#             ambiguous_words,
#             n_results=5
#         )
        
#         # Ask Kimi (via Groq) if still ambiguous
#         still_ambiguous, kimi_response = self._ask_groq_still_ambiguous(
#             chunk_text,
#             ambiguous_words,
#             retrieved_context
#         )
        
#         result = {
#             'chunk_id': flagged_chunk['chunk_id'],
#             'chunk_text': chunk_text,
#             'ambiguous_words': ambiguous_words,
#             'retrieved_chunks_count': len(retrieved_context),
#             'retrieved_context': retrieved_context,
#             'still_ambiguous': still_ambiguous,
#             'kimi_reasoning': kimi_response,
#             'validation_stage': 'first_rag'
#         }
        
#         if still_ambiguous:
#             logger.info(f"✅ First RAG: Chunk {flagged_chunk['chunk_id']} STILL AMBIGUOUS - proceeding to second RAG")
#         else:
#             logger.info(f"❌ First RAG: Chunk {flagged_chunk['chunk_id']} NOT AMBIGUOUS - removing from flagged")
        
#         return still_ambiguous, result
    
#     def second_rag_validation(self, chunk_data: Dict) -> Dict:
#         """
#         Second RAG validation: Search IS code embeddings
        
#         Steps:
#         1. Use ambiguous words from first RAG
#         2. RAG search in IS code embeddings
#         3. Send chunk + ambiguous words + IS code context to Gemini
#         4. Ask Gemini to recommend clear replacement text
#         5. Return recommendation with IS code reference
        
#         Args:
#             chunk_data: Data from first RAG validation
            
#         Returns:
#             Recommendation result
#         """
#         chunk_text = chunk_data['chunk_text']
#         ambiguous_words = chunk_data['ambiguous_words']
        
#         logger.info(f"Second RAG: Getting IS code recommendations for {chunk_data['chunk_id']}")
        
#         # RAG search in IS code embeddings
#         is_code_context = self.retriever.retrieve_from_is_codes(
#             ambiguous_words,
#             n_results=5
#         )
        
#         # Ask Kimi (via Groq) for clear replacement
#         recommendation = self._get_groq_recommendation(
#             chunk_text,
#             ambiguous_words,
#             is_code_context
#         )
        
#         result = {
#             'chunk_id': chunk_data['chunk_id'],
#             'original_chunk': chunk_text,
#             'ambiguous_words': ambiguous_words,
#             'is_code_chunks_retrieved': len(is_code_context),
#             'is_code_context': is_code_context,
#             'recommended_replacement': recommendation['replacement_text'],
#             'is_code_reference': recommendation['is_code_reference'],
#             'explanation': recommendation['explanation'],
#             'specific_changes': recommendation['specific_changes'],
#             'validation_stage': 'second_rag'
#         }
        
#         logger.info(f"✅ Second RAG: Generated recommendation for {chunk_data['chunk_id']}")
#         logger.info(f"IS Code Reference: {recommendation['is_code_reference']}")
        
#         return result
    
#     def _extract_ambiguous_words(self, flagged_chunk: Dict) -> List[str]:
#         """
#         Extract ambiguous words that caused the chunk to be flagged
        
#         Args:
#             flagged_chunk: Flagged chunk dictionary
            
#         Returns:
#             List of ambiguous words/phrases
#         """
#         ambiguous_words = []
        
#         # Get keywords from rule-based
#         rule_keywords = flagged_chunk.get('rule_based', {}).get('matched_keywords', [])
#         ambiguous_words.extend(rule_keywords)
        
#         # Get phrases from Gemini
#         gemini_phrases = flagged_chunk.get('gemini_analysis', {}).get('vague_phrases', [])
#         ambiguous_words.extend(gemini_phrases)
        
#         # Remove duplicates
#         ambiguous_words = list(set(ambiguous_words))
        
#         return ambiguous_words
    
#     def _ask_groq_still_ambiguous(self, chunk_text: str, ambiguous_words: List[str],
#                                    context_chunks: List[Dict]) -> Tuple[bool, Dict]:
#         """
#         Ask Groq Kimi AI if chunk is still ambiguous after considering context
        
#         Args:
#             chunk_text: Original chunk text
#             ambiguous_words: Ambiguous words identified
#             context_chunks: Retrieved context from tender docs
            
#         Returns:
#             Tuple of (still_ambiguous: bool, groq_response: Dict)
#         """
#         # Format context
#         context_str = "\n\n".join([
#             f"Context {i+1} (from {chunk.get('metadata', {}).get('filename', 'document')}):\n{chunk.get('text', '')}"
#             for i, chunk in enumerate(context_chunks)
#         ])
        
#         prompt = f"""You are analyzing a tender document for ambiguous language.

# ORIGINAL CHUNK:
# "{chunk_text}"

# AMBIGUOUS WORDS IDENTIFIED:
# {', '.join(ambiguous_words)}

# CONTEXT FROM TENDER & SUPPORTING DOCUMENTS:
# {context_str if context_str else "No additional context found."}

# QUESTION: After considering the context from the tender and supporting documents, is this chunk STILL AMBIGUOUS?

# Criteria for "still ambiguous":
# - The ambiguous words remain unclear even with context
# - The context doesn't provide specific definitions or clarifications
# - The language is still subjective or open to interpretation

# Respond in JSON format:
# {{
#     "still_ambiguous": true/false,
#     "reasoning": "Explanation of why it is or isn't still ambiguous",
#     "context_helped": true/false,
#     "clarified_words": ["word1", "word2"] (if any were clarified by context)
# }}"""
        
#         try:
#             response = self.client.chat.completions.create(
#                 model=self.model_name,
#                 messages=[
#                     {
#                         "role": "system",
#                         "content": "You are an expert in analyzing tender documents. Always respond with valid JSON."
#                     },
#                     {
#                         "role": "user",
#                         "content": prompt
#                     }
#                 ],
#                 temperature=0.3,
#                 max_tokens=512
#             )
            
#             response_text = response.choices[0].message.content.strip()
            
#             # Parse JSON
#             if "```json" in response_text:
#                 response_text = response_text.split("```json")[1].split("```")[0].strip()
#             elif "```" in response_text:
#                 response_text = response_text.split("```")[1].split("```")[0].strip()
            
#             result = json.loads(response_text)
#             still_ambiguous = result.get('still_ambiguous', True)
            
#             return still_ambiguous, result
            
#         except Exception as e:
#             logger.error(f"Error in Groq validation: {str(e)}")
#             # Default to still ambiguous on error
#             return True, {
#                 'still_ambiguous': True,
#                 'reasoning': f'Error during validation: {str(e)}',
#                 'context_helped': False,
#                 'clarified_words': []
#             }
    
#     def _get_groq_recommendation(self, chunk_text: str, ambiguous_words: List[str],
#                                   is_code_chunks: List[Dict]) -> Dict:
#         """
#         Get Groq's recommendation for clear replacement using IS codes
        
#         Args:
#             chunk_text: Original chunk text
#             ambiguous_words: Ambiguous words
#             is_code_chunks: Retrieved IS code context
            
#         Returns:
#             Dictionary with recommendation
#         """
#         # Format IS code context
#         is_context_str = "\n\n".join([
#             f"IS Code Excerpt {i+1}:\n{chunk.get('text', '')}\nSource: {chunk.get('metadata', {}).get('filename', 'Unknown')}"
#             for i, chunk in enumerate(is_code_chunks)
#         ])
        
#         prompt = f"""You are an expert in Indian construction standards and specifications.

# ORIGINAL AMBIGUOUS TEXT:
# "{chunk_text}"

# AMBIGUOUS WORDS TO REPLACE:
# {', '.join(ambiguous_words)}

# RELEVANT IS CODE CONTEXT:
# {is_context_str if is_context_str else "No IS Code context found."}

# TASK: Provide a clear, non-ambiguous replacement text that:
# 1. Replaces vague terms with specific IS Code references
# 2. Uses measurable, objective language
# 3. Maintains the original intent
# 4. References specific IS Code clauses when available

# Respond in JSON format:
# {{
#     "replacement_text": "The complete rewritten sentence with clarity",
#     "is_code_reference": "Specific IS Code(s) referenced (e.g., IS 456:2000 Clause 15.2)",
#     "specific_changes": [
#         "Change 1: Replaced 'quality materials' with 'aggregates conforming to IS 383:2016'",
#         "Change 2: ..."
#     ],
#     "explanation": "Brief explanation of how the changes improve clarity"
# }}"""
        
#         try:
#             response = self.client.chat.completions.create(
#                 model=self.model_name,
#                 messages=[
#                     {
#                         "role": "system",
#                         "content": "You are an expert in Indian construction standards. Always respond with valid JSON."
#                     },
#                     {
#                         "role": "user",
#                         "content": prompt
#                     }
#                 ],
#                 temperature=0.3,
#                 max_tokens=1024
#             )
            
#             response_text = response.choices[0].message.content.strip()
            
#             # Parse JSON
#             if "```json" in response_text:
#                 response_text = response_text.split("```json")[1].split("```")[0].strip()
#             elif "```" in response_text:
#                 response_text = response_text.split("```")[1].split("```")[0].strip()
            
#             result = json.loads(response_text)
            
#             # Validate required fields
#             if 'replacement_text' not in result:
#                 result['replacement_text'] = chunk_text
#             if 'is_code_reference' not in result:
#                 result['is_code_reference'] = 'No specific IS Code found'
#             if 'specific_changes' not in result:
#                 result['specific_changes'] = []
#             if 'explanation' not in result:
#                 result['explanation'] = 'Unable to generate explanation'
            
#             return result
            
#         except Exception as e:
#             logger.error(f"Error getting recommendation: {str(e)}")
#             return {
#                 'replacement_text': chunk_text,
#                 'is_code_reference': 'Error: Unable to retrieve IS Code',
#                 'specific_changes': [],
#                 'explanation': f'Error: {str(e)}'
#             }
    
#     def validate_batch(self, flagged_chunks: List[Dict]) -> Dict:
#         """
#         Validate batch of flagged chunks through two-stage RAG
        
#         Args:
#             flagged_chunks: List of chunks flagged as vague
            
#         Returns:
#             Dictionary with:
#             - chunks_cleared: Chunks no longer ambiguous after first RAG
#             - final_recommendations: Chunks with IS code recommendations
#         """
#         chunks_cleared = []
#         chunks_needing_second_rag = []
#         final_recommendations = []
        
#         logger.info(f"Starting RAG validation for {len(flagged_chunks)} flagged chunks")
        
#         # First RAG validation
#         for chunk in flagged_chunks:
#             still_ambiguous, first_rag_result = self.first_rag_validation(chunk)
            
#             if not still_ambiguous:
#                 chunks_cleared.append(first_rag_result)
#             else:
#                 chunks_needing_second_rag.append(first_rag_result)
        
#         logger.info(f"First RAG complete: {len(chunks_cleared)} cleared, {len(chunks_needing_second_rag)} need second RAG")
        
#         # Second RAG validation for remaining chunks
#         for chunk_data in chunks_needing_second_rag:
#             recommendation = self.second_rag_validation(chunk_data)
#             final_recommendations.append(recommendation)
        
#         logger.info(f"Second RAG complete: {len(final_recommendations)} recommendations generated")
        
#         return {
#             'total_flagged': len(flagged_chunks),
#             'chunks_cleared_by_context': chunks_cleared,
#             'chunks_still_ambiguous': len(chunks_needing_second_rag),
#             'final_recommendations': final_recommendations,
#             'cleared_count': len(chunks_cleared),
#             'recommendation_count': len(final_recommendations)
#         }


# if __name__ == "__main__":
#     import os
#     from dotenv import load_dotenv
    
#     load_dotenv()
#     api_key = os.getenv('GROQ_API_KEY')
    
#     if api_key:
#         print("RAG Validator initialized successfully")
#         print("Ready for two-stage validation workflow")
#     else:
#         print("Set GEMINI_API_KEY in .env file")


"""
RAG Validation Agent - UPDATED FOR MTP V2 with Groq Kimi AI
Two-stage RAG validation:
1. First RAG: Search tender + supporting docs, ask Groq if still ambiguous
2. Second RAG: Search IS code embeddings, get clear replacement
"""

from groq import Groq
from typing import Dict, List, Optional, Tuple
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RAGValidator:
    """Two-stage RAG validation for ambiguous chunks using Groq Kimi AI"""
    
    def __init__(self, api_key: str, retriever, model_name: str = "moonshotai/kimi-k2-instruct"):
        """
        Initialize RAG validator
        
        Args:
            api_key: Groq API key
            retriever: RAGRetriever instance
            model_name: Groq model to use (kimi-k2-instruct - 60 RPM)
        """
        self.client = Groq(api_key=api_key)
        self.model_name = model_name
        self.retriever = retriever
        
        logger.info(f"Initialized RAGValidator with Groq {model_name}")
        logger.info(f"Rate limit: 60 requests/minute")
    
    def first_rag_validation(self, flagged_chunk: Dict) -> Tuple[bool, Dict]:
        """
        First RAG validation: Search tender + supporting docs
        
        Steps:
        1. Extract ambiguous words from flagged chunk
        2. RAG search in tender + supporting documents
        3. Ask Kimi: "Is it still ambiguous after considering context?"
        4. If NO -> remove from flagged, return (False, result)
        5. If YES -> continue to second RAG, return (True, result)
        
        Args:
            flagged_chunk: Chunk flagged as vague
            
        Returns:
            Tuple of (still_ambiguous, validation_result)
        """
        chunk_text = flagged_chunk['text']
        
        # Extract ambiguous words
        ambiguous_words = self._extract_ambiguous_words(flagged_chunk)
        
        logger.info(f"First RAG: Validating chunk {flagged_chunk['chunk_id']}")
        logger.info(f"Ambiguous words: {ambiguous_words}")
        
        # RAG search in tender documents
        logger.info(f"Searching tender docs with {len(ambiguous_words)} ambiguous words")
        retrieved_context = self.retriever.retrieve_from_tender_docs(
            ambiguous_words,
            n_results=5
        )
        logger.info(f"Retrieved {len(retrieved_context)} chunks from tender documents")
        
        if len(retrieved_context) == 0:
            logger.warning("⚠️  No chunks retrieved from tender documents! Check if tender embeddings exist.")
        else:
            logger.info(f"Sample retrieved chunk: {retrieved_context[0].get('text', '')[:100]}...")
        
        # Ask Kimi (via Groq) if still ambiguous
        still_ambiguous, kimi_response = self._ask_groq_still_ambiguous(
            chunk_text,
            ambiguous_words,
            retrieved_context
        )
        
        result = {
            'chunk_id': flagged_chunk['chunk_id'],
            'chunk_text': chunk_text,
            'ambiguous_words': ambiguous_words,
            'retrieved_chunks_count': len(retrieved_context),
            'retrieved_context': retrieved_context,
            'still_ambiguous': still_ambiguous,
            'kimi_reasoning': kimi_response,
            'validation_stage': 'first_rag'
        }
        
        if still_ambiguous:
            logger.info(f"✅ First RAG: Chunk {flagged_chunk['chunk_id']} STILL AMBIGUOUS - proceeding to second RAG")
        else:
            logger.info(f"❌ First RAG: Chunk {flagged_chunk['chunk_id']} NOT AMBIGUOUS - cleared by context")
        
        return still_ambiguous, result
    
    def second_rag_validation(self, chunk_data: Dict) -> Dict:
        """
        Second RAG validation: Search IS code embeddings and extract recommendations
        
        Steps:
        1. Use ambiguous words from first RAG
        2. RAG search in IS code embeddings (get top 5-10 chunks)
        3. Extract specific text from retrieved IS Code chunks
        4. Build recommendation directly from IS Code text
        5. Return recommendation with IS code reference from retrieved chunks
        
        Args:
            chunk_data: Data from first RAG validation
            
        Returns:
            Recommendation result
        """
        chunk_text = chunk_data['chunk_text']
        ambiguous_words = chunk_data['ambiguous_words']
        
        logger.info(f"Second RAG: Getting IS code recommendations for {chunk_data['chunk_id']}")
        
        # RAG search in IS code embeddings - get more chunks for better coverage
        is_code_context = self.retriever.retrieve_from_is_codes(
            ambiguous_words,
            n_results=10  # Increased to get better coverage
        )
        
        # Build recommendation directly from retrieved IS Code chunks
        recommendation = self._build_recommendation_from_is_codes(
            chunk_text,
            ambiguous_words,
            is_code_context
        )
        
        result = {
            'chunk_id': chunk_data['chunk_id'],
            'original_chunk': chunk_text,
            'ambiguous_words': ambiguous_words,
            'is_code_chunks_retrieved': len(is_code_context),
            'is_code_context': is_code_context,
            'recommended_replacement': recommendation['replacement_text'],
            'is_code_reference': recommendation['is_code_reference'],
            'is_code_source_files': recommendation['source_files'],
            'explanation': recommendation['explanation'],
            'specific_changes': recommendation['specific_changes'],
            'validation_stage': 'second_rag'
        }
        
        logger.info(f"✅ Second RAG: Generated recommendation for {chunk_data['chunk_id']}")
        logger.info(f"IS Code Reference: {recommendation['is_code_reference']}")
        logger.info(f"Source Files: {', '.join(recommendation['source_files'])}")
        
        return result
    
    def _build_recommendation_from_is_codes(self, chunk_text: str, ambiguous_words: List[str],
                                            is_code_chunks: List[Dict]) -> Dict:
        """
        Build recommendation directly from retrieved IS Code chunks (RAG-based approach)
        
        Instead of using LLM to generate text, we extract and combine relevant
        specifications directly from the retrieved IS Code chunks.
        
        Args:
            chunk_text: Original chunk text
            ambiguous_words: Ambiguous words to replace
            is_code_chunks: Retrieved IS code chunks
            
        Returns:
            Dictionary with recommendation built from IS Code text
        """
        if not is_code_chunks:
            return {
                'replacement_text': chunk_text,
                'is_code_reference': 'No IS Code found',
                'source_files': [],
                'specific_changes': ['No IS Code chunks retrieved'],
                'explanation': 'No relevant IS Code standards found in database'
            }
        
        # Extract IS Code references and source files from retrieved chunks
        is_code_refs = set()
        source_files = set()
        relevant_specs = []
        
        for chunk in is_code_chunks:
            metadata = chunk.get('metadata', {})
            
            # Get source file name
            filename = metadata.get('filename', 'Unknown')
            source_files.add(filename)
            
            # Extract IS Code number from filename or text
            is_code_num = self._extract_is_code_number(filename, chunk.get('text', ''))
            if is_code_num:
                is_code_refs.add(is_code_num)
            
            # Extract relevant specifications from chunk text
            chunk_text_content = chunk.get('text', '')
            specs = self._extract_specifications(chunk_text_content, ambiguous_words)
            relevant_specs.extend(specs)
        
        # Build replacement text from extracted specifications
        replacement_parts = []
        
        # Group specifications by type
        material_specs = [s for s in relevant_specs if any(word in s.lower() for word in ['material', 'aggregate', 'concrete', 'cement', 'steel'])]
        quality_specs = [s for s in relevant_specs if any(word in s.lower() for word in ['grade', 'quality', 'strength', 'standard'])]
        measurement_specs = [s for s in relevant_specs if any(word in s.lower() for word in ['mpa', 'mm', 'kg', 'percentage', '%'])]
        
        # Build replacement text from actual IS Code content
        if material_specs:
            replacement_parts.extend(material_specs[:2])  # Top 2 material specs
        if quality_specs:
            replacement_parts.extend(quality_specs[:2])  # Top 2 quality specs
        if measurement_specs:
            replacement_parts.extend(measurement_specs[:1])  # Top 1 measurement spec
        
        # If we have extracted specs, build replacement text
        if replacement_parts:
            # Combine parts into coherent replacement
            replacement_text = self._combine_specifications(chunk_text, replacement_parts, list(is_code_refs))
        else:
            # Fallback: use first retrieved chunk as basis
            first_chunk_text = is_code_chunks[0].get('text', '')[:300]
            replacement_text = f"As per {', '.join(is_code_refs) if is_code_refs else 'IS Code'}: {first_chunk_text}..."
        
        # Build IS Code reference string with source files
        is_code_reference = ', '.join(sorted(is_code_refs)) if is_code_refs else 'IS Code (see source files)'
        
        # Track specific changes made
        specific_changes = []
        for word in ambiguous_words:
            if word.lower() in chunk_text.lower():
                specific_changes.append(f"Replaced '{word}' with specific IS Code requirements from {is_code_reference}")
        
        # Add source file information to changes
        if source_files:
            specific_changes.append(f"Based on specifications from: {', '.join(sorted(source_files))}")
        
        return {
            'replacement_text': replacement_text,
            'is_code_reference': is_code_reference,
            'source_files': list(sorted(source_files)),
            'specific_changes': specific_changes,
            'explanation': f'Replaced ambiguous terms with specific requirements from {len(is_code_chunks)} IS Code sections retrieved from {len(source_files)} standard documents'
        }
    
    def _extract_is_code_number(self, filename: str, text: str) -> str:
        """
        Extract IS Code number from filename or text
        
        Args:
            filename: Source filename
            text: Chunk text
            
        Returns:
            IS Code number (e.g., "IS 456:2000")
        """
        import re
        
        # Try to extract from filename first (e.g., "IS_456_2000.pdf" -> "IS 456:2000")
        filename_patterns = [
            r'IS[_\s]?(\d+)[_\s]?(\d{4})',  # IS_456_2000 or IS 456 2000
            r'IS[_\s]?(\d+)',                 # IS_456 or IS 456
        ]
        
        for pattern in filename_patterns:
            match = re.search(pattern, filename, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:
                    return f"IS {match.group(1)}:{match.group(2)}"
                else:
                    return f"IS {match.group(1)}"
        
        # Try to extract from text (e.g., "IS 456:2000", "IS 383-2016")
        text_patterns = [
            r'IS\s+(\d+)\s*:\s*(\d{4})',     # IS 456:2000
            r'IS\s+(\d+)\s*-\s*(\d{4})',     # IS 456-2000
            r'IS\s+(\d+)\s+(\d{4})',         # IS 456 2000
            r'IS\s+(\d+)',                    # IS 456
        ]
        
        for pattern in text_patterns:
            match = re.search(pattern, text)
            if match:
                if len(match.groups()) == 2:
                    return f"IS {match.group(1)}:{match.group(2)}"
                else:
                    return f"IS {match.group(1)}"
        
        return ""
    
    def _extract_specifications(self, text: str, ambiguous_words: List[str]) -> List[str]:
        """
        Extract relevant specifications from IS Code text
        
        Args:
            text: IS Code chunk text
            ambiguous_words: Words to find specifications for
            
        Returns:
            List of specification strings
        """
        import re
        
        specs = []
        
        # Split text into sentences
        sentences = re.split(r'[.!?]+', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:  # Skip very short fragments
                continue
            
            # Check if sentence contains specifications (measurable criteria)
            has_spec_indicators = any([
                'shall' in sentence.lower(),
                'must' in sentence.lower(),
                'grade' in sentence.lower(),
                'mpa' in sentence.lower(),
                'mm' in sentence.lower(),
                'conform' in sentence.lower(),
                'standard' in sentence.lower(),
                'specification' in sentence.lower(),
                'requirement' in sentence.lower(),
                re.search(r'\d+\s*(mm|mpa|kg|%|percentage)', sentence.lower()),
            ])
            
            if has_spec_indicators:
                # Clean up sentence
                cleaned = sentence.strip()
                if cleaned and len(cleaned) > 30:  # Ensure meaningful length
                    specs.append(cleaned)
        
        return specs[:10]  # Return top 10 specifications
    
    def _combine_specifications(self, original_text: str, spec_parts: List[str], 
                                is_codes: List[str]) -> str:
        """
        Combine extracted specifications into coherent replacement text
        
        Args:
            original_text: Original ambiguous text
            spec_parts: List of specification strings from IS Codes
            is_codes: List of IS Code numbers
            
        Returns:
            Combined replacement text
        """
        # Start with IS Code reference
        if is_codes:
            intro = f"As per {', '.join(is_codes)}: "
        else:
            intro = "As per IS Code standards: "
        
        # Combine specifications
        if len(spec_parts) == 1:
            replacement = intro + spec_parts[0]
        elif len(spec_parts) == 2:
            replacement = intro + spec_parts[0] + "; " + spec_parts[1]
        else:
            # For 3+ specs, combine first few
            replacement = intro + spec_parts[0] + "; " + spec_parts[1]
            if len(spec_parts) > 2:
                replacement += "; " + spec_parts[2]
        
        # Ensure reasonable length (not too long)
        if len(replacement) > 500:
            replacement = replacement[:497] + "..."
        
        return replacement
    
    def _extract_ambiguous_words(self, flagged_chunk: Dict) -> List[str]:
        """
        Extract ambiguous words that caused the chunk to be flagged
        
        Args:
            flagged_chunk: Flagged chunk dictionary
            
        Returns:
            List of ambiguous words/phrases
        """
        ambiguous_words = []
        
        # Get keywords from rule-based
        rule_keywords = flagged_chunk.get('rule_based', {}).get('matched_keywords', [])
        ambiguous_words.extend(rule_keywords)
        
        # Get phrases from Gemini
        gemini_phrases = flagged_chunk.get('gemini_analysis', {}).get('vague_phrases', [])
        ambiguous_words.extend(gemini_phrases)
        
        # Remove duplicates
        ambiguous_words = list(set(ambiguous_words))
        
        return ambiguous_words
    
    def _ask_groq_still_ambiguous(self, chunk_text: str, ambiguous_words: List[str],
                                   context_chunks: List[Dict]) -> Tuple[bool, Dict]:
        """
        Ask Groq Kimi AI if chunk is still ambiguous after considering context
        
        Args:
            chunk_text: Original chunk text
            ambiguous_words: Ambiguous words identified
            context_chunks: Retrieved context from tender docs
            
        Returns:
            Tuple of (still_ambiguous: bool, groq_response: Dict)
        """
        # Format context
        context_str = "\n\n".join([
            f"Context {i+1} (from {chunk.get('metadata', {}).get('filename', 'document')}):\n{chunk.get('text', '')}"
            for i, chunk in enumerate(context_chunks)
        ])
        
        prompt = f"""You are analyzing a tender document for ambiguous language.

ORIGINAL CHUNK:
"{chunk_text}"

AMBIGUOUS WORDS IDENTIFIED:
{', '.join(ambiguous_words)}

CONTEXT FROM TENDER & SUPPORTING DOCUMENTS:
{context_str if context_str else "No additional context found."}

QUESTION: After considering the context from the tender and supporting documents, is this chunk STILL AMBIGUOUS?

Criteria for "still ambiguous":
- The ambiguous words remain unclear even with context
- The context doesn't provide specific definitions or clarifications
- The language is still subjective or open to interpretation

Respond in JSON format:
{{
    "still_ambiguous": true/false,
    "reasoning": "Explanation of why it is or isn't still ambiguous",
    "context_helped": true/false,
    "clarified_words": ["word1", "word2"] (if any were clarified by context)
}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert in analyzing tender documents. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=512
            )
            
            response_text = response.choices[0].message.content.strip()
            
            # Parse JSON
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(response_text)
            still_ambiguous = result.get('still_ambiguous', True)
            
            return still_ambiguous, result
            
        except Exception as e:
            logger.error(f"Error in Groq validation: {str(e)}")
            # Default to still ambiguous on error
            return True, {
                'still_ambiguous': True,
                'reasoning': f'Error during validation: {str(e)}',
                'context_helped': False,
                'clarified_words': []
            }
    
    def _get_groq_recommendation(self, chunk_text: str, ambiguous_words: List[str],
                                  is_code_chunks: List[Dict]) -> Dict:
        """
        Get Groq's recommendation for clear replacement using IS codes
        
        Args:
            chunk_text: Original chunk text
            ambiguous_words: Ambiguous words
            is_code_chunks: Retrieved IS code context
            
        Returns:
            Dictionary with recommendation
        """
        # Format IS code context
        is_context_str = "\n\n".join([
            f"IS Code Excerpt {i+1}:\n{chunk.get('text', '')}\nSource: {chunk.get('metadata', {}).get('filename', 'Unknown')}"
            for i, chunk in enumerate(is_code_chunks)
        ])
        
        prompt = f"""You are an expert in Indian construction standards and specifications.

ORIGINAL AMBIGUOUS TEXT:
"{chunk_text}"

AMBIGUOUS WORDS TO REPLACE:
{', '.join(ambiguous_words)}

RELEVANT IS CODE CONTEXT:
{is_context_str if is_context_str else "No IS Code context found."}

TASK: Provide a clear, non-ambiguous replacement text that:
1. Replaces vague terms with specific IS Code references
2. Uses measurable, objective language
3. Maintains the original intent
4. References specific IS Code clauses when available

Respond in JSON format:
{{
    "replacement_text": "The complete rewritten sentence with clarity",
    "is_code_reference": "Specific IS Code(s) referenced (e.g., IS 456:2000 Clause 15.2)",
    "specific_changes": [
        "Change 1: Replaced 'quality materials' with 'aggregates conforming to IS 383:2016'",
        "Change 2: ..."
    ],
    "explanation": "Brief explanation of how the changes improve clarity"
}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert in Indian construction standards. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1024
            )
            
            response_text = response.choices[0].message.content.strip()
            
            # Parse JSON
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(response_text)
            
            # Validate required fields
            if 'replacement_text' not in result:
                result['replacement_text'] = chunk_text
            if 'is_code_reference' not in result:
                result['is_code_reference'] = 'No specific IS Code found'
            if 'specific_changes' not in result:
                result['specific_changes'] = []
            if 'explanation' not in result:
                result['explanation'] = 'Unable to generate explanation'
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting recommendation: {str(e)}")
            return {
                'replacement_text': chunk_text,
                'is_code_reference': 'Error: Unable to retrieve IS Code',
                'specific_changes': [],
                'explanation': f'Error: {str(e)}'
            }
    
    def validate_batch(self, flagged_chunks: List[Dict]) -> Dict:
        """
        Validate batch of flagged chunks through two-stage RAG
        
        Args:
            flagged_chunks: List of chunks flagged as vague
            
        Returns:
            Dictionary with:
            - chunks_cleared: Chunks no longer ambiguous after first RAG
            - final_recommendations: Chunks with IS code recommendations
        """
        chunks_cleared = []
        chunks_needing_second_rag = []
        final_recommendations = []
        
        logger.info(f"Starting RAG validation for {len(flagged_chunks)} flagged chunks")
        
        # First RAG validation
        for chunk in flagged_chunks:
            still_ambiguous, first_rag_result = self.first_rag_validation(chunk)
            
            if not still_ambiguous:
                chunks_cleared.append(first_rag_result)
            else:
                chunks_needing_second_rag.append(first_rag_result)
        
        logger.info(f"First RAG complete: {len(chunks_cleared)} cleared, {len(chunks_needing_second_rag)} need second RAG")
        
        # Second RAG validation for remaining chunks
        for chunk_data in chunks_needing_second_rag:
            recommendation = self.second_rag_validation(chunk_data)
            final_recommendations.append(recommendation)
        
        logger.info(f"Second RAG complete: {len(final_recommendations)} recommendations generated")
        
        return {
            'total_flagged': len(flagged_chunks),
            'chunks_cleared_by_context': chunks_cleared,
            'chunks_still_ambiguous': len(chunks_needing_second_rag),
            'final_recommendations': final_recommendations,
            'cleared_count': len(chunks_cleared),
            'recommendation_count': len(final_recommendations)
        }


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    api_key = os.getenv('GEMINI_API_KEY')
    
    if api_key:
        print("RAG Validator initialized successfully")
        print("Ready for two-stage validation workflow")
    else:
        print("Set GEMINI_API_KEY in .env file")