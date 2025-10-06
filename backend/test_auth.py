#!/usr/bin/env python3

from auth import get_password_hash, verify_password

def test_password_hashing():
    password = "test123"
    print(f"Original password: {password}")
    print(f"Password length: {len(password)}")
    print(f"Password type: {type(password)}")
    
    try:
        hashed = get_password_hash(password)
        print(f"Hashed password: {hashed}")
        print(f"Hashed length: {len(hashed)}")
        
        # Test verification
        is_valid = verify_password(password, hashed)
        print(f"Password verification: {is_valid}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_password_hashing()
