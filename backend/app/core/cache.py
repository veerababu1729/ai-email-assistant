"""
Redis caching utilities for performance optimization.
"""
import json
import logging
from typing import Any, Optional, Union
from datetime import timedelta
import redis
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheManager:
    """Redis cache manager for application caching."""
    
    def __init__(self):
        """Initialize Redis connection."""
        try:
            self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
            # Test connection
            self.redis_client.ping()
            logger.info("Redis cache connected successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    def is_available(self) -> bool:
        """Check if Redis cache is available."""
        return self.redis_client is not None
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self.is_available():
            return None
        
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, expire: Optional[Union[int, timedelta]] = None) -> bool:
        """Set value in cache with optional expiration."""
        if not self.is_available():
            return False
        
        try:
            serialized_value = json.dumps(value, default=str)
            if expire:
                self.redis_client.setex(key, expire, serialized_value)
            else:
                self.redis_client.set(key, serialized_value)
            return True
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache."""
        if not self.is_available():
            return False
        
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        if not self.is_available():
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error deleting cache pattern {pattern}: {e}")
            return 0
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        if not self.is_available():
            return False
        
        try:
            return bool(self.redis_client.exists(key))
        except Exception as e:
            logger.error(f"Error checking cache key {key}: {e}")
            return False
    
    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment numeric value in cache."""
        if not self.is_available():
            return None
        
        try:
            return self.redis_client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Error incrementing cache key {key}: {e}")
            return None
    
    def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for key."""
        if not self.is_available():
            return False
        
        try:
            return bool(self.redis_client.expire(key, seconds))
        except Exception as e:
            logger.error(f"Error setting expiration for key {key}: {e}")
            return False
    
    def get_or_set(self, key: str, func, expire: Optional[Union[int, timedelta]] = None) -> Any:
        """Get value from cache or set it using function if not exists."""
        value = self.get(key)
        if value is not None:
            return value
        
        # Value not in cache, compute it
        computed_value = func()
        self.set(key, computed_value, expire)
        return computed_value
    
    def clear_all(self) -> bool:
        """Clear all cache data."""
        if not self.is_available():
            return False
        
        try:
            self.redis_client.flushdb()
            return True
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False


# Global cache manager instance
cache_manager = CacheManager()


# Cache decorators
def cached(key_prefix: str, expire: Optional[Union[int, timedelta]] = None):
    """Decorator to cache function results."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            cache_key = f"{key_prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached_result = cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Compute result
            result = func(*args, **kwargs)
            
            # Store in cache
            cache_manager.set(cache_key, result, expire)
            
            return result
        return wrapper
    return decorator


def cache_invalidate(pattern: str):
    """Decorator to invalidate cache after function execution."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            cache_manager.delete_pattern(pattern)
            return result
        return wrapper
    return decorator


# Cache key generators
def get_email_cache_key(email_id: int) -> str:
    """Generate cache key for email."""
    return f"email:{email_id}"


def get_user_cache_key(user_id: int) -> str:
    """Generate cache key for user."""
    return f"user:{user_id}"


def get_dashboard_cache_key(user_id: int) -> str:
    """Generate cache key for dashboard data."""
    return f"dashboard:{user_id}"


def get_analytics_cache_key(period: str, user_id: Optional[int] = None) -> str:
    """Generate cache key for analytics data."""
    if user_id:
        return f"analytics:{period}:{user_id}"
    return f"analytics:{period}"


def get_emails_list_cache_key(user_id: int, page: int, limit: int, filters: dict) -> str:
    """Generate cache key for emails list."""
    filter_str = json.dumps(filters, sort_keys=True)
    return f"emails_list:{user_id}:{page}:{limit}:{hash(filter_str)}"
