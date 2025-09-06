"""
WebSocket endpoints for real-time communication.
"""
import json
import logging
from typing import Optional
from fastapi import WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.routing import APIRouter

from app.websocket.connection_manager import manager
from app.core.security import verify_token
from app.database import get_db
from app.models.email import User

router = APIRouter()
logger = logging.getLogger(__name__)


async def get_current_user_from_token(token: str, db = Depends(get_db)):
    """Get current user from JWT token."""
    try:
        payload = verify_token(token)
        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )
        
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        return user
    except Exception as e:
        logger.error(f"Error validating token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token validation failed"
        )


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: Optional[str] = None):
    """
    WebSocket endpoint for real-time updates.
    
    Query parameters:
    - token: JWT token for authentication
    """
    user = None
    
    if token:
        try:
            # Validate token and get user
            payload = verify_token(token)
            if payload:
                user_id = payload.get("sub")
                if user_id:
                    # Get user from database
                    from app.database import SessionLocal
                    db = SessionLocal()
                    user = db.query(User).filter(User.id == int(user_id)).first()
                    db.close()
        except Exception as e:
            logger.error(f"Error validating WebSocket token: {e}")
    
    # Connect to WebSocket
    await manager.connect(websocket, user.id if user else None)
    
    try:
        while True:
            # Wait for messages from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                message_type = message.get("type")
                
                if message_type == "ping":
                    # Respond to ping with pong
                    await manager.send_personal_message(
                        json.dumps({"type": "pong", "timestamp": message.get("timestamp")}),
                        websocket
                    )
                
                elif message_type == "subscribe":
                    # Handle subscription to specific channels
                    channels = message.get("channels", [])
                    logger.info(f"User {user.id if user else 'anonymous'} subscribed to channels: {channels}")
                
                elif message_type == "unsubscribe":
                    # Handle unsubscription from channels
                    channels = message.get("channels", [])
                    logger.info(f"User {user.id if user else 'anonymous'} unsubscribed from channels: {channels}")
                
                else:
                    logger.warning(f"Unknown message type: {message_type}")
                    
            except json.JSONDecodeError:
                logger.error("Invalid JSON received from WebSocket")
                await manager.send_personal_message(
                    json.dumps({"type": "error", "message": "Invalid JSON"}),
                    websocket
                )
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
                await manager.send_personal_message(
                    json.dumps({"type": "error", "message": "Processing error"}),
                    websocket
                )
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id if user else None)
        logger.info(f"WebSocket disconnected for user {user.id if user else 'anonymous'}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, user.id if user else None)


@router.websocket("/ws/public")
async def public_websocket_endpoint(websocket: WebSocket):
    """
    Public WebSocket endpoint for non-authenticated connections.
    """
    await manager.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                message_type = message.get("type")
                
                if message_type == "ping":
                    await manager.send_personal_message(
                        json.dumps({"type": "pong", "timestamp": message.get("timestamp")}),
                        websocket
                    )
                else:
                    logger.warning(f"Unknown message type from public connection: {message_type}")
                    
            except json.JSONDecodeError:
                logger.error("Invalid JSON received from public WebSocket")
                await manager.send_personal_message(
                    json.dumps({"type": "error", "message": "Invalid JSON"}),
                    websocket
                )
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("Public WebSocket disconnected")
    except Exception as e:
        logger.error(f"Public WebSocket error: {e}")
        manager.disconnect(websocket)


# WebSocket event handlers
async def send_email_update(email_data: dict, user_id: int = None):
    """Send email update to WebSocket clients."""
    message = {
        "type": "email_updated",
        "data": email_data,
        "timestamp": email_data.get("timestamp")
    }
    
    if user_id:
        await manager.send_to_user(json.dumps(message), user_id)
    else:
        await manager.broadcast_to_authenticated(json.dumps(message))


async def send_new_email(email_data: dict):
    """Send new email notification to all authenticated users."""
    message = {
        "type": "email_received",
        "data": email_data,
        "timestamp": email_data.get("timestamp")
    }
    
    await manager.broadcast_to_authenticated(json.dumps(message))


async def send_response_generated(response_data: dict, user_id: int = None):
    """Send response generated notification."""
    message = {
        "type": "response_generated",
        "data": response_data,
        "timestamp": response_data.get("timestamp")
    }
    
    if user_id:
        await manager.send_to_user(json.dumps(message), user_id)
    else:
        await manager.broadcast_to_authenticated(json.dumps(message))


async def send_analytics_update(analytics_data: dict):
    """Send analytics update to all authenticated users."""
    message = {
        "type": "analytics_updated",
        "data": analytics_data,
        "timestamp": analytics_data.get("timestamp")
    }
    
    await manager.broadcast_to_authenticated(json.dumps(message))


async def send_system_notification(notification: dict):
    """Send system notification to all authenticated users."""
    message = {
        "type": "system_notification",
        "data": notification,
        "timestamp": notification.get("timestamp")
    }
    
    await manager.broadcast_to_authenticated(json.dumps(message))
