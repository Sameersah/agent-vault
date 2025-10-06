#!/usr/bin/env python3

from database import init_db
import os

if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("Database initialized successfully!")
