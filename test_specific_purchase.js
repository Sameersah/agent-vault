#!/usr/bin/env node
/**
 * Test script to debug specific purchase requests
 */

const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api';

async function testSpecificPurchase() {
  console.log('🧪 Testing Specific Purchase Requests');
  console.log('=' * 50);
  
  try {
    // Login as user
    const loginData = new URLSearchParams({
      username: 'shoebuyer123',
      password: 'password123'
    });
    
    const loginResponse = await axios.post(`${BASE_URL}/auth/login`, loginData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    
    const token = loginResponse.data.access_token;
    const headers = { Authorization: `Bearer ${token}` };
    
    // Test specific purchase requests
    const testMessages = [
      "I want to buy Nike Air Max 270",
      "buy 1 Nike Air Max 270",
      "I need 2 pairs of Adidas Ultraboost 22",
      "buy a pair of Converse Chuck Taylor",
      "I want to purchase Vans Old Skool",
      "get 1 Jordan 1 Retro"
    ];
    
    for (const message of testMessages) {
      console.log(`\n📝 Testing message: "${message}"`);
      
      try {
        const chatResponse = await axios.post(`${BASE_URL}/chat/message`, {
          message: message,
          session_id: null
        }, { headers });
        
        console.log('✅ Chat response received');
        console.log('Response:', chatResponse.data.response);
        
        if (chatResponse.data.products && chatResponse.data.products.length > 0) {
          console.log('Products found:', chatResponse.data.products.length);
        }
        
        if (chatResponse.data.error) {
          console.log('Error:', chatResponse.data.error);
        }
        
        // Check if response contains checkout-related text
        if (chatResponse.data.response.toLowerCase().includes('checkout') || 
            chatResponse.data.response.toLowerCase().includes('proceed')) {
          console.log('🎯 CHECKOUT DETECTED!');
        }
        
      } catch (error) {
        console.log('❌ Chat error:', error.response?.data || error.message);
      }
    }
    
    console.log('\n🎉 Specific purchase test completed!');
    
  } catch (error) {
    console.error('❌ Test failed:', error.response?.data || error.message);
  }
}

// Run the test
testSpecificPurchase();
