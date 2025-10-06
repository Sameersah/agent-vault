from abc import ABC, abstractmethod
from typing import Dict, Any, List
from database import get_db
from models import AuditLog, AgentPermission
from sqlalchemy.orm import Session
import json
from datetime import datetime

class BaseAgent(ABC):
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
    
    def log_action(self, action: str, details: str, user_id: str, success: bool = True, db: Session = None):
        """Log agent actions for audit trail"""
        if db:
            audit_log = AuditLog(
                agent_name=self.agent_name,
                action=action,
                details=details,
                user_id=user_id,
                success=success
            )
            db.add(audit_log)
            db.commit()
    
    def check_permission(self, permission: str, db: Session, user_role: str = "user") -> bool:
        """Check if agent has specific permission for user role"""
        agent_permission = db.query(AgentPermission).filter(
            AgentPermission.agent_name == self.agent_name,
            AgentPermission.permission == permission,
            AgentPermission.role == user_role,
            AgentPermission.enabled == True
        ).first()
        return agent_permission is not None
    
    @abstractmethod
    def process(self, message: str, user_id: str, session_id: str, db: Session) -> Dict[str, Any]:
        """Process user message and return response"""
        pass
