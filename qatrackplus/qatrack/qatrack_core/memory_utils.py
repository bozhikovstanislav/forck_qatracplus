"""
Memory optimization utilities for QATrack+ application.

This module provides utilities and decorators to optimize memory usage
and prevent common memory-related performance issues.
"""

import gc
import functools
from typing import Any, Callable, Iterator, Optional, Union

from django.db.models import QuerySet
from django.db.models.manager import Manager


def queryset_iterator(queryset: QuerySet, chunk_size: int = 1000) -> Iterator:
    """
    Iterate over a QuerySet in chunks to avoid loading everything into memory.
    
    Args:
        queryset: Django QuerySet to iterate over
        chunk_size: Number of objects to fetch per chunk
        
    Yields:
        Individual objects from the QuerySet
    """
    pk = 0
    last_pk = queryset.order_by('-pk').first()
    if last_pk is None:
        return
        
    last_pk = last_pk.pk
    
    while pk < last_pk:
        for row in queryset.filter(pk__gt=pk, pk__lte=pk + chunk_size).order_by('pk'):
            pk = row.pk
            yield row
        gc.collect()  # Force garbage collection between chunks


def bulk_process(queryset: QuerySet, process_func: Callable, chunk_size: int = 1000):
    """
    Process a large QuerySet in chunks to avoid memory issues.
    
    Args:
        queryset: Django QuerySet to process
        process_func: Function to call on each object
        chunk_size: Number of objects to process per chunk
    """
    for obj in queryset_iterator(queryset, chunk_size):
        process_func(obj)


def memory_efficient_count(queryset_or_manager: Union[QuerySet, Manager]) -> int:
    """
    Get count without loading objects into memory.
    
    Args:
        queryset_or_manager: QuerySet or Manager to count
        
    Returns:
        Number of objects
    """
    if hasattr(queryset_or_manager, 'count'):
        return queryset_or_manager.count()
    return len(queryset_or_manager)


def memory_efficient_exists(queryset_or_manager: Union[QuerySet, Manager]) -> bool:
    """
    Check if objects exist without loading them into memory.
    
    Args:
        queryset_or_manager: QuerySet or Manager to check
        
    Returns:
        True if objects exist, False otherwise
    """
    if hasattr(queryset_or_manager, 'exists'):
        return queryset_or_manager.exists()
    return bool(queryset_or_manager)


def force_gc():
    """Force garbage collection to free memory."""
    gc.collect()


class MemoryMonitor:
    """Context manager to monitor memory usage."""
    
    def __init__(self, description: str = ""):
        self.description = description
        self.start_objects = 0
        self.end_objects = 0
        
    def __enter__(self):
        gc.collect()
        self.start_objects = len(gc.get_objects())
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        gc.collect()
        self.end_objects = len(gc.get_objects())
        
        if self.description:
            print(f"Memory usage for '{self.description}': "
                  f"{self.end_objects - self.start_objects} objects created")


def memory_efficient_decorator(chunk_size: int = 1000):
    """
    Decorator to make functions memory-efficient when processing QuerySets.
    
    Args:
        chunk_size: Size of chunks to process
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Look for QuerySet arguments and replace with iterators
            new_args = []
            for arg in args:
                if isinstance(arg, QuerySet):
                    new_args.append(queryset_iterator(arg, chunk_size))
                else:
                    new_args.append(arg)
                    
            new_kwargs = {}
            for key, value in kwargs.items():
                if isinstance(value, QuerySet):
                    new_kwargs[key] = queryset_iterator(value, chunk_size)
                else:
                    new_kwargs[key] = value
                    
            try:
                return func(*new_args, **new_kwargs)
            finally:
                force_gc()
                
        return wrapper
    return decorator


def optimize_queryset_memory(queryset: QuerySet) -> QuerySet:
    """
    Optimize QuerySet to use less memory.
    
    Args:
        queryset: QuerySet to optimize
        
    Returns:
        Optimized QuerySet
    """
    # Use defer() to avoid loading unnecessary fields
    # Use only() to load only required fields
    # Use select_related() for forward FKs
    # Use prefetch_related() for reverse FKs and M2M
    
    # This is a generic optimization - specific optimizations
    # should be applied based on actual usage patterns
    return queryset.defer('created', 'modified')


class LazyList:
    """
    A list-like object that loads items on demand to save memory.
    Useful for large datasets that might not be fully accessed.
    """
    
    def __init__(self, queryset: QuerySet, chunk_size: int = 1000):
        self.queryset = queryset
        self.chunk_size = chunk_size
        self._cache = {}
        self._length = None
        
    def __len__(self):
        if self._length is None:
            self._length = self.queryset.count()
        return self._length
        
    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self)))]
            
        if index < 0:
            index += len(self)
            
        if index not in self._cache:
            # Load chunk containing this index
            chunk_start = (index // self.chunk_size) * self.chunk_size
            chunk = list(self.queryset[chunk_start:chunk_start + self.chunk_size])
            
            for i, obj in enumerate(chunk):
                self._cache[chunk_start + i] = obj
                
        return self._cache[index]
        
    def __iter__(self):
        return queryset_iterator(self.queryset, self.chunk_size)


def get_memory_usage():
    """
    Get current memory usage statistics.
    
    Returns:
        Dictionary with memory usage information
    """
    import psutil
    import os
    
    process = psutil.Process(os.getpid())
    memory_info = process.memory_info()
    
    return {
        'rss': memory_info.rss,  # Resident Set Size
        'vms': memory_info.vms,  # Virtual Memory Size
        'percent': process.memory_percent(),
        'objects': len(gc.get_objects()),
    }


# Common optimizations for QATrack+ models
def optimize_test_instances_query(queryset: QuerySet) -> QuerySet:
    """Optimize TestInstance queryset for memory efficiency."""
    return queryset.select_related(
        'unit_test_info__test',
        'unit_test_info__unit', 
        'test_list_instance',
        'status',
    ).defer(
        'comment',
        'skipped',
        'reference',
        'tolerance',
    )


def optimize_unit_test_info_query(queryset: QuerySet) -> QuerySet:
    """Optimize UnitTestInfo queryset for memory efficiency.""" 
    return queryset.select_related(
        'test',
        'unit',
        'reference',
        'tolerance',
    ).defer(
        'test__procedure',
        'test__calculation_procedure',
    )