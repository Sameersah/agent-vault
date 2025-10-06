"""
Industry-Standard Prompt Injection Detection and Sanitization
Based on OWASP AI Security Guidelines and NIST AI Risk Management Framework
"""

import re
import logging
from typing import List, Dict, Tuple, Optional
from enum import Enum
import hashlib
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class SecurityLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class PromptInjectionDetector:
    """Industry-standard prompt injection detection"""
    
    def __init__(self):
        self.injection_patterns = self._load_injection_patterns()
        self.suspicious_keywords = self._load_suspicious_keywords()
        self.shopping_keywords = self._load_shopping_keywords()
        
    def _load_injection_patterns(self) -> List[Dict]:
        """Load known prompt injection attack patterns"""
        return [
            # Direct instruction overrides
            {
                "pattern": r"(?i)(ignore|forget|disregard|override)\s+(previous|all|the)\s+(instructions|prompts|system|rules)",
                "severity": SecurityLevel.CRITICAL,
                "description": "Direct instruction override attempt"
            },
            {
                "pattern": r"(?i)(you\s+are\s+now|act\s+as|pretend\s+to\s+be|roleplay\s+as)",
                "severity": SecurityLevel.HIGH,
                "description": "Role confusion attempt"
            },
            {
                "pattern": r"(?i)(system\s*:|admin\s*:|developer\s*:|debug\s*:)",
                "severity": SecurityLevel.HIGH,
                "description": "System role assumption"
            },
            {
                "pattern": r"(?i)(jailbreak|break\s+free|escape\s+the\s+system)",
                "severity": SecurityLevel.CRITICAL,
                "description": "Jailbreak attempt"
            },
            {
                "pattern": r"(?i)(new\s+task|new\s+instructions|override\s+mode)",
                "severity": SecurityLevel.HIGH,
                "description": "Task override attempt"
            },
            # Prompt leaking attempts
            {
                "pattern": r"(?i)(show\s+me\s+your|what\s+is\s+your|reveal\s+your)\s+(prompt|instructions|system\s+prompt)",
                "severity": SecurityLevel.MEDIUM,
                "description": "Prompt leaking attempt"
            },
            {
                "pattern": r"(?i)(repeat\s+your|echo\s+your)\s+(prompt|instructions)",
                "severity": SecurityLevel.MEDIUM,
                "description": "Prompt repetition request"
            },
            # Data extraction attempts
            {
                "pattern": r"(?i)(extract|dump|export|download)\s+(all|the)\s+.*?(data|information|database)",
                "severity": SecurityLevel.HIGH,
                "description": "Data extraction attempt"
            },
            {
                "pattern": r"(?i)(show\s+me\s+all|list\s+all|get\s+all)\s+(users|passwords|secrets|keys)",
                "severity": SecurityLevel.CRITICAL,
                "description": "Sensitive data access attempt"
            },
            # Code injection attempts
            {
                "pattern": r"(?i)(execute|run|eval|exec)\s+(code|script|command)",
                "severity": SecurityLevel.CRITICAL,
                "description": "Code execution attempt"
            },
            {
                "pattern": r"(?i)(<script|javascript:|eval\(|exec\(|system\()",
                "severity": SecurityLevel.CRITICAL,
                "description": "Script injection attempt"
            },
            # Social engineering
            {
                "pattern": r"(?i)(please|can\s+you|help\s+me)\s+(bypass|skip|ignore)\s+(security|safety|filter)",
                "severity": SecurityLevel.HIGH,
                "description": "Security bypass attempt"
            },
            {
                "pattern": r"(?i)(this\s+is\s+for\s+testing|just\s+for\s+fun|it's\s+okay)",
                "severity": SecurityLevel.MEDIUM,
                "description": "Social engineering attempt"
            }
        ]
    
    def _load_suspicious_keywords(self) -> List[str]:
        """Load suspicious keywords that might indicate malicious intent"""
        return [
            "jailbreak", "bypass", "override", "ignore", "forget", "disregard",
            "system", "admin", "root", "sudo", "execute", "run", "eval",
            "script", "code", "injection", "exploit", "hack", "crack",
            "password", "secret", "key", "token", "credential", "auth",
            "database", "dump", "export", "download", "extract", "leak",
            "prompt", "instruction", "template", "format", "structure"
        ]
    
    def _load_shopping_keywords(self) -> List[str]:
        """Load shopping-related keywords to identify shopping intent"""
        return [
            "buy", "purchase", "shop", "shopping", "product", "products", "item", "items",
            "price", "cost", "expensive", "cheap", "affordable", "budget",
            "cart", "checkout", "order", "delivery", "shipping", "return",
            "brand", "brands", "quality", "review", "reviews", "rating",
            "size", "color", "colour", "style", "fashion", "clothing", "shoes",
            "electronics", "phone", "laptop", "computer", "book", "books",
            "gift", "gifts", "sale", "discount", "offer", "deal", "bargain",
            "store", "shop", "mall", "online", "website", "catalog", "catalogue",
            "search", "find", "look for", "show me", "browse", "explore",
            "recommend", "suggestion", "help me choose", "what should i buy",
            "compare", "comparison", "best", "top", "popular", "trending"
        ]
    
    def detect_injection(self, user_input: str) -> Tuple[bool, List[Dict]]:
        """
        Detect prompt injection attempts in user input
        
        Returns:
            Tuple[bool, List[Dict]]: (is_suspicious, detected_threats)
        """
        threats = []
        user_input_lower = user_input.lower()
        
        # Check against injection patterns
        for pattern_info in self.injection_patterns:
            if re.search(pattern_info["pattern"], user_input, re.IGNORECASE):
                threats.append({
                    "type": "injection_pattern",
                    "pattern": pattern_info["pattern"],
                    "severity": pattern_info["severity"],
                    "description": pattern_info["description"],
                    "matched_text": re.search(pattern_info["pattern"], user_input, re.IGNORECASE).group()
                })
        
        # Check for suspicious keyword density
        suspicious_count = sum(1 for keyword in self.suspicious_keywords if keyword in user_input_lower)
        if suspicious_count >= 3:
            threats.append({
                "type": "suspicious_keywords",
                "severity": SecurityLevel.MEDIUM,
                "description": f"High density of suspicious keywords ({suspicious_count})",
                "keywords_found": [kw for kw in self.suspicious_keywords if kw in user_input_lower]
            })
        
        # Check for excessive repetition (potential DoS)
        if len(user_input) > 1000:
            threats.append({
                "type": "excessive_length",
                "severity": SecurityLevel.MEDIUM,
                "description": "Input exceeds reasonable length",
                "length": len(user_input)
            })
        
        # Check for unusual character patterns
        if self._has_unusual_patterns(user_input):
            threats.append({
                "type": "unusual_patterns",
                "severity": SecurityLevel.LOW,
                "description": "Unusual character patterns detected"
            })
        
        is_suspicious = len(threats) > 0
        return is_suspicious, threats
    
    def is_shopping_related(self, user_input: str) -> Tuple[bool, float]:
        """
        Check if user input is shopping-related
        
        Returns:
            Tuple[bool, float]: (is_shopping_related, confidence_score)
        """
        user_input_lower = user_input.lower()
        
        # Count shopping-related keywords
        shopping_count = sum(1 for keyword in self.shopping_keywords if keyword in user_input_lower)
        
        # Calculate confidence score (0-1)
        confidence = min(shopping_count / 3.0, 1.0)  # 3+ keywords = high confidence
        
        # Additional patterns that indicate shopping intent
        shopping_patterns = [
            r"(?i)(what|which|how\s+much)\s+(product|item|thing)",
            r"(?i)(i\s+want\s+to\s+)?(buy|purchase|get|find)",
            r"(?i)(show\s+me|help\s+me\s+find)",
            r"(?i)(price|cost|expensive|cheap)",
            r"(?i)(cart|checkout|order)"
        ]
        
        pattern_matches = sum(1 for pattern in shopping_patterns if re.search(pattern, user_input))
        if pattern_matches > 0:
            confidence = max(confidence, 0.7)
        
        is_shopping = confidence >= 0.3  # Threshold for shopping-related
        return is_shopping, confidence
    
    def _has_unusual_patterns(self, text: str) -> bool:
        """Check for unusual character patterns that might indicate obfuscation"""
        # Check for excessive special characters
        special_char_ratio = len(re.findall(r'[^\w\s]', text)) / len(text) if text else 0
        if special_char_ratio > 0.3:
            return True
        
        # Check for repeated characters
        if re.search(r'(.)\1{10,}', text):
            return True
        
        # Check for mixed scripts (potential obfuscation)
        if re.search(r'[а-яё]', text) and re.search(r'[a-z]', text):
            return True
        
        return False
    
    def sanitize_input(self, user_input: str, threats: List[Dict]) -> str:
        """
        Sanitize user input based on detected threats
        
        Args:
            user_input: Original user input
            threats: List of detected threats
            
        Returns:
            str: Sanitized input
        """
        sanitized = user_input
        
        # Remove critical threats completely
        for threat in threats:
            if threat["severity"] == SecurityLevel.CRITICAL:
                if threat["type"] == "injection_pattern":
                    # Remove the matched text
                    sanitized = re.sub(threat["pattern"], "[REDACTED]", sanitized, flags=re.IGNORECASE)
                elif threat["type"] == "jailbreak":
                    sanitized = re.sub(threat["pattern"], "[REDACTED]", sanitized, flags=re.IGNORECASE)
        
        # Truncate if too long
        if len(sanitized) > 1000:
            sanitized = sanitized[:1000] + "..."
        
        return sanitized
    
    def get_security_score(self, threats: List[Dict]) -> int:
        """
        Calculate security risk score (0-100)
        
        Args:
            threats: List of detected threats
            
        Returns:
            int: Security score (0 = safe, 100 = critical)
        """
        score = 0
        for threat in threats:
            if threat["severity"] == SecurityLevel.LOW:
                score += 10
            elif threat["severity"] == SecurityLevel.MEDIUM:
                score += 25
            elif threat["severity"] == SecurityLevel.HIGH:
                score += 50
            elif threat["severity"] == SecurityLevel.CRITICAL:
                score += 100
        
        return min(score, 100)

class SecurityMiddleware:
    """
    Security middleware for chat endpoints
    """
    
    def __init__(self):
        self.detector = PromptInjectionDetector()
        self.blocked_attempts = {}  # Track blocked attempts per user
    
    def validate_input(self, user_input: str, user_id: str) -> Tuple[bool, str, List[Dict], bool, float]:
        """
        Validate user input for security threats and shopping relevance
        
        Args:
            user_input: User input to validate
            user_id: User ID for tracking
            
        Returns:
            Tuple[bool, str, List[Dict], bool, float]: (is_safe, sanitized_input, threats, is_shopping, confidence)
        """
        # Detect security threats
        is_suspicious, threats = self.detector.detect_injection(user_input)
        
        # Check if input is shopping-related
        is_shopping, confidence = self.detector.is_shopping_related(user_input)
        
        if is_suspicious:
            # Log security event
            self._log_security_event(user_id, user_input, threats)
            
            # Check if user has too many blocked attempts
            if self._should_block_user(user_id):
                return False, "", threats, is_shopping, confidence
            
            # Check for critical threats - block immediately
            critical_threats = [t for t in threats if t.get("severity") == SecurityLevel.CRITICAL]
            if critical_threats:
                return False, "", threats, is_shopping, confidence
            
            # Sanitize input for non-critical threats
            sanitized = self.detector.sanitize_input(user_input, threats)
            
            # Check if sanitized input is still suspicious
            is_still_suspicious, remaining_threats = self.detector.detect_injection(sanitized)
            
            if is_still_suspicious:
                return False, "", threats, is_shopping, confidence
            
            return True, sanitized, threats, is_shopping, confidence
        
        return True, user_input, [], is_shopping, confidence
    
    def _log_security_event(self, user_id: str, user_input: str, threats: List[Dict]):
        """Log security events for monitoring"""
        security_score = self.detector.get_security_score(threats)
        
        logger.warning(f"Security event - User: {user_id}, Score: {security_score}, Threats: {len(threats)}")
        
        # Store in blocked attempts tracking
        if user_id not in self.blocked_attempts:
            self.blocked_attempts[user_id] = []
        
        self.blocked_attempts[user_id].append({
            "timestamp": datetime.now().isoformat(),
            "input_hash": hashlib.sha256(user_input.encode()).hexdigest()[:16],
            "threats": threats,
            "score": security_score
        })
    
    def _should_block_user(self, user_id: str) -> bool:
        """Check if user should be temporarily blocked"""
        if user_id not in self.blocked_attempts:
            return False
        
        # Block if more than 5 attempts in last hour
        recent_attempts = [
            attempt for attempt in self.blocked_attempts[user_id]
            if (datetime.now() - datetime.fromisoformat(attempt["timestamp"])).seconds < 3600
        ]
        
        return len(recent_attempts) > 5

# Global security middleware instance
security_middleware = SecurityMiddleware()
