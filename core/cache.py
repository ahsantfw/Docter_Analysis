"""
Caching System for Healthcare Text-to-SQL System
Provides query result caching and schema metadata caching for improved performance
"""

import time
import hashlib
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    data: Any
    timestamp: float
    ttl: float  # Time to live in seconds
    hit_count: int = 0
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired"""
        return time.time() - self.timestamp > self.ttl
    
    def is_valid(self) -> bool:
        """Check if cache entry is valid (not expired)"""
        return not self.is_expired()

class QueryCache:
    """Simple in-memory cache for query results"""
    
    def __init__(self, default_ttl: int = 300):  # 5 minutes default
        self.cache: Dict[str, CacheEntry] = {}
        self.default_ttl = default_ttl
        self.max_size = 1000  # Maximum number of cache entries
        self.hit_count = 0
        self.miss_count = 0
    
    def _generate_key(self, query: str, table_name: str) -> str:
        """Generate cache key from query and table name"""
        key_string = f"{table_name}:{query}"
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, query: str, table_name: str) -> Optional[Any]:
        """Get cached result for query"""
        key = self._generate_key(query, table_name)
        
        if key in self.cache:
            entry = self.cache[key]
            if entry.is_valid():
                entry.hit_count += 1
                self.hit_count += 1
                logger.debug(f"Cache hit for query: {query[:50]}...")
                return entry.data
            else:
                # Remove expired entry
                del self.cache[key]
        
        self.miss_count += 1
        logger.debug(f"Cache miss for query: {query[:50]}...")
        return None
    
    def set(self, query: str, table_name: str, data: Any, ttl: Optional[int] = None) -> None:
        """Cache query result"""
        key = self._generate_key(query, table_name)
        ttl = ttl or self.default_ttl
        
        # Remove oldest entries if cache is full
        if len(self.cache) >= self.max_size:
            self._evict_oldest()
        
        self.cache[key] = CacheEntry(
            data=data,
            timestamp=time.time(),
            ttl=ttl
        )
        
        logger.debug(f"Cached result for query: {query[:50]}...")
    
    def _evict_oldest(self) -> None:
        """Remove oldest cache entry"""
        if not self.cache:
            return
        
        oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k].timestamp)
        del self.cache[oldest_key]
        logger.debug("Evicted oldest cache entry")
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self.cache.clear()
        self.hit_count = 0
        self.miss_count = 0
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.hit_count + self.miss_count
        hit_rate = (self.hit_count / total_requests * 100) if total_requests > 0 else 0
        
        return {
            "total_entries": len(self.cache),
            "hit_count": self.hit_count,
            "miss_count": self.miss_count,
            "hit_rate": round(hit_rate, 2),
            "max_size": self.max_size
        }
    
    def cleanup_expired(self) -> int:
        """Remove expired entries and return count of removed entries"""
        expired_keys = [key for key, entry in self.cache.items() if entry.is_expired()]
        
        for key in expired_keys:
            del self.cache[key]
        
        if expired_keys:
            logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
        
        return len(expired_keys)

class SchemaCache:
    """Cache for schema metadata"""
    
    def __init__(self, ttl: int = 3600):  # 1 hour default
        self.cache: Dict[str, CacheEntry] = {}
        self.default_ttl = ttl
    
    def get_schema(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Get cached schema for table"""
        if table_name in self.cache:
            entry = self.cache[table_name]
            if entry.is_valid():
                entry.hit_count += 1
                return entry.data
            else:
                del self.cache[table_name]
        return None
    
    def set_schema(self, table_name: str, schema: Dict[str, Any]) -> None:
        """Cache schema for table"""
        self.cache[table_name] = CacheEntry(
            data=schema,
            timestamp=time.time(),
            ttl=self.default_ttl
        )
        logger.debug(f"Cached schema for table: {table_name}")
    
    def clear(self) -> None:
        """Clear all cached schemas"""
        self.cache.clear()
        logger.info("Schema cache cleared")

class CacheManager:
    """Main cache manager for the system"""
    
    def __init__(self, query_ttl: int = 300, schema_ttl: int = 3600):
        self.query_cache = QueryCache(default_ttl=query_ttl)
        self.schema_cache = SchemaCache(ttl=schema_ttl)
        self.enabled = True
    
    def get_query_result(self, query: str, table_name: str) -> Optional[Tuple[List[Dict], float]]:
        """Get cached query result"""
        if not self.enabled:
            return None
        return self.query_cache.get(query, table_name)
    
    def set_query_result(self, query: str, table_name: str, result: Tuple[List[Dict], float], ttl: Optional[int] = None) -> None:
        """Cache query result"""
        if not self.enabled:
            return
        self.query_cache.set(query, table_name, result, ttl)
    
    def get_schema(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Get cached schema"""
        if not self.enabled:
            return None
        return self.schema_cache.get_schema(table_name)
    
    def set_schema(self, table_name: str, schema: Dict[str, Any]) -> None:
        """Cache schema"""
        if not self.enabled:
            return
        self.schema_cache.set_schema(table_name, schema)
    
    def clear_all(self) -> None:
        """Clear all caches"""
        self.query_cache.clear()
        self.schema_cache.clear()
        logger.info("All caches cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "query_cache": self.query_cache.get_stats(),
            "schema_cache": {
                "total_entries": len(self.schema_cache.cache),
                "tables": list(self.schema_cache.cache.keys())
            },
            "enabled": self.enabled
        }
    
    def cleanup(self) -> int:
        """Cleanup expired entries"""
        query_cleaned = self.query_cache.cleanup_expired()
        schema_cleaned = 0
        
        # Clean schema cache
        expired_schemas = [key for key, entry in self.schema_cache.cache.items() if entry.is_expired()]
        for key in expired_schemas:
            del self.schema_cache.cache[key]
        schema_cleaned = len(expired_schemas)
        
        total_cleaned = query_cleaned + schema_cleaned
        if total_cleaned > 0:
            logger.info(f"Cleaned up {total_cleaned} expired cache entries")
        
        return total_cleaned
    
    def disable(self) -> None:
        """Disable caching"""
        self.enabled = False
        logger.info("Caching disabled")
    
    def enable(self) -> None:
        """Enable caching"""
        self.enabled = True
        logger.info("Caching enabled")

# Global cache manager instance
cache_manager = CacheManager()
