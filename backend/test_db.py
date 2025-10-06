#!/usr/bin/env python3

from database import engine, init_db
from sqlalchemy import text

def test_connection():
    try:
        with engine.connect() as conn:
            result = conn.execute(text('SELECT 1'))
            print('Connection successful:', result.fetchone())
            return True
    except Exception as e:
        print('Connection failed:', e)
        return False

def test_init_db():
    try:
        print('Initializing database...')
        init_db()
        print('Database initialization completed')
        return True
    except Exception as e:
        print('Database initialization failed:', e)
        return False

if __name__ == "__main__":
    print("Testing database connection...")
    if test_connection():
        print("Testing database initialization...")
        test_init_db()
