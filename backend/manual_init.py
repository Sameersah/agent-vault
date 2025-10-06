#!/usr/bin/env python3

from database import engine, Base
from models import User, Product, Transaction, TransactionItem, AuditLog, AgentPermission, ChatSession, ChatMessage
from sqlalchemy import inspect

def check_tables():
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"Existing tables: {tables}")
    return tables

def create_tables():
    print("Creating tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("Tables created successfully!")
        return True
    except Exception as e:
        print(f"Error creating tables: {e}")
        return False

if __name__ == "__main__":
    print("Checking existing tables...")
    check_tables()
    
    print("Creating tables...")
    create_tables()
    
    print("Checking tables after creation...")
    check_tables()
