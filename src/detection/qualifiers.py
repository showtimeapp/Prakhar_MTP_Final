"""
Qualifiers Module - UPDATED FOR MTP V2
Complete keyword list and vagueness categories
"""

from typing import Dict, List
import re


# Complete keyword list from requirements
KEYWORD_LIST = [
    "at the discretion of",
    "to the satisfaction of",
    "as directed by",
    "as decided by",
    "opinion of the engineer",
    "deemed necessary",
    "reserves the right",
    "approval of the engineer",
    "without any extra cost",
    "at contractor's risk",
    "sole discretion",
    "substantial",
    "substantially",
    "approximately",
    "about",
    "nearly",
    "various",
    "adequate",
    "sufficient",
    "suitable",
    "excessive",
    "negligible",
    "marginal",
    "including but not limited to",
    "etc.",
    "and the like",
    "all other related works",
    "any other incidental work",
    "as required",
    "as necessary",
    "everything necessary for",
    "complete in all respects",
    "and so on",
    "good quality",
    "first class",
    "best practice",
    "workmanlike",
    "standard quality",
    "sound construction",
    "durable",
    "pleasing appearance",
    "clean",
    "proper",
    "carefully",
    "reasonable time",
    "promptly",
    "without delay",
    "immediately",
    "as soon as possible",
    "in due course",
    "timely",
    "frequent",
    "unless otherwise",
    "provided that",
    "subject to",
    "notwithstanding",
    "in the event of",
    "except where"
]


class VaguenessQualifiers:
    """Define and manage vagueness qualifiers"""
    
    def __init__(self):
        self.qualifiers = self._initialize_qualifiers()
        self.keyword_list = KEYWORD_LIST
    
    def _initialize_qualifiers(self) -> Dict:
        """Initialize the five vagueness qualifiers"""
        
        qualifiers = {
            "abstractness_subjective": {
                "name": "Abstractness & Subjective Language",
                "description": "Subjective terms needing interpretation",
                "keywords": [
                    "quality", "user friendly", "reasonable", "appropriate",
                    "adequate", "suitable", "proper", "efficient", "effective",
                    "good", "bad", "excellent", "poor", "satisfactory",
                    "acceptable", "sufficient", "necessary", "important",
                    "significant", "minor", "major", "substantial", "considerable",
                    "good quality", "first class", "best practice", "workmanlike",
                    "standard quality", "sound construction", "durable",
                    "pleasing appearance", "clean", "proper", "carefully"
                ],
                "patterns": [
                    r'\b(quality|user[\s-]friendly|reasonable|appropriate)\b',
                    r'\b(adequate|suitable|proper|efficient|effective)\b',
                    r'\b(good|bad|excellent|poor|satisfactory)\b',
                    r'\b(acceptable|sufficient|necessary|important)\b',
                    r'\b(first\s+class|best\s+practice|workmanlike)\b'
                ]
            },
            
            "ambiguous_modifiers": {
                "name": "Ambiguous Modifiers & Comparative Phrases",
                "description": "Fuzzy, scalable concepts without objective bounds",
                "keywords": [
                    "substantial", "substantially", "approximately", "about",
                    "nearly", "various", "excessive", "negligible", "marginal",
                    "larger", "smaller", "faster", "slower", "better", "worse",
                    "more", "less", "higher", "lower", "greater", "lesser"
                ],
                "patterns": [
                    r'\b(substantial|substantially|approximately|about|nearly)\b',
                    r'\b(various|excessive|negligible|marginal)\b',
                    r'\b(larger|smaller|faster|slower|better|worse)\b',
                    r'\b(more|less|higher|lower|greater|lesser)\b'
                ]
            },
            
            "referent_ambiguity": {
                "name": "Referent Ambiguity & Complex Noun Phrases",
                "description": "Structural issues that obscure the actor or referent",
                "keywords": [
                    "it", "they", "them", "this", "that", "these", "those",
                    "at the discretion of", "as directed by", "as decided by",
                    "opinion of the engineer", "approval of the engineer"
                ],
                "patterns": [
                    r'\b(it|they|them|this|that|these|those)\s+\w+',
                    r'\bat\s+the\s+discretion\s+of\b',
                    r'\bas\s+(directed|decided)\s+by\b',
                    r'\bopinion\s+of\s+the\s+engineer\b'
                ]
            },
            
            "open_ended_terms": {
                "name": "Open-Ended / Non-Verifiable Terms & Loopholes",
                "description": "Conditional phrasing that creates escape clauses",
                "keywords": [
                    "including but not limited to", "etc.", "and the like",
                    "all other related works", "any other incidental work",
                    "as required", "as necessary", "everything necessary for",
                    "complete in all respects", "and so on", "deemed necessary",
                    "reserves the right", "unless otherwise", "provided that",
                    "subject to", "notwithstanding", "in the event of", "except where"
                ],
                "patterns": [
                    r'\bincluding\s+but\s+not\s+limited\s+to\b',
                    r'\betc\.?\b',
                    r'\band\s+the\s+like\b',
                    r'\band\s+so\s+on\b',
                    r'\bas\s+(required|necessary)\b',
                    r'\beverything\s+necessary\s+for\b',
                    r'\bcomplete\s+in\s+all\s+respects\b'
                ]
            },
            
            "negative_passive": {
                "name": "Negative & Passive Structures",
                "description": "Passive voice or negative commands reducing clarity",
                "keywords": [
                    "to the satisfaction of", "without any extra cost",
                    "at contractor's risk", "sole discretion",
                    "reasonable time", "promptly", "without delay",
                    "immediately", "as soon as possible", "in due course",
                    "timely", "frequent"
                ],
                "patterns": [
                    r'\b(will|shall|should|must|can|may)\s+be\s+\w+',
                    r'\bto\s+the\s+satisfaction\s+of\b',
                    r'\bwithout\s+any\s+extra\s+cost\b',
                    r'\bat\s+contractor\'?s\s+risk\b',
                    r'\breasonable\s+time\b',
                    r'\bas\s+soon\s+as\s+possible\b'
                ]
            }
        }
        
        return qualifiers
    
    def get_qualifier_info(self, qualifier_key: str) -> Dict:
        """Get information about a specific qualifier"""
        return self.qualifiers.get(qualifier_key, {})
    
    def get_all_qualifiers(self) -> Dict:
        """Get all qualifiers"""
        return self.qualifiers
    
    def check_text_for_qualifier(self, text: str, qualifier_key: str) -> List[Dict]:
        """
        Check if text contains patterns matching a specific qualifier
        """
        qualifier = self.qualifiers.get(qualifier_key)
        if not qualifier:
            return []
        
        matches = []
        text_lower = text.lower()
        
        # Check keywords
        for keyword in qualifier['keywords']:
            if keyword.lower() in text_lower:
                matches.append({
                    'type': 'keyword',
                    'match': keyword,
                    'qualifier': qualifier_key,
                    'qualifier_name': qualifier['name']
                })
        
        # Check patterns
        for pattern in qualifier['patterns']:
            regex_matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in regex_matches:
                matches.append({
                    'type': 'pattern',
                    'match': match.group(),
                    'position': match.span(),
                    'qualifier': qualifier_key,
                    'qualifier_name': qualifier['name']
                })
        
        return matches
    
    def check_text_all_qualifiers(self, text: str) -> Dict[str, List]:
        """Check text against all qualifiers"""
        all_matches = {}
        
        for qualifier_key in self.qualifiers.keys():
            matches = self.check_text_for_qualifier(text, qualifier_key)
            if matches:
                all_matches[qualifier_key] = matches
        
        return all_matches


# Predefined acronyms
COMMON_ACRONYMS = {
    "IS": "Indian Standard",
    "CPWD": "Central Public Works Department",
    "PWD": "Public Works Department",
    "RCC": "Reinforced Cement Concrete",
    "PCC": "Plain Cement Concrete",
    "DPC": "Damp Proof Course",
    "BOQ": "Bill of Quantities",
    "SOR": "Schedule of Rates",
    "M&E": "Mechanical and Electrical",
    "HVAC": "Heating, Ventilation, and Air Conditioning",
    "PSC": "Prestressed Concrete",
    "TMT": "Thermo-Mechanically Treated",
    "OPC": "Ordinary Portland Cement",
    "PPC": "Portland Pozzolana Cement"
}


if __name__ == "__main__":
    qualifiers = VaguenessQualifiers()
    
    print(f"Total keywords in list: {len(KEYWORD_LIST)}")
    print(f"\nSample keywords:")
    for i, kw in enumerate(KEYWORD_LIST[:10]):
        print(f"  {i+1}. {kw}")
    
    test_text = "The contractor shall use quality materials where possible at their discretion."
    matches = qualifiers.check_text_all_qualifiers(test_text)
    
    print(f"\nTest text: {test_text}")
    print(f"Matches found: {sum(len(v) for v in matches.values())}")

    