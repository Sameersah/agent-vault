#!/usr/bin/env python3
"""
Test script for Walmart API integration
Run this to test the Walmart API integration before deploying
"""
import asyncio
import httpx
import json
import os
from dotenv import load_dotenv

load_dotenv()

async def test_walmart_api():
    """Test Walmart API integration"""
    print("🧪 Testing Walmart API Integration...")
    
    # Test API endpoints
    base_url = "http://localhost:8000"
    
    # Test data
    test_queries = [
        "laptop",
        "smartphone",
        "headphones",
        "coffee maker",
        "running shoes"
    ]
    
    print(f"\n📡 Testing Walmart API endpoints...")
    
    for query in test_queries:
        print(f"\n🔍 Testing search for: '{query}'")
        
        try:
            async with httpx.AsyncClient() as client:
                # Test search endpoint
                response = await client.get(
                    f"{base_url}/api/walmart/search",
                    params={"query": query, "limit": 5}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"✅ Found {len(data)} products for '{query}'")
                    
                    if data:
                        product = data[0]
                        print(f"   📦 Sample product: {product.get('name', 'N/A')}")
                        print(f"   💰 Price: ${product.get('price', 0):.2f}")
                        print(f"   🏷️  Brand: {product.get('brand', 'N/A')}")
                        print(f"   ⭐ Rating: {product.get('customer_rating', 0):.1f}")
                        print(f"   🛒 Data Source: {product.get('data_source', 'N/A')}")
                else:
                    print(f"❌ Search failed for '{query}': {response.status_code}")
                    print(f"   Error: {response.text}")
                    
        except Exception as e:
            print(f"❌ Error testing '{query}': {str(e)}")
    
    # Test rate limit endpoint
    print(f"\n📊 Testing rate limit endpoint...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{base_url}/api/walmart/rate-limit")
            
            if response.status_code == 200:
                rate_limit = response.json()
                print(f"✅ Rate limit info:")
                print(f"   Remaining: {rate_limit.get('remaining', 'N/A')}")
                print(f"   Requests this minute: {rate_limit.get('requests_this_minute', 'N/A')}")
                print(f"   Max per minute: {rate_limit.get('max_per_minute', 'N/A')}")
            else:
                print(f"❌ Rate limit check failed: {response.status_code}")
                
    except Exception as e:
        print(f"❌ Error checking rate limit: {str(e)}")
    
    # Test categories endpoint
    print(f"\n📂 Testing categories endpoint...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{base_url}/api/walmart/categories")
            
            if response.status_code == 200:
                categories = response.json()
                print(f"✅ Found {len(categories.get('categories', []))} categories")
            else:
                print(f"❌ Categories check failed: {response.status_code}")
                
    except Exception as e:
        print(f"❌ Error checking categories: {str(e)}")

async def test_chat_integration():
    """Test chat integration with Walmart products"""
    print(f"\n💬 Testing chat integration with Walmart products...")
    
    base_url = "http://localhost:8000"
    
    # Test messages that should trigger Walmart search
    test_messages = [
        "I want to buy a laptop",
        "Show me smartphones",
        "Find me some headphones",
        "I need a coffee maker",
        "Looking for running shoes"
    ]
    
    for message in test_messages:
        print(f"\n🗣️  Testing message: '{message}'")
        
        try:
            async with httpx.AsyncClient() as client:
                # Note: This would require authentication in a real test
                # For now, just show the expected behavior
                print(f"   📝 Expected: Orchestrator agent should search Walmart for products")
                print(f"   🔍 Search terms would be extracted from: '{message}'")
                print(f"   📦 Products would be fetched from Walmart API")
                print(f"   💾 Products would be stored/updated in local database")
                print(f"   🤖 LLM would generate response with product recommendations")
                
        except Exception as e:
            print(f"❌ Error testing message: {str(e)}")

def check_environment():
    """Check if required environment variables are set"""
    print("🔧 Checking environment configuration...")
    
    # Check for OAuth 2.0 credentials
    oauth_credentials = [
        "WALMART_CLIENT_ID",
        "WALMART_CLIENT_SECRET"
    ]
    
    # Check for Consumer ID credentials
    consumer_credentials = [
        "WALMART_CONSUMER_ID",
        "WALMART_PRIVATE_KEY"
    ]
    
    # Check which authentication method is configured
    oauth_configured = all(os.getenv(var) for var in oauth_credentials)
    consumer_configured = all(os.getenv(var) for var in consumer_credentials)
    
    if oauth_configured:
        print(f"✅ OAuth 2.0 authentication configured")
        auth_method = "OAuth 2.0"
    elif consumer_configured:
        print(f"✅ Consumer ID authentication configured")
        auth_method = "Consumer ID"
    else:
        print(f"❌ No valid Walmart API credentials found")
        print(f"   Please set either:")
        print(f"   - OAuth 2.0: WALMART_CLIENT_ID + WALMART_CLIENT_SECRET")
        print(f"   - Consumer ID: WALMART_CONSUMER_ID + WALMART_PRIVATE_KEY")
        return False
    
    # Check OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print(f"❌ Missing OPENAI_API_KEY")
        return False
    
    print(f"✅ Authentication method: {auth_method}")
    print(f"✅ OpenAI API key configured")
    return True

async def main():
    """Main test function"""
    print("🚀 Walmart API Integration Test Suite")
    print("=" * 50)
    
    # Check environment
    if not check_environment():
        print("\n❌ Environment check failed. Please configure your .env file.")
        return
    
    print(f"\n🌐 Make sure the backend is running on http://localhost:8000")
    print(f"   You can start it with: docker-compose up backend")
    
    # Test Walmart API
    await test_walmart_api()
    
    # Test chat integration
    await test_chat_integration()
    
    print(f"\n🎉 Test suite completed!")
    print(f"\n📋 Next steps:")
    print(f"   1. Set up your Walmart API credentials")
    print(f"   2. Run database migration: psql -f backend/migrations/add_walmart_fields.sql")
    print(f"   3. Start the backend: docker-compose up backend")
    print(f"   4. Test the chat interface: http://localhost:3000")
    print(f"   5. Try searching for products like 'laptop' or 'smartphone'")

if __name__ == "__main__":
    asyncio.run(main())
