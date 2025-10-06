#!/usr/bin/env python3
"""
Stripe Setup Helper Script

This script helps you set up proper Stripe test keys for the agentic shopping system.
"""

import os
import stripe
from dotenv import load_dotenv

def check_stripe_keys():
    """Check current Stripe key configuration"""
    load_dotenv()
    
    secret_key = os.getenv('STRIPE_SECRET_KEY', '')
    publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
    
    print("🔍 Current Stripe Configuration:")
    print(f"Secret Key: {secret_key[:20]}..." if secret_key else "❌ Not set")
    print(f"Publishable Key: {publishable_key[:20]}..." if publishable_key else "❌ Not set")
    
    # Check if keys are valid
    if secret_key.startswith('sk_test_'):
        print("✅ Secret key format is correct")
    elif secret_key.startswith('pk_test_'):
        print("❌ Secret key is actually a publishable key!")
        print("   You need to get the SECRET key (sk_test_...) from Stripe dashboard")
    else:
        print("❌ Secret key format is incorrect")
    
    if publishable_key.startswith('pk_test_'):
        print("✅ Publishable key format is correct")
    else:
        print("❌ Publishable key format is incorrect")
    
    return secret_key, publishable_key

def test_stripe_connection(secret_key):
    """Test Stripe API connection"""
    if not secret_key or not secret_key.startswith('sk_test_'):
        print("❌ Cannot test Stripe connection - invalid secret key")
        return False
    
    try:
        stripe.api_key = secret_key
        
        # Test connection by creating a test customer
        customer = stripe.Customer.create(
            email="test@example.com",
            name="Test Customer"
        )
        
        print(f"✅ Stripe connection successful!")
        print(f"   Test customer created: {customer.id}")
        
        # Clean up test customer
        stripe.Customer.delete(customer.id)
        print("   Test customer cleaned up")
        
        return True
        
    except stripe.error.AuthenticationError:
        print("❌ Stripe authentication failed - check your secret key")
        return False
    except Exception as e:
        print(f"❌ Stripe connection failed: {str(e)}")
        return False

def test_payment_processing(secret_key):
    """Test payment processing with test card"""
    if not secret_key or not secret_key.startswith('sk_test_'):
        print("❌ Cannot test payment processing - invalid secret key")
        return False
    
    try:
        stripe.api_key = secret_key
        
        # Create a test payment method
        payment_method = stripe.PaymentMethod.create(
            type='card',
            card={
                'number': '4242424242424242',
                'exp_month': 12,
                'exp_year': 2025,
                'cvc': '123',
            },
        )
        
        print(f"✅ Payment method created: {payment_method.id}")
        
        # Create a test payment intent
        payment_intent = stripe.PaymentIntent.create(
            amount=1000,  # $10.00
            currency='usd',
            payment_method=payment_method.id,
            confirm=True,
        )
        
        print(f"✅ Payment intent created: {payment_intent.id}")
        print(f"   Status: {payment_intent.status}")
        
        return True
        
    except Exception as e:
        print(f"❌ Payment processing test failed: {str(e)}")
        return False

def main():
    print("🚀 Stripe Setup Helper")
    print("=" * 50)
    
    # Check current configuration
    secret_key, publishable_key = check_stripe_keys()
    
    print("\n📋 To fix your Stripe configuration:")
    print("1. Go to https://dashboard.stripe.com/test/apikeys")
    print("2. Copy your SECRET key (starts with sk_test_)")
    print("3. Copy your PUBLISHABLE key (starts with pk_test_)")
    print("4. Update your .env file:")
    print("   STRIPE_SECRET_KEY=sk_test_your_secret_key_here")
    print("   STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here")
    
    # Test connection if we have a valid secret key
    if secret_key and secret_key.startswith('sk_test_'):
        print("\n🧪 Testing Stripe Connection...")
        if test_stripe_connection(secret_key):
            print("\n💳 Testing Payment Processing...")
            test_payment_processing(secret_key)
    
    print("\n📚 Stripe Test Cards:")
    print("   Success: 4242424242424242")
    print("   Decline: 4000000000000002")
    print("   Insufficient funds: 4000000000009995")
    print("   Expired card: 4000000000000069")

if __name__ == "__main__":
    main()
