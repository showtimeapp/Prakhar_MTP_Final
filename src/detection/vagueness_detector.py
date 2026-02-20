"""
Vagueness Detector Module - UPDATED FOR MTP V2
Multi-step detection: Rule-based scoring + Groq Kimi AI scoring + Combined threshold
"""

from groq import Groq
from typing import Dict, List, Optional, Tuple
import json
import re
import logging
import time
from .qualifiers import VaguenessQualifiers, COMMON_ACRONYMS, KEYWORD_LIST

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VaguenessDetector:
    """Detect vague language using Rule-based + Groq Kimi AI with combined scoring"""
    
    def __init__(self, api_key: str, model_name: str = "moonshotai/kimi-k2-instruct", 
                 combined_threshold: float = 0.5, max_retries: int = 3):
        """
        Initialize vagueness detector
        
        Args:
            api_key: Groq API key
            model_name: Groq model to use (default: kimi-k2-instruct - 60 RPM)
            combined_threshold: Combined score threshold (default 0.5)
            max_retries: Maximum retry attempts
        """
        self.client = Groq(api_key=api_key)
        self.model_name = model_name
        
        logger.info(f"✅ Initialized VaguenessDetector with Groq model: {model_name}")
        logger.info(f"   Rate limit: 60 requests/minute (Kimi K2 Instruct)")
        
        self.qualifiers = VaguenessQualifiers()
        self.keyword_list = KEYWORD_LIST
        self.combined_threshold = combined_threshold
        self.max_retries = max_retries
    
    def calculate_rule_based_score(self, text: str) -> Tuple[float, List[str], Dict]:
        """
        Calculate rule-based vagueness score by matching keyword list
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (score, matched_keywords, match_details)
        """
        text_lower = text.lower()
        matched_keywords = []
        match_positions = {}
        
        # Check each keyword
        for keyword in self.keyword_list:
            keyword_lower = keyword.lower()
            if keyword_lower in text_lower:
                matched_keywords.append(keyword)
                # Find all occurrences
                positions = [m.start() for m in re.finditer(re.escape(keyword_lower), text_lower)]
                match_positions[keyword] = positions
        
        # Calculate score based on number of matches
        # Score formula: min(matches * 0.1, 1.0)
        match_count = len(matched_keywords)
        rule_score = min(match_count * 0.1, 1.0)
        
        match_details = {
            'matched_keywords': matched_keywords,
            'match_count': match_count,
            'match_positions': match_positions
        }
        
        return rule_score, matched_keywords, match_details
    
    def get_groq_score(self, text: str) -> Tuple[float, Dict]:
        """
        Get vagueness score from Groq Kimi AI (0 to 1)
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (groq_score, analysis_details)
        """
        prompt = f"""Analyze this text for vague, ambiguous language and provide a vagueness score from 0 to 1.

TEXT: "{text}"

Score Guidelines:
- 0.0 = Completely clear and specific
- 0.3 = Minor vagueness
- 0.5 = Moderate vagueness
- 0.7 = High vagueness
- 1.0 = Extremely vague

Classify vagueness into these categories:
1. Abstractness & Subjective Language
2. Ambiguous Modifiers & Comparative Phrases
3. Referent Ambiguity & Complex Noun Phrases
4. Open-Ended / Non-Verifiable Terms
5. Negative & Passive Structures

Respond in JSON format:
{{
    "vagueness_score": 0.0-1.0,
    "is_vague": true/false,
    "vague_phrases": ["phrase1", "phrase2"],
    "categories": ["category1", "category2"],
    "explanation": "Why this is vague",
    "severity": "low/medium/high"
}}"""
        
        for attempt in range(self.max_retries):
            try:
                # Use Groq chat completion API
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert in analyzing technical and contractual documents for vague, ambiguous language. Always respond with valid JSON."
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
                
                # Ensure score is in valid range
                groq_score = float(result.get('vagueness_score', 0.0))
                groq_score = max(0.0, min(1.0, groq_score))
                
                return groq_score, result
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    logger.warning(f"Groq error (attempt {attempt+1}): {str(e)[:100]}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Groq failed after {self.max_retries} attempts")
                    return 0.0, {
                        'vagueness_score': 0.0,
                        'is_vague': False,
                        'vague_phrases': [],
                        'categories': [],
                        'explanation': f'Error: {str(e)[:100]}',
                        'severity': 'unknown'
                    }
    
    def combine_scores(self, rule_score: float, groq_score: float) -> Tuple[float, bool]:
        """
        Combine rule-based and Groq scores
        
        Args:
            rule_score: Rule-based score (0-1)
            groq_score: Groq Kimi AI score (0-1)
            
        Returns:
            Tuple of (combined_score, is_vague)
        """
        # Weighted combination: 40% rule-based, 60% Groq AI
        combined_score = (0.4 * rule_score) + (0.6 * groq_score)
        
        # Flag as vague if combined score exceeds threshold
        is_vague = combined_score >= self.combined_threshold
        
        return combined_score, is_vague
    
    def highlight_vague_words(self, text: str, matched_keywords: List[str], 
                             gemini_phrases: List[str]) -> str:
        """
        Highlight vague words/phrases in text
        
        Args:
            text: Original text
            matched_keywords: Keywords matched by rule-based
            gemini_phrases: Phrases identified by Gemini
            
        Returns:
            Text with highlighted vague parts
        """
        all_phrases = list(set(matched_keywords + gemini_phrases))
        highlighted = text
        
        for phrase in all_phrases:
            # Case-insensitive replacement with **highlighting**
            pattern = re.compile(re.escape(phrase), re.IGNORECASE)
            highlighted = pattern.sub(f"**{phrase}**", highlighted)
        
        return highlighted
    
    def detect_vagueness_in_chunk(self, chunk: Dict, chunk_id: int = 0) -> Dict:
        """
        Multi-step vagueness detection for a chunk
        
        Steps:
        1. Rule-based scoring
        2. Groq Kimi AI scoring  
        3. Combine scores
        4. Flag if exceeds threshold
        5. Highlight vague words
        
        Args:
            chunk: Chunk dictionary with 'text' key
            chunk_id: ID of the chunk
            
        Returns:
            Detection result dictionary
        """
        text = chunk.get('text', '')
        
        # Step 1: Rule-based scoring
        logger.debug(f"Chunk {chunk_id}: Rule-based scoring...")
        rule_score, matched_keywords, rule_details = self.calculate_rule_based_score(text)
        
        # Step 2: Groq Kimi AI scoring
        logger.debug(f"Chunk {chunk_id}: Groq Kimi AI scoring...")
        groq_score, groq_analysis = self.get_groq_score(text)
        
        # Step 3: Combine scores
        combined_score, is_vague = self.combine_scores(rule_score, groq_score)
        
        # Step 4: Highlight vague words if flagged
        highlighted_text = text
        if is_vague:
            groq_phrases = groq_analysis.get('vague_phrases', [])
            highlighted_text = self.highlight_vague_words(text, matched_keywords, groq_phrases)
        
        # Compile result
        result = {
            'chunk_id': chunk_id,
            'text': text,
            'highlighted_text': highlighted_text,
            'is_vague': is_vague,
            'combined_score': combined_score,
            'threshold': self.combined_threshold,
            'rule_based': {
                'score': rule_score,
                'matched_keywords': matched_keywords,
                'match_count': rule_details['match_count'],
                'details': rule_details
            },
            'groq_analysis': {
                'score': groq_score,
                'is_vague': groq_analysis.get('is_vague', False),
                'vague_phrases': groq_analysis.get('vague_phrases', []),
                'categories': groq_analysis.get('categories', []),
                'explanation': groq_analysis.get('explanation', ''),
                'severity': groq_analysis.get('severity', 'unknown')
            },
            'metadata': chunk.get('metadata', {})
        }
        
        logger.info(f"Chunk {chunk_id}: Rule={rule_score:.2f}, Groq={groq_score:.2f}, "
                   f"Combined={combined_score:.2f}, Vague={is_vague}")
        
        return result
    
    def detect_batch(self, chunks: List[Dict]) -> List[Dict]:
        """
        Detect vagueness in multiple chunks
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            List of detection results
        """
        results = []
        total = len(chunks)
        
        logger.info(f"Starting detection for {total} chunks (threshold={self.combined_threshold})")
        
        for i, chunk in enumerate(chunks):
            chunk_id = chunk.get('chunk_id', i)
            
            result = self.detect_vagueness_in_chunk(chunk, chunk_id)
            results.append(result)
            
            if (i + 1) % 10 == 0:
                logger.info(f"Processed {i+1}/{total} chunks")
        
        vague_count = sum(1 for r in results if r['is_vague'])
        logger.info(f"✅ Detection complete: {vague_count}/{total} chunks flagged as vague")
        
        return results


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    api_key = os.getenv('GROQ_API_KEY')
    
    if api_key:
        detector = VaguenessDetector(api_key, combined_threshold=0.5)
        
        test_chunk = {
            'text': "The contractor shall use quality materials where possible and complete work at their discretion.",
            'chunk_id': 'test_0'
        }
        
        result = detector.detect_vagueness_in_chunk(test_chunk)
        
        print("\n" + "="*60)
        print("DETECTION RESULT")
        print("="*60)
        print(f"Original: {result['text']}")
        print(f"Highlighted: {result['highlighted_text']}")
        print(f"\nRule Score: {result['rule_based']['score']:.2f}")
        print(f"Groq Score: {result['groq_analysis']['score']:.2f}")
        print(f"Combined Score: {result['combined_score']:.2f}")
        print(f"Is Vague: {result['is_vague']}")
        print(f"\nMatched Keywords: {result['rule_based']['matched_keywords']}")
        print(f"Groq Phrases: {result['groq_analysis']['vague_phrases']}")
    else:
        print("Set GROQ_API_KEY in .env file")