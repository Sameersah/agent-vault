#!/usr/bin/env python3

import logging
from database import engine, Base
from models import User, Product, Transaction, TransactionItem, AuditLog, AgentPermission, ChatSession, ChatMessage

# Enable SQLAlchemy logging
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)

def debug_create_tables():
    print("Starting table creation with debug info...")
    
    # Print metadata info
    print(f"Base metadata: {Base.metadata}")
    print(f"Tables in metadata: {list(Base.metadata.tables.keys())}")
    
    try:
        # Create tables with echo=True to see SQL
        Base.metadata.create_all(bind=engine, checkfirst=True)
        print("Table creation completed without errors")
    except Exception as e:
        print(f"Error during table creation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_create_tables()
