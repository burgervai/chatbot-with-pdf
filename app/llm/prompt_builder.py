"""
Prompt Builder - Phase 6: LLM Integration
Builds prompts for the LLM
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from app.utils.logger import logger
from app.utils.constants import (
    NOT_FOUND_MESSAGE,
    SYSTEM_PROMPT_TEMPLATE,
    QUERY_PROMPT_TEMPLATE,
    OUTPUT_ANSWER,
    OUTPUT_SUMMARY,
    OUTPUT_KEY_POINTS,
    OUTPUT_CITATIONS
)
from app.config import LLMConfig

logger = logger


@dataclass
class PromptContext:
    """Context for building prompts."""
    context: str
    question: str
    document_id: str = ""
    include_citations: bool = True


class PromptBuilder:
    """
    Builds prompts for the LLM.

    Features:
    - System prompt construction
    - Query prompt construction
    - Context formatting
    - Output structure specification
    """

    def __init__(self, config: LLMConfig = None):
        """
        Initialize prompt builder.

        Args:
            config: LLM configuration
        """
        self.config = config or LLMConfig()

    def build_system_prompt(self) -> str:
        """
        Build the system prompt.

        Returns:
            System prompt string
        """
        return f"""You are a helpful assistant that answers questions based ONLY on the provided context.
If the answer is not in the context, respond with: "{NOT_FOUND_MESSAGE}"

Rules:
1. Answer ONLY using the provided context
2. Do NOT guess or make up information
3. Include relevant page numbers as citations
4. Keep answers concise but complete
5. If multiple relevant passages exist, combine them into a coherent answer

Output format:
- Answer: [Your answer here]
- Summary: [Brief summary of findings in 1-2 sentences]
- Key Points: [3-5 bullet points summarizing key information]
- Citations: [Page numbers where information was found, e.g., Pages 3, 5-7]
- Visualization: [Generate a JSON graph representing the core concepts. Format: {{"nodes": [{{"id": "1", "label": "Concept A"}}, {{"id": "2", "label": "Concept B"}}], "edges": [{{"from": "1", "to": "2", "label": "relationship"}}]}}]
- Related Questions: [3 short follow-up questions]
- Entities: [Key terms with brief descriptions, e.g., Term: Description]
"""

    def build_query_prompt(self, context: PromptContext) -> str:
        """
        Build a query prompt.

        Args:
            context: Prompt context with context and question

        Returns:
            Complete prompt string
        """
        prompt = f"""Context:
{context.context}

Question: {context.question}

Please answer the question based on the context above.
"""
        return prompt

    def format_context(
        self,
        chunks: List[Dict[str, Any]],
        max_chunks: int = None
    ) -> str:
        """
        Format retrieved chunks as context.

        Args:
            chunks: List of chunk dictionaries
            max_chunks: Maximum number of chunks to include

        Returns:
            Formatted context string
        """
        max_chunks = max_chunks or self.config.MAX_CHUNKS_TO_LLM
        chunks_to_use = chunks[:max_chunks]

        if not chunks_to_use:
            return ""

        context_parts = []

        for i, chunk in enumerate(chunks_to_use, 1):
            # Format page info
            page_start = chunk.get('page_start', 0)
            page_end = chunk.get('page_end', page_start)

            if page_start == page_end:
                page_info = f"Page {page_start}"
            else:
                page_info = f"Pages {page_start}-{page_end}"

            # Add section if available
            section = chunk.get('section')
            if section:
                page_info += f" | Section: {section}"

            # Build chunk text
            chunk_text = chunk.get('text', '')
            similarity = chunk.get('similarity', 0)

            part = f"""[Chunk {i}] ({page_info})
{chunk_text}
[Relevance: {similarity:.2f}]"""

            context_parts.append(part)

        return "\n\n".join(context_parts)

    def build_qa_prompt(
        self,
        chunks: List[Dict[str, Any]],
        question: str,
        max_chunks: int = None
    ) -> tuple:
        """
        Build complete QA prompt.

        Args:
            chunks: List of retrieved chunks
            question: User question
            max_chunks: Maximum chunks to include

        Returns:
            Tuple of (system_prompt, query_prompt)
        """
        context = self.format_context(chunks, max_chunks)

        if not context:
            return (
                self.build_system_prompt(),
                f"Question: {question}\n\nNo relevant context found."
            )

        query_prompt = f"""Context:
{context}

Question: {question}

Provide your response in the following format:
Answer: [Your answer here]
Summary: [Brief summary in 1-2 sentences]
Key Points:
- [Point 1]
- [Point 2]
- [Point 3]
Citations: [Page numbers]
Visualization:
{{"nodes": [{{"id": "1", "label": "Attention Mechanism"}}, {{"id": "2", "label": "Transformer"}}], "edges": [{{"from": "1", "to": "2", "label": "is core of"}}]}}
Related Questions:
1. Question 1?
2. Question 2?
Entities:
- Term 1: Description 1
- Term 2: Description 2
```"""

        return self.build_system_prompt(), query_prompt

    def build_summary_prompt(
        self,
        chunks: List[Dict[str, Any]],
        focus: str = None
    ) -> tuple:
        """
        Build a summary prompt.

        Args:
            chunks: List of chunks to summarize
            focus: Optional focus area

        Returns:
            Tuple of (system_prompt, query_prompt)
        """
        context = self.format_context(chunks)

        focus_text = f" Focus on: {focus}" if focus else ""

        query_prompt = f"""Context:
{context}

Provide a comprehensive summary of the above content.{focus_text}

Format:
Summary: [2-3 sentence summary]
Key Points:
- [Key point 1]
- [Key point 2]
- [Key point 3]
- [Key point 4]
- [Key point 5]"""

        return self.build_system_prompt(), query_prompt

    def build_comparison_prompt(
        self,
        chunks: List[Dict[str, Any]],
        item1: str,
        item2: str
    ) -> tuple:
        """
        Build a comparison prompt.

        Args:
            chunks: List of chunks
            item1: First item to compare
            item2: Second item to compare

        Returns:
            Tuple of (system_prompt, query_prompt)
        """
        context = self.format_context(chunks)

        query_prompt = f"""Context:
{context}

Compare and contrast {item1} and {item2} based on the context above.

Format:
Comparison:
- Similarities: [List common features]
- Differences: [List key differences]

{item1}:
- [Key characteristics]

{item2}:
- [Key characteristics]

Conclusion: [Brief comparison summary]"""

        return self.build_system_prompt(), query_prompt

    def parse_response(self, response: str) -> Dict[str, Any]:
        """
        Parse LLM response into structured format.

        Args:
            response: Raw LLM response

        Returns:
            Parsed response dictionary
        """
        result = {
            OUTPUT_ANSWER: "",
            OUTPUT_SUMMARY: "",
            OUTPUT_KEY_POINTS: [],
            OUTPUT_CITATIONS: []
        }

        if not response:
            return result

        lines = response.split('\n')

        current_section = None
        current_points = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check for section headers
            lower_line = line.lower()

            if lower_line.startswith('answer:'):
                result[OUTPUT_ANSWER] = line[7:].strip()
                current_section = OUTPUT_ANSWER

            elif lower_line.startswith('summary:'):
                result[OUTPUT_SUMMARY] = line[8:].strip()
                current_section = OUTPUT_SUMMARY

            elif lower_line.startswith('key points:'):
                current_section = OUTPUT_KEY_POINTS

            elif lower_line.startswith('citations:'):
                # Parse citations
                citations_str = line[11:].strip()
                # Split by comma and extract page numbers
                citations = []
                for part in citations_str.split(','):
                    part = part.strip()
                    if part:
                        citations.append(part)
                result[OUTPUT_CITATIONS] = citations
                current_section = OUTPUT_CITATIONS

            elif current_section == OUTPUT_KEY_POINTS:
                # Check if it's a bullet point
                if line.startswith('-') or line.startswith('*'):
                    point = line[1:].strip()
                    if point:
                        current_points.append(point)
                elif line.startswith('[') and not line.endswith(']'):
                    # Continuing previous point
                    current_points.append(line)
                elif current_points:
                    # Check if part of previous point
                    current_points[-1] += ' ' + line

        result[OUTPUT_KEY_POINTS] = current_points
        return result

    def validate_response(self, response: Dict[str, Any]) -> bool:
        """
        Validate that response has all required fields.

        Args:
            response: Parsed response dictionary

        Returns:
            True if valid
        """
        required = [OUTPUT_ANSWER, OUTPUT_SUMMARY, OUTPUT_KEY_POINTS, OUTPUT_CITATIONS]
        return all(field in response for field in required)


# Global instance
prompt_builder = PromptBuilder()
