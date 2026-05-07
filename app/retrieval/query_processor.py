"""
Query Processor - Phase 5: Retrieval Logic
Processes and enhances queries
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from app.utils.logger import logger

logger = logger


@dataclass
class ProcessedQuery:
    """A processed query with enhancements."""
    original: str
    cleaned: str
    expanded: List[str]
    keywords: List[str]
    entities: List[str]
    query_type: str  # 'factual', 'summary', 'comparison', 'definition'


class QueryProcessor:
    """
    Processes and enhances queries for better retrieval.

    Features:
    - Query cleaning
    - Query expansion
    - Keyword extraction
    - Query type detection
    """

    # Query type patterns
    QUERY_PATTERNS = {
        'factual': [
            r'^what\s+',
            r'^who\s+',
            r'^when\s+',
            r'^where\s+',
            r'^how\s+many',
            r'^how\s+much',
        ],
        'definition': [
            r'^what\s+is\s+',
            r'^what\s+are\s+',
            r'^define\s+',
            r'^meaning\s+of\s+',
        ],
        'comparison': [
            r'^compare\s+',
            r'^difference\s+between',
            r'^what\s+is\s+better',
            r'^pros\s+and\s+cons',
        ],
        'summary': [
            r'^summarize',
            r'^summary\s+of',
            r'^main\s+points',
            r'^key\s+takeaways',
        ]
    }

    # Expansion terms for common patterns
    EXPANSION_MAP = {
        'AI': ['artificial intelligence', 'machine learning', 'neural network'],
        'ML': ['machine learning', 'AI', 'deep learning'],
        'API': ['application programming interface'],
        'DB': ['database'],
        'etc': ['et cetera'],
    }

    def __init__(self):
        """Initialize query processor."""
        self.query_patterns = {
            query_type: [re.compile(p, re.IGNORECASE) for p in patterns]
            for query_type, patterns in self.QUERY_PATTERNS.items()
        }

    def process(self, query: str) -> ProcessedQuery:
        """
        Process a query.

        Args:
            query: Raw query string

        Returns:
            ProcessedQuery object
        """
        # Clean query
        cleaned = self.clean(query)

        # Detect query type
        query_type = self.detect_type(cleaned)

        # Extract keywords
        keywords = self.extract_keywords(cleaned)

        # Expand query
        expanded = self.expand(cleaned)

        # Extract entities
        entities = self.extract_entities(cleaned)

        return ProcessedQuery(
            original=query,
            cleaned=cleaned,
            expanded=expanded,
            keywords=keywords,
            entities=entities,
            query_type=query_type
        )

    def clean(self, query: str) -> str:
        """
        Clean a query.

        Args:
            query: Raw query

        Returns:
            Cleaned query
        """
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', query)

        # Remove special characters except ? and '
        cleaned = re.sub(r'[^\w\s?\'-]', '', cleaned)

        # Strip
        cleaned = cleaned.strip()

        return cleaned

    def detect_type(self, query: str) -> str:
        """
        Detect the type of query.

        Args:
            query: Cleaned query

        Returns:
            Query type string
        """
        for query_type, patterns in self.query_patterns.items():
            for pattern in patterns:
                if pattern.match(query):
                    return query_type

        return 'general'

    def extract_keywords(self, query: str) -> List[str]:
        """
        Extract keywords from query.

        Args:
            query: Query string

        Returns:
            List of keywords
        """
        # Common stop words to remove
        stop_words = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'shall',
            'can', 'need', 'to', 'of', 'in', 'for', 'on', 'with', 'at',
            'by', 'from', 'as', 'into', 'through', 'during', 'before',
            'after', 'above', 'below', 'between', 'under', 'again', 'further',
            'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how',
            'all', 'each', 'few', 'more', 'most', 'other', 'some', 'such',
            'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too',
            'very', 'just', 'also', 'what', 'which', 'who', 'whom', 'this',
            'that', 'these', 'those', 'am', 'is', 'it', 'its'
        }

        # Tokenize
        words = query.lower().split()

        # Filter stop words and short words
        keywords = [
            w for w in words
            if w not in stop_words and len(w) > 2
        ]

        return keywords

    def expand(self, query: str) -> List[str]:
        """
        Expand query with related terms.

        Args:
            query: Query string

        Returns:
            List of expanded queries
        """
        expanded = [query]  # Always include original

        # Check for abbreviations
        words = query.split()
        for word in words:
            word_upper = word.upper()
            if word_upper in self.EXPANSION_MAP:
                expansions = self.EXPANSION_MAP[word_upper]
                for exp in expansions:
                    new_query = query.replace(word, exp)
                    if new_query not in expanded:
                        expanded.append(new_query)

        return expanded

    def extract_entities(self, query: str) -> List[str]:
        """
        Extract named entities from query.

        Args:
            query: Query string

        Returns:
            List of entities
        """
        # Simple pattern-based entity extraction
        entities = []

        # Capitalized words (potential proper nouns)
        capitalized = re.findall(r'\b[A-Z][a-z]+\b', query)
        entities.extend(capitalized)

        # Numbers with units
        numbers = re.findall(r'\b\d+(?:\.\d+)?\s*(?:\w+%?)\b', query)
        entities.extend(numbers)

        return list(set(entities))

    def rewrite_for_retrieval(self, query: str) -> List[str]:
        """
        Generate multiple query variations for retrieval.

        Args:
            query: Original query

        Returns:
            List of rewritten queries
        """
        variations = [query]

        # Add question variations
        if not query.endswith('?'):
            variations.append(query + '?')

        # Try different question forms
        if query.startswith('What is'):
            variations.append(query.replace('What is', 'Define'))
            variations.append(query.replace('What is', 'Explain'))
        elif query.startswith('How'):
            variations.append(query.replace('How', 'What is the process of how'))
        elif query.startswith('Why'):
            variations.append(query.replace('Why', 'Explain why'))

        # Remove common filler words
        cleaned = query
        for filler in ['could you ', 'please ', 'can you ', 'i want to know ']:
            cleaned = cleaned.replace(filler, '')

        if cleaned != query:
            variations.append(cleaned)

        return list(set(variations))


# Global instance
query_processor = QueryProcessor()
