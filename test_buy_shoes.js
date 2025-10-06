#!/usr/bin/env node
/**
 * Test script to debug the user buying shoes flow
 */

const axios = require('axios');

const BASE_URL = 'http://localhost:8000/api';

async function testBuyShoesFlow() {
  console.log('🧪 Testing User Buying Shoes Flow');
  console.log('=' * 50);
  
  try {
    // Step 1: Register and login as user
    console.log('\n1️⃣ Registering and logging in as user...');
    
    // Register user
    const userData = {
      username: 'shoebuyer123',
      email: 'shoebuyer@example.com',
      password: 'password123',
      role: 'user'
    };
    
    try {
      await axios.post(`${BASE_URL}/auth/register`, userData);
      console.log('✅ User registered successfully');
    } catch (error) {
      if (error.response?.status === 400 && error.response?.data?.detail?.includes('already registered')) {
        console.log('ℹ️ User already registered');
      } else {
        throw error;
      }
    }
    
    // Login user
    const loginData = new URLSearchParams({
      username: 'shoebuyer123',
      password: 'password123'
    });
    
    const loginResponse = await axios.post(`${BASE_URL}/auth/login`, loginData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    
    console.log('✅ User login successful');
    const token = loginResponse.data.access_token;
    const headers = { Authorization: `Bearer ${token}` };
    
    // Step 2: Check if there are products in the database
    console.log('\n2️⃣ Checking available products...');
    try {
      const productsResponse = await axios.get(`${BASE_URL}/catalog/products`, { headers });
      console.log('✅ Products endpoint accessible');
      console.log('Products count:', productsResponse.data.length);
      
      if (productsResponse.data.length > 0) {
        console.log('Available products:');
        productsResponse.data.slice(0, 3).forEach((product, index) => {
          console.log(`  ${index + 1}. ${product.name} - $${product.price} (Stock: ${product.stock_quantity})`);
        });
      } else {
        console.log('⚠️ No products found in database');
      }
    } catch (error) {
      console.log('❌ Products endpoint error:', error.response?.data || error.message);
    }
    
    // Step 3: Test chat with orchestrator agent
    console.log('\n3️⃣ Testing chat with orchestrator agent...');
    
    const testMessages = [
      "I want to buy shoes",
      "buy a pair of shoes",
      "I need shoes",
      "show me shoes",
      "find shoes"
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
          chatResponse.data.products.slice(0, 2).forEach((product, index) => {
            console.log(`  ${index + 1}. ${product.name} - $${product.price}`);
          });
        } else {
          console.log('No products returned');
        }
        
        if (chatResponse.data.error) {
          console.log('Error:', chatResponse.data.error);
        }
        
      } catch (error) {
        console.log('❌ Chat error:', error.response?.data || error.message);
      }
    }
    
    console.log('\n🎉 Buy shoes flow test completed!');
    
  } catch (error) {
    console.error('❌ Test failed:', error.response?.data || error.message);
  }
}

// Run the test
testBuyShoesFlow();
