"""
Caching utility for PDF Intelligence System
Phase 8: Performance Optimization
"""
import json
import hashlib
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Optional
from collections import OrderedDict

from app.config import OptimizationConfig, DATA_DIR


class LRUCache:
    """
    LRU (Least Recently Used) Cache implementation.
    Used for caching query results and embeddings.
    """

    def __init__(self, max_size: int = None, ttl_seconds: int = None):
        """
        Initialize LRU cache.

        Args:
            max_size: Maximum number of items to store
            ttl_seconds: Time-to-live for cached items in seconds
        """
        self.max_size = max_size or OptimizationConfig.MAX_CACHE_SIZE
        self.ttl_seconds = ttl_seconds or OptimizationConfig.CACHE_TTL_SECONDS
        self.cache: OrderedDict = OrderedDict()
        self.timestamps: dict = {}

    def _generate_key(self, item: Any) -> str:
        """Generate a hash key for the item."""
        if isinstance(item, str):
            item = item.encode('utf-8')
        elif not isinstance(item, bytes):
            item = str(item).encode('utf-8')
        return hashlib.sha256(item).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """
        Get item from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        if key not in self.cache:
            return None

        # Check if expired
        if self.ttl_seconds:
            timestamp = self.timestamps.get(key)
            if timestamp:
                if datetime.now() - timestamp > timedelta(seconds=self.ttl_seconds):
                    self.delete(key)
                    return None

        # Move to end (most recently used)
        self.cache.move_to_end(key)
        return self.cache[key]

    def set(self, key: str, value: Any) -> None:
        """
        Set item in cache.

        Args:
            key: Cache key
            value: Value to cache
        """
        # If key exists, update and move to end
        if key in self.cache:
            self.cache.move_to_end(key)
            self.cache[key] = value
            self.timestamps[key] = datetime.now()
            return

        # If at capacity, remove least recently used item
        if len(self.cache) >= self.max_size:
            oldest_key = next(iter(self.cache))
            self.delete(oldest_key)

        # Add new item
        self.cache[key] = value
        self.timestamps[key] = datetime.now()

    def delete(self, key: str) -> None:
        """Delete item from cache."""
        if key in self.cache:
            del self.cache[key]
        if key in self.timestamps:
            del self.timestamps[key]

    def clear(self) -> None:
        """Clear all cached items."""
        self.cache.clear()
        self.timestamps.clear()

    def size(self) -> int:
        """Get current cache size."""
        return len(self.cache)


class QueryCache:
    """
    Specialized cache for query results.
    Caches the entire pipeline result for a query.
    """

    def __init__(self, max_size: int = None, ttl_seconds: int = None):
        """
        Initialize query cache.

        Args:
            max_size: Maximum number of cached queries
            ttl_seconds: Time-to-live in seconds
        """
        self.lru_cache = LRUCache(max_size, ttl_seconds)

    def _normalize_query(self, query: str) -> str:
        """
        Normalize query for consistent caching.

        Args:
            query: Original query string

        Returns:
            Normalized query string
        """
        return query.lower().strip()

    def get_result(self, query: str) -> Optional[dict]:
        """
        Get cached result for a query.

        Args:
            query: Query string

        Returns:
            Cached result or None
        """
        normalized = self._normalize_query(query)
        key = self.lru_cache._generate_key(normalized)
        return self.lru_cache.get(key)

    def cache_result(self, query: str, result: dict) -> None:
        """
        Cache result for a query.

        Args:
            query: Query string
            result: Result dictionary to cache
        """
        normalized = self._normalize_query(query)
        key = self.lru_cache._generate_key(normalized)
        self.lru_cache.set(key, result)

    def clear(self) -> None:
        """Clear all cached results."""
        self.lru_cache.clear()


class EmbeddingCache:
    """
    Cache for text embeddings.
    Stores pre-computed embeddings to avoid re-calculation.
    """

    def __init__(self, cache_dir: Path = None):
        """
        Initialize embedding cache.

        Args:
            cache_dir: Directory to store persistent cache files
        """
        self.cache_dir = cache_dir or (DATA_DIR / "embeddings" / "cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.memory_cache = LRUCache(max_size=500, ttl_seconds=86400)  # 24 hours

    def _get_cache_file(self, text_hash: str) -> Path:
        """Get cache file path for a text hash."""
        return self.cache_dir / f"{text_hash}.pkl"

    def get_embedding(self, text: str) -> Optional[Any]:
        """
        Get cached embedding for text.

        Args:
            text: Text string

        Returns:
            Cached embedding array or None
        """
        text_hash = hashlib.md5(text.encode()).hexdigest()

        # Check memory cache first
        cached = self.memory_cache.get(text_hash)
        if cached is not None:
            return cached

        # Check disk cache
        cache_file = self._get_cache_file(text_hash)
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    embedding = pickle.load(f)
                # Store in memory cache
                self.memory_cache.set(text_hash, embedding)
                return embedding
            except Exception:
                return None

        return None

    def cache_embedding(self, text: str, embedding: Any) -> None:
        """
        Cache embedding for text.

        Args:
            text: Text string
            embedding: Embedding array to cache
        """
        text_hash = hashlib.md5(text.encode()).hexdigest()

        # Store in memory cache
        self.memory_cache.set(text_hash, embedding)

        # Store in disk cache
        cache_file = self._get_cache_file(text_hash)
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(embedding, f)
        except Exception:
            pass  # Disk cache is optional

    def clear(self) -> None:
        """Clear all cached embeddings."""
        self.memory_cache.clear()
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                cache_file.unlink()
            except Exception:
                pass


# Global cache instances
query_cache = QueryCache()
embedding_cache = EmbeddingCache()
