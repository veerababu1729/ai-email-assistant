"""
Analytics and reporting routes.
"""
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.api.dependencies import get_db, get_current_user
from app.models.email import User, Analytics
from app.schemas.email import AnalyticsResponse
from app.core.monitoring import performance_monitor, db_query_monitor
from app.core.cache import cache_manager, get_analytics_cache_key

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/stats", response_model=list[AnalyticsResponse])
async def get_analytics_stats(
    period: str = Query("24h", description="Time period: 24h, 7d, 30d"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Get analytics statistics for the specified period."""
    # Check cache first
    cache_key = get_analytics_cache_key(period, current_user.id)
    cached_data = cache_manager.get(cache_key)
    if cached_data:
        return cached_data
    
    try:
        # Calculate date range
        now = datetime.utcnow()
        if period == "24h":
            start_date = now - timedelta(hours=24)
        elif period == "7d":
            start_date = now - timedelta(days=7)
        elif period == "30d":
            start_date = now - timedelta(days=30)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid period. Use: 24h, 7d, or 30d"
            )
        
        # Get analytics data
        analytics = db.query(Analytics).filter(
            Analytics.date >= start_date
        ).order_by(Analytics.date.desc()).all()
        
        # Convert to response format
        result = []
        for analytic in analytics:
            result.append(AnalyticsResponse(
                date=analytic.date,
                total_received=analytic.total_received,
                total_processed=analytic.total_processed,
                total_resolved=analytic.total_resolved,
                total_pending=analytic.total_pending,
                positive_sentiment=analytic.positive_sentiment,
                negative_sentiment=analytic.negative_sentiment,
                neutral_sentiment=analytic.neutral_sentiment,
                high_priority=analytic.high_priority,
                medium_priority=analytic.medium_priority,
                low_priority=analytic.low_priority,
                avg_response_time_minutes=analytic.avg_response_time_minutes,
                total_responses_sent=analytic.total_responses_sent,
                ai_generated_responses=analytic.ai_generated_responses,
                manual_responses=analytic.manual_responses,
                processing_accuracy=analytic.processing_accuracy,
                customer_satisfaction=analytic.customer_satisfaction
            ))
        
        # Cache the result for 5 minutes
        cache_manager.set(cache_key, result, 300)
        
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get analytics: {str(e)}"
        )


@router.get("/performance")
async def get_performance_metrics(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get system performance metrics."""
    try:
        system_metrics = performance_monitor.get_system_metrics()
        request_metrics = performance_monitor.get_request_metrics()
        error_metrics = performance_monitor.get_error_metrics()
        custom_metrics = performance_monitor.get_custom_metrics()
        health_status = performance_monitor.get_health_status()
        
        return {
            "system": system_metrics,
            "requests": request_metrics,
            "errors": error_metrics,
            "custom_metrics": custom_metrics,
            "health": health_status,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get performance metrics: {str(e)}"
        )


@router.get("/database")
async def get_database_metrics(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get database performance metrics."""
    try:
        query_metrics = db_query_monitor.get_query_metrics()
        slow_queries = db_query_monitor.get_slow_queries()
        
        return {
            "query_metrics": query_metrics,
            "slow_queries": slow_queries,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get database metrics: {str(e)}"
        )


@router.get("/reports/weekly")
async def get_weekly_report(
    week_start: Optional[str] = Query(None, description="Week start date (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Generate weekly analytics report."""
    try:
        # This would trigger the Celery task for weekly report generation
        from app.tasks.analytics_tasks import generate_weekly_report
        
        task = generate_weekly_report.delay(week_start)
        
        return {
            "message": "Weekly report generation started",
            "task_id": task.id,
            "status": "processing"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate weekly report: {str(e)}"
        )


@router.get("/reports/monthly")
async def get_monthly_report(
    month: Optional[int] = Query(None, description="Month (1-12)"),
    year: Optional[int] = Query(None, description="Year"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """Generate monthly analytics report."""
    try:
        # This would trigger the Celery task for monthly report generation
        from app.tasks.analytics_tasks import generate_monthly_report
        
        task = generate_monthly_report.delay(month, year)
        
        return {
            "message": "Monthly report generation started",
            "task_id": task.id,
            "status": "processing"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate monthly report: {str(e)}"
        )


@router.get("/cache/status")
async def get_cache_status(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get cache status and statistics."""
    try:
        if not cache_manager.is_available():
            return {
                "status": "unavailable",
                "message": "Redis cache is not available"
            }
        
        # Get basic cache info
        cache_info = {
            "status": "available",
            "redis_url": cache_manager.redis_client.connection_pool.connection_kwargs.get('url', 'unknown'),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return cache_info
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cache status: {str(e)}"
        )


@router.post("/cache/clear")
async def clear_cache(
    pattern: Optional[str] = Query(None, description="Cache key pattern to clear"),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Clear cache data."""
    try:
        if not cache_manager.is_available():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Redis cache is not available"
            )
        
        if pattern:
            deleted_count = cache_manager.delete_pattern(pattern)
            return {
                "message": f"Cleared {deleted_count} cache entries matching pattern: {pattern}",
                "deleted_count": deleted_count
            }
        else:
            success = cache_manager.clear_all()
            if success:
                return {
                    "message": "All cache data cleared successfully",
                    "deleted_count": "all"
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to clear cache"
                )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}"
        )
