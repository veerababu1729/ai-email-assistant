"""
Performance monitoring and metrics collection.
"""
import time
import logging
from typing import Dict, Any, Optional
from functools import wraps
from datetime import datetime, timedelta
from collections import defaultdict, deque
import psutil
import threading

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Performance monitoring and metrics collection."""
    
    def __init__(self):
        """Initialize performance monitor."""
        self.metrics = defaultdict(list)
        self.request_times = deque(maxlen=1000)
        self.error_counts = defaultdict(int)
        self.active_connections = 0
        self.start_time = datetime.utcnow()
        self._lock = threading.Lock()
    
    def record_request_time(self, endpoint: str, method: str, duration: float, status_code: int):
        """Record request timing metrics."""
        with self._lock:
            self.request_times.append({
                'endpoint': endpoint,
                'method': method,
                'duration': duration,
                'status_code': status_code,
                'timestamp': datetime.utcnow()
            })
    
    def record_error(self, error_type: str, endpoint: str = None):
        """Record error occurrence."""
        with self._lock:
            key = f"{error_type}:{endpoint}" if endpoint else error_type
            self.error_counts[key] += 1
    
    def record_metric(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record custom metric."""
        with self._lock:
            self.metrics[name].append({
                'value': value,
                'tags': tags or {},
                'timestamp': datetime.utcnow()
            })
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics."""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                'cpu_percent': cpu_percent,
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'percent': memory.percent,
                    'used': memory.used
                },
                'disk': {
                    'total': disk.total,
                    'used': disk.used,
                    'free': disk.free,
                    'percent': (disk.used / disk.total) * 100
                },
                'uptime_seconds': (datetime.utcnow() - self.start_time).total_seconds()
            }
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {}
    
    def get_request_metrics(self) -> Dict[str, Any]:
        """Get request performance metrics."""
        with self._lock:
            if not self.request_times:
                return {
                    'total_requests': 0,
                    'avg_response_time': 0,
                    'min_response_time': 0,
                    'max_response_time': 0,
                    'requests_per_second': 0,
                    'status_codes': {}
                }
            
            durations = [r['duration'] for r in self.request_times]
            status_codes = defaultdict(int)
            
            for request in self.request_times:
                status_codes[request['status_code']] += 1
            
            # Calculate requests per second (last minute)
            now = datetime.utcnow()
            recent_requests = [
                r for r in self.request_times
                if (now - r['timestamp']).total_seconds() <= 60
            ]
            
            return {
                'total_requests': len(self.request_times),
                'avg_response_time': sum(durations) / len(durations),
                'min_response_time': min(durations),
                'max_response_time': max(durations),
                'requests_per_second': len(recent_requests) / 60,
                'status_codes': dict(status_codes)
            }
    
    def get_error_metrics(self) -> Dict[str, int]:
        """Get error metrics."""
        with self._lock:
            return dict(self.error_counts)
    
    def get_custom_metrics(self) -> Dict[str, Any]:
        """Get custom metrics summary."""
        with self._lock:
            result = {}
            for name, values in self.metrics.items():
                if values:
                    numeric_values = [v['value'] for v in values if isinstance(v['value'], (int, float))]
                    if numeric_values:
                        result[name] = {
                            'count': len(numeric_values),
                            'avg': sum(numeric_values) / len(numeric_values),
                            'min': min(numeric_values),
                            'max': max(numeric_values),
                            'latest': values[-1]['value']
                        }
            return result
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall health status."""
        system_metrics = self.get_system_metrics()
        request_metrics = self.get_request_metrics()
        error_metrics = self.get_error_metrics()
        
        # Determine health status
        health_status = "healthy"
        issues = []
        
        # Check CPU usage
        if system_metrics.get('cpu_percent', 0) > 80:
            health_status = "warning"
            issues.append("High CPU usage")
        
        # Check memory usage
        if system_metrics.get('memory', {}).get('percent', 0) > 85:
            health_status = "warning"
            issues.append("High memory usage")
        
        # Check disk usage
        if system_metrics.get('disk', {}).get('percent', 0) > 90:
            health_status = "critical"
            issues.append("High disk usage")
        
        # Check error rate
        total_requests = request_metrics.get('total_requests', 0)
        total_errors = sum(error_metrics.values())
        if total_requests > 0 and (total_errors / total_requests) > 0.1:
            health_status = "warning"
            issues.append("High error rate")
        
        # Check response time
        avg_response_time = request_metrics.get('avg_response_time', 0)
        if avg_response_time > 5.0:  # 5 seconds
            health_status = "warning"
            issues.append("Slow response times")
        
        return {
            'status': health_status,
            'issues': issues,
            'timestamp': datetime.utcnow().isoformat(),
            'system': system_metrics,
            'requests': request_metrics,
            'errors': error_metrics
        }
    
    def reset_metrics(self):
        """Reset all metrics."""
        with self._lock:
            self.metrics.clear()
            self.request_times.clear()
            self.error_counts.clear()
            self.start_time = datetime.utcnow()


# Global performance monitor instance
performance_monitor = PerformanceMonitor()


def monitor_performance(func):
    """Decorator to monitor function performance."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            # Record success metrics
            performance_monitor.record_metric(
                f"{func.__name__}_duration",
                duration
            )
            
            return result
        except Exception as e:
            duration = time.time() - start_time
            
            # Record error metrics
            performance_monitor.record_error(
                f"{func.__name__}_error",
                str(type(e).__name__)
            )
            performance_monitor.record_metric(
                f"{func.__name__}_error_duration",
                duration
            )
            
            raise
    return wrapper


def monitor_api_request(endpoint: str, method: str):
    """Decorator to monitor API request performance."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status_code = getattr(e, 'status_code', 500)
                performance_monitor.record_error(
                    f"api_error:{endpoint}",
                    str(type(e).__name__)
                )
                raise
            finally:
                duration = time.time() - start_time
                performance_monitor.record_request_time(
                    endpoint, method, duration, status_code
                )
        
        return wrapper
    return decorator


class DatabaseQueryMonitor:
    """Monitor database query performance."""
    
    def __init__(self):
        self.query_times = deque(maxlen=1000)
        self.slow_queries = deque(maxlen=100)
        self._lock = threading.Lock()
    
    def record_query(self, query: str, duration: float, rows_returned: int = 0):
        """Record database query performance."""
        with self._lock:
            query_info = {
                'query': query[:200],  # Truncate long queries
                'duration': duration,
                'rows_returned': rows_returned,
                'timestamp': datetime.utcnow()
            }
            
            self.query_times.append(query_info)
            
            # Track slow queries (> 1 second)
            if duration > 1.0:
                self.slow_queries.append(query_info)
    
    def get_query_metrics(self) -> Dict[str, Any]:
        """Get database query metrics."""
        with self._lock:
            if not self.query_times:
                return {
                    'total_queries': 0,
                    'avg_duration': 0,
                    'slow_queries': 0,
                    'queries_per_second': 0
                }
            
            durations = [q['duration'] for q in self.query_times]
            
            # Calculate queries per second (last minute)
            now = datetime.utcnow()
            recent_queries = [
                q for q in self.query_times
                if (now - q['timestamp']).total_seconds() <= 60
            ]
            
            return {
                'total_queries': len(self.query_times),
                'avg_duration': sum(durations) / len(durations),
                'min_duration': min(durations),
                'max_duration': max(durations),
                'slow_queries': len(self.slow_queries),
                'queries_per_second': len(recent_queries) / 60
            }
    
    def get_slow_queries(self) -> list:
        """Get list of slow queries."""
        with self._lock:
            return list(self.slow_queries)


# Global database query monitor
db_query_monitor = DatabaseQueryMonitor()


def monitor_db_query(func):
    """Decorator to monitor database query performance."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            
            # Record query metrics
            db_query_monitor.record_query(
                func.__name__,
                duration,
                len(result) if isinstance(result, (list, tuple)) else 1
            )
            
            return result
        except Exception as e:
            duration = time.time() - start_time
            
            # Record error
            performance_monitor.record_error(
                f"db_query_error:{func.__name__}",
                str(type(e).__name__)
            )
            
            raise
    return wrapper
