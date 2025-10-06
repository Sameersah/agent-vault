from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import ChatSession, ChatMessage, User
from agents.orchestrator_agent import OrchestratorAgent
from agents.checkout_agent import CheckoutAgent
from auth import get_current_user
from security import security_middleware
from pydantic import BaseModel
from typing import Optional
import uuid
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatMessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatMessageResponse(BaseModel):
    response: str
    session_id: str
    products: list = None
    order_details: dict = None
    transaction_id: int = None
    payment_intent_id: str = None
    success: bool = None
    error: str = None

# Initialize agents
orchestrator_agent = OrchestratorAgent()
checkout_agent = CheckoutAgent()

@router.post("/message", response_model=ChatMessageResponse)
async def send_message(
    request: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message to the shopping system with security validation"""
    try:
        # Security validation and shopping relevance check
        is_safe, sanitized_input, threats, is_shopping, confidence = security_middleware.validate_input(
            request.message, str(current_user.id)
        )
        
        if not is_safe:
            # Log security event
            logger.warning(f"Security threat detected for user {current_user.id}: {threats}")
            
            # Return security warning
            return ChatMessageResponse(
                response="I'm sorry, but I cannot process that request due to security concerns. Please rephrase your message.",
                session_id=request.session_id or str(uuid.uuid4()),
                error="Security validation failed"
            )
        
        # Check if message is shopping-related
        if not is_shopping and confidence < 0.2:
            # Politely redirect non-shopping questions
            polite_responses = [
                "I'm a shopping assistant focused on helping you find and purchase products. I'd be happy to help you with any shopping-related questions! What would you like to buy today?",
                "I specialize in shopping assistance and product recommendations. Please feel free to ask me about products, prices, or anything shopping-related!",
                "I'm here to help you shop! I can assist with finding products, comparing prices, or answering questions about items you're interested in. What can I help you find today?"
            ]
            
            import random
            response_text = random.choice(polite_responses)
            
            return ChatMessageResponse(
                response=response_text,
                session_id=request.session_id or str(uuid.uuid4())
            )
        
        # Create or get session
        if not request.session_id:
            session_id = str(uuid.uuid4())
            session = ChatSession(
                user_id=current_user.id,
                session_id=session_id,
                last_activity=datetime.utcnow()
            )
            db.add(session)
            db.commit()
        else:
            session_id = request.session_id
            # Update last activity
            session = db.query(ChatSession).filter(
                ChatSession.session_id == session_id,
                ChatSession.user_id == current_user.id
            ).first()
            if session:
                session.last_activity = datetime.utcnow()
                db.commit()
        
        # Use sanitized input if threats were detected but input is still safe
        message_to_process = sanitized_input if threats else request.message
        
        # Always route through orchestrator first to respect permissions
        response = await orchestrator_agent.process(
            message_to_process, 
            str(current_user.id), 
            session_id, 
            db,
            current_user.role  # Pass user role to orchestrator
        )
        
        return ChatMessageResponse(**response)
        
    except Exception as e:
        logger.error(f"Error in send_message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history/{session_id}")
async def get_chat_history(
    session_id: str, 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get chat history for a session"""
    # Verify session belongs to current user
    session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.timestamp).all()
    
    return [
        {
            "message": msg.message,
            "sender": msg.sender,
            "timestamp": msg.timestamp
        }
        for msg in messages
    ]

@router.get("/sessions")
async def get_user_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all sessions for the current user"""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.last_activity.desc()).all()
    
    return [
        {
            "session_id": session.session_id,
            "created_at": session.created_at,
            "last_activity": session.last_activity
        }
        for session in sessions
    ]

# Cache LLM components for better performance
_checkout_llm = None
_checkout_chain = None

def _get_checkout_llm():
    """Get cached LLM instance for checkout detection"""
    global _checkout_llm, _checkout_chain
    
    if _checkout_llm is None:
        from langchain_openai import ChatOpenAI
        from langchain.prompts import PromptTemplate
        from langchain.chains import LLMChain
        
        _checkout_llm = ChatOpenAI(temperature=0.1, model_name="gpt-3.5-turbo")
        
        checkout_intent_template = """
        You are a shopping assistant that needs to determine if a user message indicates they want to proceed to checkout/payment.
        
        A message should be routed to the CHECKOUT agent if the user:
        1. Is ready to pay for a confirmed purchase
        2. Wants to proceed to checkout after seeing product details
        3. Is providing payment information
        4. Is confirming a purchase they've already seen
        5. Says things like "proceed to checkout", "ready to pay", "let me checkout"
        
        A message should be routed to the SHOPPING agent if the user:
        1. Is browsing or looking for products
        2. Wants to see product details
        3. Is asking about prices or availability
        4. Says things like "I want to buy [product]", "show me products", "what's available"
        
        User message: "{message}"
        
        Respond with only "YES" if this message should go to the checkout agent, or "NO" if it should go to the shopping agent.
        """
        
        prompt = PromptTemplate(
            input_variables=["message"],
            template=checkout_intent_template
        )
        
        _checkout_chain = LLMChain(llm=_checkout_llm, prompt=prompt, verbose=False)
    
    return _checkout_chain

def is_checkout_message(message: str) -> bool:
    """Determine if message should go to checkout agent using LLM"""
    
    try:
        chain = _get_checkout_llm()
        result = chain.invoke({"message": message})
        response = result.get('text', '').strip().upper()
        return response == "YES"
    except Exception as e:
        # Fallback to keyword-based approach if LLM fails
        print(f"LLM checkout detection failed: {e}")
        checkout_keywords = [
            "checkout", "pay", "payment", "card", "credit", "debit", 
            "stripe", "token", "proceed", "confirm", "buy now"
        ]
        return any(keyword in message.lower() for keyword in checkout_keywords)
