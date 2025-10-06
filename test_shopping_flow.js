const axios = require('axios');

async function testShoppingFlow() {
  try {
    console.log('🛍️ Testing Shopping Flow...\n');
    
    // Step 1: Register a test user
    console.log('1. Registering test user...');
    const timestamp = Date.now();
    const registerResponse = await axios.post('http://localhost:3000/api/auth/register', {
      username: `shoppertest${timestamp}`,
      email: `shopper${timestamp}@test.com`,
      password: 'test123'
    });
    console.log('✅ User registered:', registerResponse.data.username);
    
    // Step 2: Login to get token
    console.log('\n2. Logging in...');
    const formData = new FormData();
    formData.append('username', `shoppertest${timestamp}`);
    formData.append('password', 'test123');
    
    const loginResponse = await axios.post('http://localhost:3000/api/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      }
    });
    console.log('✅ Login successful, token received');
    
    // Step 3: Test shopping conversation
    console.log('\n3. Testing shopping conversation...');
    const token = loginResponse.data.access_token;
    
    // Test message: "I want to buy a pair of shoes"
    const chatResponse = await axios.post('http://localhost:3000/api/chat/message', {
      message: 'I want to buy a pair of shoes',
      session_id: null
    }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });
    
    console.log('✅ Chat response received:');
    console.log('Response:', chatResponse.data.response);
    if (chatResponse.data.products && chatResponse.data.products.length > 0) {
      console.log('Available products:');
      chatResponse.data.products.forEach((product, index) => {
        console.log(`  ${index + 1}. ${product.name} - $${product.price} (Stock: ${product.stock_quantity})`);
      });
    }
    
    // Step 4: Test purchase confirmation
    console.log('\n4. Testing purchase confirmation...');
    const purchaseResponse = await axios.post('http://localhost:3000/api/chat/message', {
      message: 'Yes, I want to buy the Nike Air Max 270',
      session_id: chatResponse.data.session_id
    }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });
    
    console.log('✅ Purchase response:');
    console.log('Response:', purchaseResponse.data.response);
    if (purchaseResponse.data.order_details) {
      console.log('Order details:', purchaseResponse.data.order_details);
    }
    
    console.log('\n🎉 Shopping flow test completed successfully!');
    
  } catch (error) {
    console.error('❌ Error during shopping flow test:');
    if (error.response) {
      console.error('Status:', error.response.status);
      console.error('Data:', error.response.data);
    } else {
      console.error('Message:', error.message);
    }
  }
}

testShoppingFlow();
