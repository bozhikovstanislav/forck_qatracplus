"""
Performance analysis tools for QATrack+ application.

This module provides tools to analyze and identify performance bottlenecks
in the QATrack+ application.
"""

import time
import functools
import logging
from typing import Any, Callable, Dict, List, Optional
from contextlib import contextmanager

from django.db import connection
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class QueryAnalyzer:
    """Analyze database queries for performance issues."""
    
    def __init__(self):
        self.queries = []
        self.n_plus_one_threshold = 10  # Threshold for detecting N+1 queries
        
    def start_analysis(self):
        """Start query analysis."""
        self.queries = []
        
    def analyze_queries(self) -> Dict[str, Any]:
        """
        Analyze collected queries for performance issues.
        
        Returns:
            Dictionary with analysis results
        """
        if not self.queries:
            return {'error': 'No queries to analyze'}
            
        total_time = sum(float(q.get('time', 0)) for q in self.queries)
        slow_queries = [q for q in self.queries if float(q.get('time', 0)) > 0.1]
        duplicate_queries = self._find_duplicate_queries()
        n_plus_one = self._detect_n_plus_one()
        
        return {
            'total_queries': len(self.queries),
            'total_time': total_time,
            'average_time': total_time / len(self.queries),
            'slow_queries': len(slow_queries),
            'duplicate_queries': len(duplicate_queries),
            'potential_n_plus_one': len(n_plus_one),
            'recommendations': self._generate_recommendations(
                slow_queries, duplicate_queries, n_plus_one
            )
        }
        
    def _find_duplicate_queries(self) -> List[Dict]:
        """Find duplicate queries that could be cached or optimized."""
        query_counts = {}
        for query in self.queries:
            sql = query.get('sql', '')
            # Normalize query by removing parameter values
            normalized = self._normalize_query(sql)
            query_counts[normalized] = query_counts.get(normalized, 0) + 1
            
        return [
            {'sql': sql, 'count': count}
            for sql, count in query_counts.items()
            if count > 2
        ]
        
    def _detect_n_plus_one(self) -> List[Dict]:
        """Detect potential N+1 query problems."""
        patterns = []
        for i, query in enumerate(self.queries):
            if i == 0:
                continue
                
            prev_query = self.queries[i-1]
            # Look for patterns where a SELECT is followed by many similar SELECTs
            if (self._is_similar_query(query.get('sql', ''), prev_query.get('sql', '')) and
                self._count_similar_queries_ahead(i) > self.n_plus_one_threshold):
                patterns.append({
                    'start_index': i,
                    'query': query.get('sql', ''),
                    'count': self._count_similar_queries_ahead(i)
                })
                
        return patterns
        
    def _normalize_query(self, sql: str) -> str:
        """Normalize SQL query by removing parameter values."""
        import re
        # Remove numbers that might be IDs
        normalized = re.sub(r'\b\d+\b', 'X', sql)
        # Remove quoted strings
        normalized = re.sub(r"'[^']*'", "'X'", normalized)
        return normalized.strip()
        
    def _is_similar_query(self, query1: str, query2: str) -> bool:
        """Check if two queries are similar (potential N+1 pattern)."""
        return self._normalize_query(query1) == self._normalize_query(query2)
        
    def _count_similar_queries_ahead(self, start_index: int) -> int:
        """Count how many similar queries follow the given index."""
        base_query = self.queries[start_index].get('sql', '')
        normalized_base = self._normalize_query(base_query)
        
        count = 0
        for i in range(start_index + 1, min(start_index + 20, len(self.queries))):
            if self._normalize_query(self.queries[i].get('sql', '')) == normalized_base:
                count += 1
            else:
                break
                
        return count
        
    def _generate_recommendations(self, slow_queries: List, duplicates: List, 
                                n_plus_one: List) -> List[str]:
        """Generate optimization recommendations."""
        recommendations = []
        
        if slow_queries:
            recommendations.append(
                f"Found {len(slow_queries)} slow queries (>0.1s). "
                "Consider adding database indexes or optimizing query logic."
            )
            
        if duplicates:
            recommendations.append(
                f"Found {len(duplicates)} duplicate query patterns. "
                "Consider caching results or using select_related/prefetch_related."
            )
            
        if n_plus_one:
            recommendations.append(
                f"Found {len(n_plus_one)} potential N+1 query patterns. "
                "Use select_related() for foreign keys or prefetch_related() for reverse relations."
            )
            
        return recommendations


@contextmanager
def query_analysis():
    """Context manager for analyzing queries within a code block."""
    analyzer = QueryAnalyzer()
    analyzer.start_analysis()
    
    # Store initial query count
    initial_queries = len(connection.queries)
    
    try:
        yield analyzer
    finally:
        # Collect queries that were executed in this context
        new_queries = connection.queries[initial_queries:]
        analyzer.queries = new_queries


def performance_monitor(func: Optional[Callable] = None, *, 
                       log_slow: bool = True, 
                       threshold: float = 1.0,
                       analyze_queries: bool = False):
    """
    Decorator to monitor function performance.
    
    Args:
        log_slow: Whether to log slow function calls
        threshold: Time threshold in seconds for logging
        analyze_queries: Whether to analyze database queries
    """
    def decorator(f: Callable) -> Callable:
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            start_queries = len(connection.queries) if analyze_queries else 0
            
            try:
                result = f(*args, **kwargs)
                return result
            finally:
                end_time = time.time()
                duration = end_time - start_time
                
                if log_slow and duration > threshold:
                    func_name = f"{f.__module__}.{f.__name__}"
                    logger.warning(
                        f"Slow function call: {func_name} took {duration:.2f}s"
                    )
                    
                    if analyze_queries:
                        end_queries = len(connection.queries)
                        query_count = end_queries - start_queries
                        logger.warning(
                            f"Function {func_name} executed {query_count} database queries"
                        )
                        
        return wrapper
        
    if func is None:
        return decorator
    else:
        return decorator(func)


class CacheAnalyzer:
    """Analyze cache usage and effectiveness."""
    
    def __init__(self):
        self.cache_hits = 0
        self.cache_misses = 0
        self.cache_operations = []
        
    def record_hit(self, key: str):
        """Record a cache hit."""
        self.cache_hits += 1
        self.cache_operations.append(('hit', key, time.time()))
        
    def record_miss(self, key: str):
        """Record a cache miss."""
        self.cache_misses += 1
        self.cache_operations.append(('miss', key, time.time()))
        
    def get_hit_rate(self) -> float:
        """Get cache hit rate as percentage."""
        total = self.cache_hits + self.cache_misses
        if total == 0:
            return 0.0
        return (self.cache_hits / total) * 100
        
    def get_analysis(self) -> Dict[str, Any]:
        """Get cache analysis results."""
        return {
            'hit_rate': self.get_hit_rate(),
            'total_hits': self.cache_hits,
            'total_misses': self.cache_misses,
            'total_operations': len(self.cache_operations),
        }


def profile_view(view_func: Callable) -> Callable:
    """
    Decorator to profile Django views.
    
    Args:
        view_func: View function to profile
        
    Returns:
        Decorated view function
    """
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not settings.DEBUG:
            return view_func(request, *args, **kwargs)
            
        with query_analysis() as analyzer:
            start_time = time.time()
            
            try:
                response = view_func(request, *args, **kwargs)
                return response
            finally:
                end_time = time.time()
                duration = end_time - start_time
                
                # Log performance data
                view_name = f"{view_func.__module__}.{view_func.__name__}"
                analysis = analyzer.analyze_queries()
                
                logger.info(
                    f"View {view_name}: {duration:.2f}s, "
                    f"{analysis.get('total_queries', 0)} queries"
                )
                
                if analysis.get('recommendations'):
                    logger.warning(
                        f"Performance recommendations for {view_name}: "
                        f"{'; '.join(analysis['recommendations'])}"
                    )
                    
    return wrapper


def get_optimization_suggestions() -> List[str]:
    """
    Generate optimization suggestions based on current system state.
    
    Returns:
        List of optimization suggestions
    """
    suggestions = []
    
    # Check cache configuration
    if not hasattr(settings, 'CACHES') or not settings.CACHES.get('default'):
        suggestions.append("Configure Django caching to improve performance")
        
    # Check debug mode
    if settings.DEBUG:
        suggestions.append("Disable DEBUG mode in production for better performance")
        
    # Check database configuration
    if settings.DATABASES.get('default', {}).get('ENGINE') == 'django.db.backends.sqlite3':
        suggestions.append("Consider using PostgreSQL or MySQL for better performance in production")
        
    # Check for common performance settings
    if not getattr(settings, 'USE_TZ', True):
        suggestions.append("Enable timezone support (USE_TZ=True) for better datetime handling")
        
    return suggestions


# Example usage functions
def analyze_slow_views():
    """Analyze and report slow views."""
    # This would typically be called from a management command
    # to analyze logged performance data
    pass


def generate_performance_report():
    """Generate a comprehensive performance report."""
    suggestions = get_optimization_suggestions()
    
    report = {
        'timestamp': time.time(),
        'suggestions': suggestions,
        'database_backend': settings.DATABASES.get('default', {}).get('ENGINE'),
        'cache_backend': getattr(settings, 'CACHES', {}).get('default', {}).get('BACKEND'),
        'debug_mode': settings.DEBUG,
    }
    
    return report