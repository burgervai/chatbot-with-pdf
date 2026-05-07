"""
Filter - Phase 5: Retrieval Logic
Filters and ranks retrieved results
"""

from typing import List, Dict, Any, Callable, Optional
from dataclasses import dataclass

from app.utils.logger import logger
from app.config import RetrievalConfig

logger = logger


@dataclass
class FilterConfig:
    """Configuration for filtering."""
    min_similarity: float = 0.3
    max_results: int = 10
    diversity_threshold: float = 0.1
    boost_recent: bool = False
    boost_shorter: bool = False  # Shorter chunks often more relevant


class ResultFilter:
    """
    Filters and ranks retrieval results.

    Features:
    - Similarity threshold filtering
    - Diversity filtering
    - Result boosting
    - Custom filters
    """

    def __init__(self, config: RetrievalConfig = None):
        """
        Initialize result filter.

        Args:
            config: Retrieval configuration
        """
        self.config = config or RetrievalConfig()

    def filter_by_threshold(
        self,
        results: List[Dict[str, Any]],
        threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Filter results by similarity threshold.

        Args:
            results: List of result dictionaries
            threshold: Minimum similarity score

        Returns:
            Filtered results
        """
        if threshold is None:
            threshold = self.config.MIN_CHUNKS_FOR_ANSWER

        filtered = [
            r for r in results
            if r.get('similarity', 0) >= threshold
        ]

        if len(filtered) != len(results):
            logger.info(
                f"Filtered {len(results) - len(filtered)} results below "
                f"threshold {threshold:.2f}"
            )

        return filtered

    def filter_by_page_range(
        self,
        results: List[Dict[str, Any]],
        min_page: int = None,
        max_page: int = None
    ) -> List[Dict[str, Any]]:
        """
        Filter results by page range.

        Args:
            results: List of result dictionaries
            min_page: Minimum page number
            max_page: Maximum page number

        Returns:
            Filtered results
        """
        if min_page is None and max_page is None:
            return results

        filtered = []
        for r in results:
            page_start = r.get('page_start', 0)
            page_end = r.get('page_end', page_start)

            if min_page is not None and page_end < min_page:
                continue
            if max_page is not None and page_start > max_page:
                continue

            filtered.append(r)

        return filtered

    def filter_by_metadata(
        self,
        results: List[Dict[str, Any]],
        filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Filter results by metadata fields.

        Args:
            results: List of result dictionaries
            filters: Dictionary of field:value filters

        Returns:
            Filtered results
        """
        filtered = []

        for r in results:
            match = True
            for key, value in filters.items():
                # Get value from metadata if not in top level
                r_value = r.get(key)
                if r_value is None:
                    r_value = r.get('metadata', {}).get(key)

                if r_value != value:
                    match = False
                    break

            if match:
                filtered.append(r)

        return filtered

    def ensure_diversity(
        self,
        results: List[Dict[str, Any]],
        max_per_doc: int = 2,
        diversity_threshold: float = 0.1
    ) -> List[Dict[str, Any]]:
        """
        Ensure diversity across documents.

        Args:
            results: List of result dictionaries
            max_per_doc: Maximum results per document
            diversity_threshold: Minimum similarity difference for diverse results

        Returns:
            Diverse results
        """
        if not results:
            return []

        doc_counts: Dict[str, int] = {}
        diverse = []

        for r in results:
            doc_id = r.get('document_id', 'unknown')

            # Check count for this document
            if doc_counts.get(doc_id, 0) >= max_per_doc:
                continue

            # For first result, just add it
            if not diverse:
                diverse.append(r)
                doc_counts[doc_id] = 1
                continue

            # Check similarity to existing diverse results
            last_sim = diverse[-1].get('similarity', 0)
            current_sim = r.get('similarity', 0)

            # Add if different enough in similarity or within same doc limit
            if abs(current_sim - last_sim) >= diversity_threshold or doc_counts.get(doc_id, 0) < max_per_doc:
                diverse.append(r)
                doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1

        return diverse

    def boost_results(
        self,
        results: List[Dict[str, Any]],
        boost_factors: Dict[str, float] = None
    ) -> List[Dict[str, Any]]:
        """
        Boost certain results based on factors.

        Args:
            results: List of result dictionaries
            boost_factors: Dictionary of boost factor functions

        Returns:
            Boosted results with adjusted similarity scores
        """
        if not boost_factors:
            boost_factors = self._default_boost_factors()

        boosted = []
        for r in results:
            boosted_r = r.copy()
            score = r.get('similarity', 0)

            # Apply each boost factor
            for factor_name, factor_fn in boost_factors.items():
                boost = factor_fn(r)
                score *= (1 + boost)

            boosted_r['similarity'] = min(score, 1.0)  # Cap at 1.0
            boosted_r['boost_applied'] = True
            boosted.append(boosted_r)

        # Re-sort by boosted similarity
        return sorted(boosted, key=lambda x: x['similarity'], reverse=True)

    def _default_boost_factors(self) -> Dict[str, Callable]:
        """Get default boost factors."""
        return {
            # Boost results from earlier sections
            'early_section': lambda r: -0.05 * r.get('page_start', 0) if r.get('page_start', 0) < 5 else 0,

            # Slight boost for shorter chunks (often more focused)
            'length': lambda r: 0.02 if r.get('text', '').__len__() < 300 else 0,

            # Boost if has section info
            'has_section': lambda r: 0.05 if r.get('section') else 0,
        }

    def apply_custom_filter(
        self,
        results: List[Dict[str, Any]],
        filter_fn: Callable[[Dict[str, Any]], bool]
    ) -> List[Dict[str, Any]]:
        """
        Apply custom filter function.

        Args:
            results: List of result dictionaries
            filter_fn: Function that returns True for results to keep

        Returns:
            Filtered results
        """
        return [r for r in results if filter_fn(r)]

    def rank_and_limit(
        self,
        results: List[Dict[str, Any]],
        max_results: int = None
    ) -> List[Dict[str, Any]]:
        """
        Rank results and limit to top results.

        Args:
            results: List of result dictionaries
            max_results: Maximum number of results to return

        Returns:
            Ranked and limited results
        """
        if max_results is None:
            max_results = self.config.MAX_CHUNKS_FOR_ANSWER

        # Sort by similarity
        sorted_results = sorted(
            results,
            key=lambda x: (x.get('similarity', 0), -x.get('page_start', 0)),
            reverse=True
        )

        return sorted_results[:max_results]

    def filter_all(
        self,
        results: List[Dict[str, Any]],
        threshold: float = None,
        max_results: int = None,
        ensure_diversity: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Apply all filters in sequence.

        Args:
            results: List of result dictionaries
            threshold: Similarity threshold
            max_results: Maximum results
            ensure_diversity: Whether to ensure diversity

        Returns:
            Fully filtered results
        """
        # Threshold filter
        filtered = self.filter_by_threshold(results, threshold)

        # Diversity filter
        if ensure_diversity:
            filtered = self.ensure_diversity(filtered)

        # Rank and limit
        ranked = self.rank_and_limit(filtered, max_results)

        return ranked


# Global instance
result_filter = ResultFilter()
