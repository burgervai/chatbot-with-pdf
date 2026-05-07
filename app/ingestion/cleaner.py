"""
Text Cleaner - Phase 1: PDF Ingestion
Cleans and normalizes extracted text
"""

import re
import unicodedata
from typing import List
from pathlib import Path

from app.utils.logger import logger
from app.config import IngestionConfig

logger = logger


class TextCleaner:
    """
    Cleans and normalizes text extracted from PDFs.

    Operations:
    - Remove extra whitespace
    - Fix spacing issues
    - Remove control characters
    - Normalize Unicode
    - Fix common PDF extraction artifacts
    """

    # Regex patterns
    EXTRA_WHITESPACE = re.compile(r'\s+')
    CONTROL_CHARS = re.compile(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]')
    MULTIPLE_NEWLINES = re.compile(r'\n{3,}')
    NEWLINE_WHITESPACE = re.compile(r'\n\s+\n')
    ARTIFACT_PATTERNS = [
        (re.compile(r'\[\s*\]'), ''),  # Empty brackets
        (re.compile(r'\(\s*\)'), ''),  # Empty parentheses
        (re.compile(r'\{\s*\}'), ''),  # Empty braces
    ]

    def __init__(self, config: IngestionConfig = None):
        """
        Initialize text cleaner.

        Args:
            config: Ingestion configuration
        """
        self.config = config or IngestionConfig()

    def clean(self, text: str) -> str:
        """
        Clean a text string.

        Args:
            text: Raw text from PDF

        Returns:
            Cleaned text
        """
        if not text:
            return ""

        # Remove control characters
        if self.config.REMOVE_CONTROL_CHARS:
            text = self.CONTROL_CHARS.sub('', text)

        # Normalize Unicode
        if self.config.NORMALIZE_UNICODE:
            text = unicodedata.normalize('NFKC', text)

        # Remove extra whitespace
        if self.config.REMOVE_EXTRA_WHITESPACE:
            text = self.EXTRA_WHITESPACE.sub(' ', text)

        # Fix multiple newlines
        text = self.MULTIPLE_NEWLINES.sub('\n\n', text)

        # Fix newlines followed by whitespace
        text = self.NEWLINE_WHITESPACE.sub('\n\n', text)

        # Remove artifact patterns
        for pattern, replacement in self.ARTIFACT_PATTERNS:
            text = pattern.sub(replacement, text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text

    def clean_batch(self, texts: List[str]) -> List[str]:
        """
        Clean multiple text strings.

        Args:
            texts: List of raw texts

        Returns:
            List of cleaned texts
        """
        return [self.clean(text) for text in texts]

    def merge_page_texts(self, texts: List[str]) -> str:
        """
        Merge texts from multiple pages into continuous text.

        Args:
            texts: List of page texts (in order)

        Returns:
            Merged text
        """
        # Join with double newline to preserve page breaks
        merged = '\n\n'.join(texts)

        # Clean the merged text
        return self.clean(merged)

    def split_into_paragraphs(self, text: str) -> List[str]:
        """
        Split text into paragraphs.

        Args:
            text: Input text

        Returns:
            List of paragraphs
        """
        # Split on double newlines
        paragraphs = text.split('\n\n')

        # Clean each paragraph
        cleaned = [self.clean(p) for p in paragraphs]

        # Remove empty paragraphs
        return [p for p in cleaned if p and len(p.strip()) > 10]

    def remove_headers_footers(self, text: str, page_numbers: List[int] = None) -> str:
        """
        Attempt to remove common headers and footers.
        Note: This is heuristic-based and may not work for all PDFs.

        Args:
            text: Input text
            page_numbers: List of page numbers (if available)

        Returns:
            Text with potential headers/footers removed
        """
        lines = text.split('\n')
        cleaned_lines = []

        for i, line in enumerate(lines):
            line = line.strip()

            # Skip lines that look like page numbers
            if re.match(r'^Page\s+\d+$', line, re.IGNORECASE):
                continue

            # Skip very short lines that appear at start or end
            if len(line) < 5:
                # Check if it's surrounded by empty lines (likely header/footer)
                prev_empty = (i == 0) or (i > 0 and not lines[i-1].strip())
                next_empty = (i == len(lines) - 1) or (i < len(lines) - 1 and not lines[i+1].strip())

                if prev_empty or next_empty:
                    continue

            cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    def fix_hyphenation(self, text: str) -> str:
        """
        Fix hyphenation at line breaks (common in PDFs).

        Args:
            text: Input text

        Returns:
            Text with fixed hyphenation
        """
        # Pattern: word- at end of line followed by start of next word
        pattern = r'(\w)-\n(\w)'

        def replace_hyphen(match):
            return match.group(1) + match.group(2)

        return re.sub(pattern, replace_hyphen, text)

    def remove_bullets_and_numbers(self, text: str) -> str:
        """
        Remove common bullet points and list numbers.

        Args:
            text: Input text

        Returns:
            Text with bullets/numbers removed
        """
        # Remove common bullet characters
        bullet_patterns = [
            r'^[•·◦‣▪▸]\s*',  # Various bullet characters
            r'^[\u2022\u2023\u2043\u2219]\s*',  # Unicode bullets
        ]

        for pattern in bullet_patterns:
            text = re.sub(pattern, '', text, flags=re.MULTILINE)

        return text

    def get_statistics(self, text: str) -> dict:
        """
        Get statistics about the text.

        Args:
            text: Input text

        Returns:
            Dictionary of statistics
        """
        if not text:
            return {
                "char_count": 0,
                "word_count": 0,
                "line_count": 0,
                "paragraph_count": 0,
                "avg_word_length": 0,
                "avg_line_length": 0,
            }

        char_count = len(text)
        word_count = len(text.split())
        line_count = len(text.split('\n'))
        paragraph_count = len(text.split('\n\n'))

        words = text.split()
        avg_word_length = sum(len(w) for w in words) / len(words) if words else 0

        lines = [l for l in text.split('\n') if l.strip()]
        avg_line_length = sum(len(l) for l in lines) / len(lines) if lines else 0

        return {
            "char_count": char_count,
            "word_count": word_count,
            "line_count": line_count,
            "paragraph_count": paragraph_count,
            "avg_word_length": round(avg_word_length, 2),
            "avg_line_length": round(avg_line_length, 2),
        }


# Global instance
text_cleaner = TextCleaner()
