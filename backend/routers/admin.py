from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import AuditLog, AgentPermission, Transaction, ChatSession, ChatMessage, User
from auth import get_current_user
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import os

router = APIRouter()

def require_admin_role(current_user: User = Depends(get_current_user)):
    """Require admin role for access"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

class PermissionUpdate(BaseModel):
    agent_name: str
    permission: str
    role: str
    enabled: bool

class RolePermissionUpdate(BaseModel):
    role: str
    agent_name: str
    permission: str
    enabled: bool

class AuditLogResponse(BaseModel):
    id: int
    agent_name: str
    action: str
    details: str
    user_id: str
    timestamp: datetime
    success: bool

class PermissionResponse(BaseModel):
    id: int
    agent_name: str
    permission: str
    role: str
    enabled: bool
    created_at: datetime
    updated_at: datetime

class DashboardStats(BaseModel):
    total_transactions: int
    successful_transactions: int
    failed_transactions: int
    total_revenue: float
    active_sessions: int
    recent_audit_logs: List[AuditLogResponse]

@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Get dashboard statistics"""
    # Get transaction stats
    total_transactions = db.query(Transaction).count()
    successful_transactions = db.query(Transaction).filter(
        Transaction.status == "completed"
    ).count()
    failed_transactions = db.query(Transaction).filter(
        Transaction.status == "failed"
    ).count()
    
    # Calculate total revenue
    completed_transactions = db.query(Transaction).filter(
        Transaction.status == "completed"
    ).all()
    total_revenue = sum(t.total_amount for t in completed_transactions)
    
    # Get active sessions (last 24 hours)
    active_sessions = db.query(ChatSession).filter(
        ChatSession.last_activity >= datetime.utcnow() - timedelta(hours=24)
    ).count()
    
    # Get recent audit logs
    recent_logs = db.query(AuditLog).order_by(
        AuditLog.timestamp.desc()
    ).limit(10).all()
    
    recent_audit_logs = [
        AuditLogResponse(
            id=log.id,
            agent_name=log.agent_name,
            action=log.action,
            details=log.details,
            user_id=log.user_id,
            timestamp=log.timestamp,
            success=log.success
        )
        for log in recent_logs
    ]
    
    return DashboardStats(
        total_transactions=total_transactions,
        successful_transactions=successful_transactions,
        failed_transactions=failed_transactions,
        total_revenue=total_revenue,
        active_sessions=active_sessions,
        recent_audit_logs=recent_audit_logs
    )

@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(
    agent_name: Optional[str] = None,
    user_id: Optional[str] = None,
    limit: int = 100,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Get audit logs with optional filtering"""
    query = db.query(AuditLog)
    
    if agent_name:
        query = query.filter(AuditLog.agent_name == agent_name)
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    
    logs = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
    
    return [
        AuditLogResponse(
            id=log.id,
            agent_name=log.agent_name,
            action=log.action,
            details=log.details,
            user_id=log.user_id,
            timestamp=log.timestamp,
            success=log.success
        )
        for log in logs
    ]

@router.get("/permissions", response_model=List[PermissionResponse])
async def get_permissions(
    role: Optional[str] = None,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Get agent permissions, optionally filtered by role"""
    query = db.query(AgentPermission)
    
    # If no specific role requested, filter by current user's role
    if not role:
        role = current_user.role
    
    query = query.filter(AgentPermission.role == role)
    
    permissions = query.all()
    
    return [
        PermissionResponse(
            id=p.id,
            agent_name=p.agent_name,
            permission=p.permission,
            role=p.role,
            enabled=p.enabled,
            created_at=p.created_at,
            updated_at=p.updated_at
        )
        for p in permissions
    ]

@router.post("/permissions")
async def update_permission(
    permission_update: PermissionUpdate,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Update agent permission for specific role"""
    # Check if permission exists for this role
    permission = db.query(AgentPermission).filter(
        AgentPermission.agent_name == permission_update.agent_name,
        AgentPermission.permission == permission_update.permission,
        AgentPermission.role == permission_update.role
    ).first()
    
    if permission:
        permission.enabled = permission_update.enabled
        permission.updated_at = datetime.utcnow()
    else:
        permission = AgentPermission(
            agent_name=permission_update.agent_name,
            permission=permission_update.permission,
            role=permission_update.role,
            enabled=permission_update.enabled
        )
        db.add(permission)
    
    db.commit()
    
    return {"message": "Permission updated successfully"}

@router.post("/permissions/initialize")
async def initialize_permissions(
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Initialize role-based default permissions for agents"""
    
    # Clear existing permissions
    db.query(AgentPermission).delete()
    
    # Define role-based permissions
    role_permissions = {
        "user": {
            "orchestrator_agent": [
                "catalog_read", "agent_call", "database_read", "api_call",
                "file_read"
            ],
            "checkout_agent": [
                "use_transaction_token", "database_read"
            ]
        },
        "analyst": {
            "orchestrator_agent": [
                "catalog_read", "agent_call", "database_read", "api_call",
                "file_read"
            ],
            "checkout_agent": [
                "database_read"  # Only database read, no transaction token
            ]
        },
        "admin": {
            "orchestrator_agent": [
                "catalog_read", "agent_call", "database_read", "api_call",
                "file_read"
            ],
            "checkout_agent": [
                "use_transaction_token", "database_read"  # Admin can use transaction token
            ]
        }
    }
    
    # Create permissions for each role
    for role, agents in role_permissions.items():
        for agent_name, permissions in agents.items():
            for permission in permissions:
                new_permission = AgentPermission(
                    agent_name=agent_name,
                    permission=permission,
                    role=role,
                    enabled=True
                )
                db.add(new_permission)
    
    db.commit()
    
    return {"message": "Role-based permissions initialized successfully"}

@router.post("/permissions/role")
async def update_role_permission(
    role_permission_update: RolePermissionUpdate,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Update permission for a specific role"""
    # Check if permission exists for this role
    permission = db.query(AgentPermission).filter(
        AgentPermission.agent_name == role_permission_update.agent_name,
        AgentPermission.permission == role_permission_update.permission,
        AgentPermission.role == role_permission_update.role
    ).first()
    
    if permission:
        permission.enabled = role_permission_update.enabled
        permission.updated_at = datetime.utcnow()
    else:
        permission = AgentPermission(
            agent_name=role_permission_update.agent_name,
            permission=role_permission_update.permission,
            role=role_permission_update.role,
            enabled=role_permission_update.enabled
        )
        db.add(permission)
    
    db.commit()
    
    return {"message": "Role permission updated successfully"}

@router.get("/permissions/roles")
async def get_role_permissions(
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Get permissions organized by role"""
    permissions = db.query(AgentPermission).all()
    
    # Organize permissions by role
    role_permissions = {}
    for p in permissions:
        if p.role not in role_permissions:
            role_permissions[p.role] = {}
        if p.agent_name not in role_permissions[p.role]:
            role_permissions[p.role][p.agent_name] = []
        
        role_permissions[p.role][p.agent_name].append({
            "permission": p.permission,
            "enabled": p.enabled,
            "id": p.id
        })
    
    return role_permissions

@router.get("/transactions")
async def get_transactions(
    status: Optional[str] = None,
    user_id: Optional[int] = None,
    transaction_id: Optional[int] = None,
    limit: int = 100,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Get transaction history with filtering"""
    query = db.query(Transaction)
    
    if status:
        query = query.filter(Transaction.status == status)
    
    if user_id:
        query = query.filter(Transaction.user_id == user_id)
    
    if transaction_id:
        query = query.filter(Transaction.id == transaction_id)
    
    transactions = query.order_by(Transaction.created_at.desc()).limit(limit).all()
    
    return [
        {
            "id": t.id,
            "user_id": t.user_id,
            "total_amount": t.total_amount,
            "status": t.status,
            "stripe_payment_intent_id": t.stripe_payment_intent_id,
            "created_at": t.created_at,
            "completed_at": t.completed_at
        }
        for t in transactions
    ]

@router.get("/sessions")
async def get_all_sessions(
    limit: int = 100,
    current_user: User = Depends(require_admin_role),
    db: Session = Depends(get_db)
):
    """Get all chat sessions"""
    sessions = db.query(ChatSession).order_by(
        ChatSession.last_activity.desc()
    ).limit(limit).all()
    
    return [
        {
            "session_id": s.session_id,
            "user_id": s.user_id,
            "created_at": s.created_at,
            "last_activity": s.last_activity
        }
        for s in sessions
    ]
