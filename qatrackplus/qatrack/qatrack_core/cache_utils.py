"""
Cache utilities for QATrack+ application performance optimization.

This module provides decorators and utility functions for caching
frequently accessed data to improve application performance.
"""

import functools
import hashlib
import pickle
from typing import Any, Callable, Optional

from django.core.cache import cache
from django.conf import settings


def memoize(timeout: int = 3600, key_prefix: str = '', vary_on_user: bool = False):
    """
    Decorator to cache function results based on arguments.
    
    Args:
        timeout: Cache timeout in seconds (default: 1 hour)
        key_prefix: Optional prefix for cache key
        vary_on_user: Whether to include user in cache key
        
    Returns:
        Decorated function with caching
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_data = {
                'func': func.__name__,
                'args': args,
                'kwargs': kwargs,
            }
            
            # Include user in cache key if requested
            if vary_on_user and hasattr(args[0], 'user'):
                cache_data['user_id'] = getattr(args[0].user, 'id', 'anonymous')
            
            # Create hash of cache data
            cache_str = pickle.dumps(cache_data, protocol=pickle.HIGHEST_PROTOCOL)
            cache_hash = hashlib.md5(cache_str).hexdigest()
            cache_key = f"{key_prefix}:{cache_hash}" if key_prefix else cache_hash
            
            # Try to get from cache
            result = cache.get(cache_key)
            if result is not None:
                return result
                
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache.set(cache_key, result, timeout=timeout)
            return result
            
        return wrapper
    return decorator


def cached_property(timeout: int = 3600, key_prefix: str = ''):
    """
    Descriptor for caching expensive property calculations.
    
    Args:
        timeout: Cache timeout in seconds
        key_prefix: Optional prefix for cache key
        
    Returns:
        Property descriptor with caching
    """
    def decorator(func: Callable) -> property:
        @functools.wraps(func)
        def wrapper(self):
            # Create cache key from object and property name
            obj_id = getattr(self, 'pk', id(self))
            cache_key = f"{key_prefix}:{self.__class__.__name__}:{obj_id}:{func.__name__}"
            
            result = cache.get(cache_key)
            if result is not None:
                return result
                
            result = func(self)
            cache.set(cache_key, result, timeout=timeout)
            return result
            
        return property(wrapper)
    return decorator


def invalidate_cache_pattern(pattern: str):
    """
    Invalidate all cache keys matching a pattern.
    
    Args:
        pattern: Pattern to match cache keys
    """
    try:
        # This is implementation-specific to cache backend
        # For Redis, we could use SCAN, for memcached this is not possible
        # For now, we'll use a simple approach
        if hasattr(cache, 'delete_pattern'):
            cache.delete_pattern(pattern)
        else:
            # Fallback - just clear relevant known keys
            # In production, consider using cache versioning instead
            pass
    except Exception:
        # Silently fail - cache invalidation should not break the app
        pass


class CacheRegistry:
    """Registry for managing cache keys and invalidation."""
    
    def __init__(self):
        self._keys = {}
        
    def register_key(self, key: str, dependencies: list = None):
        """Register a cache key with its dependencies."""
        self._keys[key] = dependencies or []
        
    def invalidate_dependencies(self, model_name: str):
        """Invalidate cache keys dependent on a model."""
        for key, deps in self._keys.items():
            if model_name in deps:
                cache.delete(key)


# Global cache registry instance
cache_registry = CacheRegistry()


def model_cache_clear(sender, **kwargs):
    """
    Signal handler to clear model-related cache on save/delete.
    Connect this to post_save and post_delete signals.
    """
    model_name = sender._meta.label
    cache_registry.invalidate_dependencies(model_name)
    
    # Clear specific cache patterns
    invalidate_cache_pattern(f"*:{model_name}:*")


# Cache timeout constants
CACHE_SHORT = 300      # 5 minutes
CACHE_MEDIUM = 1800    # 30 minutes  
CACHE_LONG = 3600      # 1 hour
CACHE_VERY_LONG = 86400  # 1 day


def get_or_set_cache(key: str, callable_obj: Callable, timeout: int = CACHE_MEDIUM):
    """
    Get value from cache or set it using callable.
    
    Args:
        key: Cache key
        callable_obj: Function to call if cache miss
        timeout: Cache timeout in seconds
        
    Returns:
        Cached or computed value
    """
    return cache.get_or_set(key, callable_obj, timeout=timeout)


def warm_cache():
    """
    Pre-warm frequently accessed cache entries.
    Call this from management commands or startup.
    """
    from qatrack.service_log.models import ServiceEventStatus
    from qatrack.qa.models import get_utc_tl_ids
    
    # Warm service status colors cache
    get_or_set_cache(
        'service_status_colours',
        lambda: {ses.name: ses.colour for ses in ServiceEventStatus.objects.all()},
        timeout=CACHE_LONG
    )
    
    # Warm active UTC test list IDs
    get_or_set_cache(
        'utc_tl_ids_active',
        lambda: get_utc_tl_ids(active=True),
        timeout=CACHE_MEDIUM
    )