from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="user", index=True)  # user, analyst, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text)
    price = Column(Float)
    stock_quantity = Column(Integer, default=0)
    category = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Walmart-specific fields
    walmart_item_id = Column(String, unique=True, index=True)
    original_price = Column(Float)
    brand = Column(String)
    model = Column(String)
    upc = Column(String)
    image_url = Column(Text)
    thumbnail_url = Column(Text)
    customer_rating = Column(Float, default=0.0)
    num_reviews = Column(Integer, default=0)
    availability = Column(Boolean, default=True)
    shipping_info = Column(Float, default=0.0)
    data_source = Column(String, default="local")  # local, walmart
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    # Additional Walmart fields for detailed products
    warranty = Column(Text)
    dimensions = Column(String)
    weight = Column(String)
    color = Column(String)
    size = Column(String)
    material = Column(String)
    features = Column(Text)  # JSON string
    specifications = Column(Text)  # JSON string

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    total_amount = Column(Float)
    stripe_payment_intent_id = Column(String, unique=True)
    status = Column(String, default="pending")  # pending, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    user = relationship("User")

class TransactionItem(Base):
    __tablename__ = "transaction_items"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer)
    price = Column(Float)
    
    transaction = relationship("Transaction", back_populates="items")
    product = relationship("Product")

Transaction.items = relationship("TransactionItem", back_populates="transaction")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, index=True)
    action = Column(String)
    details = Column(Text)
    user_id = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    success = Column(Boolean, default=True)

class AgentPermission(Base):
    __tablename__ = "agent_permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, index=True)
    permission = Column(String, index=True)
    role = Column(String, default="user", index=True)  # user, analyst, admin
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    session_id = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, ForeignKey("chat_sessions.session_id"))
    message = Column(Text)
    sender = Column(String)  # user, orchestrator_agent, checkout_agent
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    session = relationship("ChatSession")

class CartItem(Base):
    __tablename__ = "cart_items"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer, default=1)
    price = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    product = relationship("Product")
