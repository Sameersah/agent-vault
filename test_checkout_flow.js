#!/usr/bin/env node
/**
 * Test script to debug the checkout confirmation flow
 */

const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api';

async function testCheckoutFlow() {
  console.log('🧪 Testing Checkout Confirmation Flow');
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
    
    // Test the complete flow
    console.log('\n1️⃣ Step 1: Initial purchase request');
    const purchaseResponse = await axios.post(`${BASE_URL}/chat/message`, {
      message: "I want to buy Nike Air Max 270",
      session_id: null
    }, { headers });
    
    console.log('Purchase response:', purchaseResponse.data.response);
    const sessionId = purchaseResponse.data.session_id;
    
    if (purchaseResponse.data.response.includes('checkout')) {
      console.log('✅ Purchase intent detected, checkout offered');
      
      console.log('\n2️⃣ Step 2: Confirm checkout');
      const checkoutResponse = await axios.post(`${BASE_URL}/chat/message`, {
        message: "yes, proceed to checkout",
        session_id: sessionId
      }, { headers });
      
      console.log('Checkout response:', checkoutResponse.data.response);
      
      if (checkoutResponse.data.order_details) {
        console.log('✅ Order details:', checkoutResponse.data.order_details);
      }
      
      if (checkoutResponse.data.transaction_id) {
        console.log('✅ Transaction ID:', checkoutResponse.data.transaction_id);
      }
      
      if (checkoutResponse.data.payment_intent_id) {
        console.log('✅ Payment Intent ID:', checkoutResponse.data.payment_intent_id);
      }
      
      if (checkoutResponse.data.error) {
        console.log('❌ Checkout error:', checkoutResponse.data.error);
      }
    } else {
      console.log('❌ Purchase intent not detected');
    }
    
    console.log('\n🎉 Checkout flow test completed!');
    
  } catch (error) {
    console.error('❌ Test failed:', error.response?.data || error.message);
  }
}

// Run the test
testCheckoutFlow();
