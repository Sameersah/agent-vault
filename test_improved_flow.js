#!/usr/bin/env node
/**
 * Test script to test the improved buying flow
 */

const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api';

async function testImprovedFlow() {
  console.log('🧪 Testing Improved Buying Flow');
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
    
    // Test the improved flow
    console.log('\n1️⃣ Step 1: Generic purchase request');
    const purchaseResponse = await axios.post(`${BASE_URL}/chat/message`, {
      message: "I want to buy shoes",
      session_id: null
    }, { headers });
    
    console.log('Purchase response:', purchaseResponse.data.response);
    const sessionId = purchaseResponse.data.session_id;
    
    if (purchaseResponse.data.response.includes('available options')) {
      console.log('✅ Product selection offered');
      
      console.log('\n2️⃣ Step 2: Select product by number');
      const selectResponse = await axios.post(`${BASE_URL}/chat/message`, {
        message: "I want number 1",
        session_id: sessionId
      }, { headers });
      
      console.log('Selection response:', selectResponse.data.response);
      
      if (selectResponse.data.response.includes('checkout')) {
        console.log('✅ Checkout offered for selected product');
        
        console.log('\n3️⃣ Step 3: Confirm checkout');
        const checkoutResponse = await axios.post(`${BASE_URL}/chat/message`, {
          message: "yes, proceed to checkout",
          session_id: sessionId
        }, { headers });
        
        console.log('Checkout response:', checkoutResponse.data.response);
        
        if (checkoutResponse.data.transaction_id) {
          console.log('✅ Transaction created:', checkoutResponse.data.transaction_id);
        }
      }
    } else {
      console.log('❌ Product selection not offered');
    }
    
    console.log('\n🎉 Improved flow test completed!');
    
  } catch (error) {
    console.error('❌ Test failed:', error.response?.data || error.message);
  }
}

// Run the test
testImprovedFlow();
