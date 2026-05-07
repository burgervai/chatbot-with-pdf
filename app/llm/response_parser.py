"""
Response Parser - Phase 6: LLM Integration
Parses and validates LLM responses
"""

import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from app.utils.logger import logger
from app.utils.constants import NOT_FOUND_MESSAGE, OUTPUT_ANSWER, OUTPUT_SUMMARY, OUTPUT_KEY_POINTS, OUTPUT_CITATIONS
from app.config import LLMConfig

logger = logger


@dataclass
class ParsedResponse:
    """A parsed and validated LLM response."""
    answer: str
    summary: str
    key_points: List[str]
    citations: List[str]
    confidence: float
    is_valid: bool
    visualization: Optional[str] = None
    related_questions: List[str] = None
    entities: List[dict] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            OUTPUT_ANSWER: self.answer,
            OUTPUT_SUMMARY: self.summary,
            OUTPUT_KEY_POINTS: self.key_points,
            OUTPUT_CITATIONS: self.citations,
            'visualization': self.visualization,
            'related_questions': self.related_questions or [],
            'entities': self.entities or [],
            'confidence': self.confidence,
            'is_valid': self.is_valid
        }


class ResponseParser:
    """
    Parses and validates LLM responses.

    Features:
    - Structured output parsing
    - Response validation
    - Error detection
    - Citation extraction
    """

    def __init__(self, config: LLMConfig = None):
        """
        Initialize response parser.

        Args:
            config: LLM configuration
        """
        self.config = config or LLMConfig()

    def parse(self, response: str) -> ParsedResponse:
        """
        Parse an LLM response.

        Args:
            response: Raw LLM response text

        Returns:
            ParsedResponse object
        """
        if not response:
            return ParsedResponse(
                answer="",
                summary="",
                key_points=[],
                citations=[],
                confidence=0.0,
                is_valid=False,
                error_message="Empty response"
            )

        # Check for "not available" response
        if NOT_FOUND_MESSAGE.lower() in response.lower():
            return ParsedResponse(
                answer=NOT_FOUND_MESSAGE,
                summary="The requested information is not available in the document.",
                key_points=[],
                citations=[],
                confidence=0.0,
                is_valid=True
            )

        # Parse sections
        answer = self._extract_answer(response)
        summary = self._extract_summary(response)
        key_points = self._extract_key_points(response)
        citations = self._extract_citations(response)
        visualization = self._extract_visualization(response)
        related_questions = self._extract_related_questions(response)
        entities = self._extract_entities(response)

        # Validate
        is_valid = self._validate_response(answer, summary, key_points)

        # Calculate confidence
        confidence = self._calculate_confidence(answer, summary, key_points, citations)

        return ParsedResponse(
            answer=answer,
            summary=summary,
            key_points=key_points,
            citations=citations,
            confidence=confidence,
            is_valid=is_valid,
            visualization=visualization,
            related_questions=related_questions,
            entities=entities
        )

    def _extract_answer(self, text: str) -> str:
        """Extract answer from response."""
        # Look for "Answer:" section
        patterns = [
            r'Answer:\s*(.*?)(?=\n(?:Summary|Key|Citations|$))',
            r'^Answer:\s*(.*?)$',
            r'(?<=\n)(?!Summary|Key|Citations)(.*?)$'
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL | re.MULTILINE)
            if match:
                answer = match.group(1).strip()
                if answer and len(answer) > 10:
                    return answer

        # Fallback: return first substantial paragraph
        paragraphs = text.split('\n\n')
        for para in paragraphs:
            para = para.strip()
            if len(para) > 50 and not para.startswith(('Summary', 'Key', 'Citations', 'Answer')):
                # Clean up bullet points
                lines = para.split('\n')
                clean_lines = []
                for line in lines:
                    if not line.strip().startswith(('-', '*', '•')):
                        clean_lines.append(line)
                return ' '.join(clean_lines).strip()

        return text[:500] if len(text) > 500 else text

    def _extract_summary(self, text: str) -> str:
        """Extract summary from response."""
        patterns = [
            r'Summary:\s*(.*?)(?=\n(?:Key|Citations)|$)',
            r'Summary\s*:\s*(.*)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()

        return ""

    def _extract_key_points(self, text: str) -> List[str]:
        """Extract key points from response."""
        points = []

        # Look for bullet points
        bullet_patterns = [
            r'(?:^|\n)[\s]*[-*•]\s*(.*?)(?=\n|$)',
            r'(?:^|\n)[\s]*(\d+[.)]\s*.*?)(?=\n|$)',
        ]

        in_key_points_section = False

        for line in text.split('\n'):
            line = line.strip()

            # Check for section header
            if re.match(r'Key\s+Points?:', line, re.IGNORECASE):
                in_key_points_section = True
                continue

            # Extract bullet points
            if in_key_points_section:
                match = re.match(r'[-*•]\s*(.*)', line)
                if match:
                    point = match.group(1).strip()
                    if point:
                        points.append(point)
                elif not line or line.startswith(('Citations', 'Answer', 'Summary')):
                    break

        return points

    def _extract_citations(self, text: str) -> List[str]:
        """Extract page citations from response."""
        citations = []

        patterns = [
            r'Citations?:\s*(.*?)(?:\n|$)',
            r'Sources?:\s*(.*?)(?:\n|$)',
            r'Page[s]?:\s*(.*?)(?:\n|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                citations_str = match.group(1).strip()
                # Parse comma and dash separated page numbers
                parts = citations_str.split(',')
                for part in parts:
                    part = part.strip()
                    # Remove leading/trailing punctuation
                    part = re.sub(r'^[^\w]+|[^\w]+$', '', part)
                    if part:
                        citations.append(part)
                break

        return citations

    def _extract_visualization(self, text: str) -> Optional[str]:
        """Extract visualization data (JSON graph) from response."""
        # Clean up the text a bit to handle common LLM quirks
        text = text.replace('```json', '').replace('```', '')
        
        # Look for JSON between curly braces that contains "nodes" and "edges"
        # We search for the outermost braces that contain our key markers
        patterns = [
            r'({[\s\n]*"nodes".*?"edges".*?})',
            r'Visualization:\s*({.*?})',
            r'({.*?})' # Last resort: any JSON object
        ]

        for pattern in patterns:
            # Use DOTALL to match across multiple lines
            matches = re.finditer(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                viz_text = match.group(1).strip()
                try:
                    # Verify it's actually valid JSON
                    import json
                    parsed = json.loads(viz_text)
                    if isinstance(parsed, dict) and "nodes" in parsed:
                        return viz_text
                except:
                    continue

        return None

    def _extract_related_questions(self, text: str) -> List[str]:
        """Extract related follow-up questions."""
        questions = []
        section_match = re.search(r'Related Questions:\s*(.*?)(?=\n(?:Answer|Summary|Key|Citations|Visualization|$))', text, re.IGNORECASE | re.DOTALL)
        if section_match:
            lines = section_match.group(1).strip().split('\n')
            for line in lines:
                line = re.sub(r'^\d+[.)]\s*|[-*•]\s*', '', line).strip()
                if line.endswith('?'):
                    questions.append(line)
        return questions[:3]

    def _extract_entities(self, text: str) -> List[dict]:
        """Extract key entities from the response."""
        entities = []
        section_match = re.search(r'Entities:\s*(.*?)(?=\n(?:Answer|Summary|Key|Citations|Visualization|Related|$))', text, re.IGNORECASE | re.DOTALL)
        if section_match:
            lines = section_match.group(1).strip().split('\n')
            for line in lines:
                match = re.match(r'[-*•]\s*(.*?):\s*(.*)', line)
                if match:
                    entities.append({"name": match.group(1).strip(), "description": match.group(2).strip()})
        return entities

    def _validate_response(self, answer: str, summary: str, key_points: List[str]) -> bool:
        """
        Validate that response has required content.

        Args:
            answer: Extracted answer
            summary: Extracted summary
            key_points: Extracted key points

        Returns:
            True if valid
        """
        # Must have answer
        if not answer or len(answer) < 10:
            return False

        # Must have summary (or substantial answer)
        if not summary and len(answer) < 100:
            return False

        # Should have at least some key points for longer answers
        if len(answer) > 300 and not key_points:
            return False

        return True

    def _calculate_confidence(
        self,
        answer: str,
        summary: str,
        key_points: List[str],
        citations: List[str]
    ) -> float:
        """
        Calculate confidence score for response.

        Args:
            answer: Answer text
            summary: Summary text
            key_points: Key points list
            citations: Citations list

        Returns:
            Confidence score (0 to 1)
        """
        confidence = 0.5  # Base confidence

        # Boost for having answer
        if answer and len(answer) > 50:
            confidence += 0.1

        # Boost for having summary
        if summary:
            confidence += 0.1

        # Boost for key points
        if key_points:
            confidence += min(0.1, len(key_points) * 0.03)

        # Boost for citations
        if citations:
            confidence += 0.05

        # Penalize for very short answers
        if len(answer) < 50:
            confidence -= 0.2

        # Penalize for generic responses
        generic_phrases = ['i cannot', "i don't have", 'not specified', 'not mentioned']
        if any(phrase in answer.lower() for phrase in generic_phrases):
            confidence -= 0.2

        # Cap at 0.0 - 1.0
        return max(0.0, min(1.0, confidence))

    def format_for_display(self, response: ParsedResponse) -> str:
        """
        Format response for display.

        Args:
            response: ParsedResponse object

        Returns:
            Formatted string
        """
        lines = []

        if response.answer:
            lines.append(f"**Answer:** {response.answer}")

        if response.summary:
            lines.append(f"\n**Summary:** {response.summary}")

        if response.key_points:
            lines.append("\n**Key Points:**")
            for point in response.key_points:
                lines.append(f"- {point}")

        if response.citations:
            lines.append(f"\n**Citations:** {', '.join(response.citations)}")

        lines.append(f"\n**Confidence:** {response.confidence:.0%}")

        return '\n'.join(lines)


# Global instance
response_parser = ResponseParser()
