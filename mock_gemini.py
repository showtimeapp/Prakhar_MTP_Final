"""
Mock Gemini API for Testing Without API Key
Simulates Gemini responses for testing the application
"""

import json
import random
import time


class MockGenerativeModel:
    """Mock Gemini model that returns simulated responses"""
    
    def __init__(self, model_name):
        self.model_name = model_name
        print(f"🧪 MOCK MODE: Using simulated {model_name}")
    
    def generate_content(self, prompt):
        """Generate mock response based on prompt type"""
        
        # Simulate API delay
        time.sleep(0.5)
        
        # Detect vagueness scoring request
        if "vagueness_score" in prompt or "Analyze this text" in prompt:
            return self._mock_vagueness_detection(prompt)
        
        # First RAG validation request
        elif "still ambiguous" in prompt.lower():
            return self._mock_still_ambiguous_check(prompt)
        
        # Second RAG recommendation request
        elif "replacement_text" in prompt or "recommend" in prompt.lower():
            return self._mock_recommendation(prompt)
        
        # Default response
        else:
            return MockResponse('{"result": "mock response"}')
    
    def _mock_vagueness_detection(self, prompt):
        """Mock vagueness detection response"""
        
        # Detect if text likely has vague words
        vague_keywords = [
            "quality", "reasonable", "appropriate", "adequate", 
            "substantial", "where possible", "as required",
            "discretion", "satisfaction", "etc"
        ]
        
        text = self._extract_text_from_prompt(prompt)
        
        # Check for vague words
        found_vague = []
        for keyword in vague_keywords:
            if keyword.lower() in text.lower():
                found_vague.append(keyword)
        
        is_vague = len(found_vague) > 0
        score = min(len(found_vague) * 0.2 + 0.3, 0.95) if is_vague else 0.1
        
        response = {
            "vagueness_score": round(score, 2),
            "is_vague": is_vague,
            "vague_phrases": found_vague[:3] if found_vague else [],
            "categories": ["Abstractness & Subjective Language"] if is_vague else [],
            "explanation": f"Found {len(found_vague)} vague terms" if is_vague else "Text is clear",
            "severity": "high" if score > 0.7 else "medium" if score > 0.4 else "low"
        }
        
        return MockResponse(json.dumps(response))
    
    def _mock_still_ambiguous_check(self, prompt):
        """Mock first RAG validation response"""
        
        # Randomly clear some chunks
        still_ambiguous = random.choice([True, True, False])
        
        response = {
            "still_ambiguous": still_ambiguous,
            "reasoning": "Context provides partial clarity but core terms remain vague" if still_ambiguous else "Context sufficiently clarifies the requirements",
            "context_helped": not still_ambiguous,
            "clarified_words": [] if still_ambiguous else ["quality"]
        }
        
        return MockResponse(json.dumps(response))
    
    def _mock_recommendation(self, prompt):
        """Mock IS Code recommendation response"""
        
        response = {
            "replacement_text": "The contractor shall use aggregates conforming to IS 383:2016 Grade-I and concrete meeting IS 456:2000 Grade M25 specifications with minimum compressive strength of 25 MPa.",
            "is_code_reference": "IS 383:2016, IS 456:2000",
            "specific_changes": [
                "Replaced 'quality materials' with specific IS Code references",
                "Added measurable specifications (Grade M25, 25 MPa)",
                "Removed conditional 'where possible' clause"
            ],
            "explanation": "Replaced vague terms with specific Indian Standards for aggregates and concrete, providing measurable quality criteria."
        }
        
        return MockResponse(json.dumps(response))
    
    def _extract_text_from_prompt(self, prompt):
        """Extract text being analyzed from prompt"""
        if 'TEXT:' in prompt:
            parts = prompt.split('TEXT:')
            if len(parts) > 1:
                text_part = parts[1].split('\n')[0]
                return text_part.strip(' "')
        return prompt[:200]


class MockResponse:
    """Mock response object"""
    
    def __init__(self, text):
        self.text = text


def configure(api_key):
    """Mock configure function"""
    print(f"🧪 MOCK MODE: Skipping API configuration")
    print(f"   Using simulated responses instead of real Gemini API")


def GenerativeModel(model_name, generation_config=None):
    """Mock model factory"""
    return MockGenerativeModel(model_name)


def list_models():
    """Mock list models function"""
    print("🧪 MOCK MODE: Returning simulated model list")
    
    class MockModel:
        def __init__(self, name):
            self.name = name
            self.display_name = name
            self.supported_generation_methods = ['generateContent']
    
    return [
        MockModel("gemini-2.0-flash-lite"),
        MockModel("gemini-2.5-flash"),
        MockModel("gemini-2.5-pro")
    ]


class GenerationConfig:
    """Mock generation config"""
    def __init__(self, **kwargs):
        self.params = kwargs


# Mock the entire module
class MockGoogleGenerativeAI:
    """Complete mock of google.generativeai module"""
    
    configure = staticmethod(configure)
    GenerativeModel = staticmethod(GenerativeModel)
    list_models = staticmethod(list_models)
    GenerationConfig = GenerationConfig


if __name__ == "__main__":
    print("="*60)
    print("Mock Gemini API Test")
    print("="*60)
    
    # Test mock model
    model = GenerativeModel("gemini-2.0-flash-lite")
    
    # Test vagueness detection
    print("\n1. Testing Vagueness Detection:")
    prompt = 'Analyze this text: "Use quality materials where possible"'
    response = model.generate_content(prompt)
    result = json.loads(response.text)
    print(f"   Score: {result['vagueness_score']}")
    print(f"   Is Vague: {result['is_vague']}")
    print(f"   Vague Phrases: {result['vague_phrases']}")
    
    # Test validation
    print("\n2. Testing RAG Validation:")
    prompt = "Question: still ambiguous?"
    response = model.generate_content(prompt)
    result = json.loads(response.text)
    print(f"   Still Ambiguous: {result['still_ambiguous']}")
    print(f"   Reasoning: {result['reasoning']}")
    
    # Test recommendation
    print("\n3. Testing Recommendation:")
    prompt = "Provide replacement_text"
    response = model.generate_content(prompt)
    result = json.loads(response.text)
    print(f"   IS Code Ref: {result['is_code_reference']}")
    print(f"   Replacement: {result['replacement_text'][:80]}...")
    
    print("\n✅ Mock API working correctly!")