const axios = require('axios');

async function testRegistration() {
  try {
    console.log('Testing registration through frontend...');
    
    const response = await axios.post('http://localhost:3000/api/auth/register', {
      username: 'testuser4',
      email: 'test4@example.com',
      password: 'test123'
    }, {
      headers: {
        'Content-Type': 'application/json'
      }
    });
    
    console.log('✅ Registration successful:', response.data);
  } catch (error) {
    console.log('❌ Registration failed:', error.response?.data || error.message);
  }
}

async function testLogin() {
  try {
    console.log('Testing login through frontend...');
    
    const formData = new FormData();
    formData.append('username', 'testuser4');
    formData.append('password', 'test123');
    
    const response = await axios.post('http://localhost:3000/api/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      }
    });
    
    console.log('✅ Login successful:', response.data);
  } catch (error) {
    console.log('❌ Login failed:', error.response?.data || error.message);
  }
}

async function runTests() {
  await testRegistration();
  await testLogin();
}

runTests();
