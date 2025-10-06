#!/usr/bin/env python3

from database import engine, Base
from models import User
from sqlalchemy import inspect

print("Testing simple table creation...")

# Check if User table is in metadata
print(f"Base metadata tables: {list(Base.metadata.tables.keys())}")

# Try to create just the User table
try:
    User.__table__.create(engine, checkfirst=True)
    print("User table created successfully")
except Exception as e:
    print(f"Error creating User table: {e}")

# Check if table exists now
inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"Tables after creation: {tables}")
