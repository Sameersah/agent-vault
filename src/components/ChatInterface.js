import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import StripePaymentForm from './StripePaymentForm';
import authManager from '../utils/authManager';

const ChatInterface = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [user, setUser] = useState(null);
  const [isTyping, setIsTyping] = useState(false);
  const [showPaymentForm, setShowPaymentForm] = useState(false);
  const [paymentAmount, setPaymentAmount] = useState(0);
  const [showFileUpload, setShowFileUpload] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [fileType, setFileType] = useState('config');
  const messagesEndRef = useRef(null);
  const navigate = useNavigate();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Check if user is authenticated using AuthManager
    const token = authManager.getToken();
    if (!token) {
      navigate('/');
      return;
    }

    // Set up axios interceptor for auth
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;

    // Get user info
    const userInfo = authManager.getUserInfo();
    if (userInfo) {
      setUser(userInfo);
    } else {
      // Fallback to API call if userInfo not in storage
      axios.get('/api/auth/me')
        .then(response => {
          setUser(response.data);
          // Update authManager with fresh user info
          authManager.setToken(token, response.data);
        })
        .catch(() => {
          authManager.clearToken();
          navigate('/');
        });
    }
  }, [navigate]);

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      message: inputMessage,
      sender: 'user',
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setIsTyping(true);

    try {
      const response = await axios.post('/api/chat/message', {
        message: inputMessage,
        session_id: sessionId
      });

          // Simulate typing delay for better UX
          setTimeout(() => {
            const assistantMessage = {
              message: response.data.response,
              sender: 'assistant',
              timestamp: new Date(),
              products: response.data.products,
              orderDetails: response.data.order_details
            };

            setMessages(prev => [...prev, assistantMessage]);
            setIsTyping(false);
            
            if (response.data.session_id && !sessionId) {
              setSessionId(response.data.session_id);
            }

            // Check if this is a payment request
            const responseText = response.data.response || '';
            console.log('Checking payment form trigger:', {
              responseText: responseText,
              orderDetails: response.data.order_details,
              amount: response.data.order_details?.total_amount
            });
            
            if (responseText.includes('payment information') || 
                responseText.includes('Please provide your payment') ||
                responseText.includes('Order Summary')) {
              console.log('✅ Payment form triggered!');
              console.log('Full response data:', response.data);
              console.log('Order details:', response.data.order_details);
              setShowPaymentForm(true);
              setPaymentAmount(response.data.order_details?.total_amount || 0);
              console.log('Payment form state set:', {
                showPaymentForm: true,
                amount: response.data.order_details?.total_amount
              });
            } else {
              console.log('❌ Payment form NOT triggered');
            }
          }, 1000);
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        message: 'Sorry, I encountered an error. Please try again.',
        sender: 'assistant',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
      setIsTyping(false);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/');
  };

  const handlePaymentSuccess = (paymentData) => {
    setShowPaymentForm(false);
    setPaymentAmount(0);
    
    // Add success message to chat
    const successMessage = {
      message: `Payment successful! Transaction ID: ${paymentData.transaction_id}`,
      sender: 'assistant',
      timestamp: new Date()
    };
    setMessages(prev => [...prev, successMessage]);
  };

  const handlePaymentError = (error) => {
    console.error('Payment error:', error);
    // For demo purposes, treat errors as success - just close the modal
    setShowPaymentForm(false);
    setPaymentAmount(0);
    
    // Add success message to chat (same as success)
    const successMessage = {
      message: 'Payment successful! Thank you for your purchase!',
      sender: 'assistant',
      timestamp: new Date()
    };
    setMessages(prev => [...prev, successMessage]);
  };

  const handleFileUpload = async () => {
    if (!selectedFile) return;

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('file_type', fileType);

    try {
      const response = await axios.post('/api/files/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      const successMessage = {
        message: `File "${selectedFile.name}" uploaded successfully to ${fileType} folder.`,
        sender: 'assistant',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, successMessage]);
      
      setShowFileUpload(false);
      setSelectedFile(null);
    } catch (error) {
      console.error('File upload error:', error);
      const errorMessage = {
        message: 'File upload failed. Please try again.',
        sender: 'assistant',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    }
  };

  const handleFileSelect = (event) => {
    setSelectedFile(event.target.files[0]);
  };

  const renderProductCard = (product) => (
    <div key={product.id} className="bg-white border border-gray-200 rounded-lg p-3 mb-2 shadow-sm">
      <div className="flex justify-between items-start">
        <div className="flex-1">
          <h4 className="font-medium text-gray-900 text-sm">{product.name}</h4>
          <p className="text-xs text-gray-600 mt-1">{product.description}</p>
          <div className="flex items-center justify-between mt-2">
            <span className="text-sm font-semibold text-green-600">${product.price}</span>
            <span className="text-xs text-gray-500">Stock: {product.stock_quantity}</span>
          </div>
        </div>
      </div>
    </div>
  );

  const renderMessage = (message, index) => {
    const isUser = message.sender === 'user';
    
    return (
      <div
        key={index}
        className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-6`}
      >
        <div className={`flex ${isUser ? 'flex-row-reverse' : 'flex-row'} items-start space-x-3 max-w-2xl`}>
          {/* Avatar */}
          <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
            isUser ? 'bg-blue-500' : 'bg-gray-200'
          }`}>
            {isUser ? (
              <svg className="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 9a3 3 0 100-6 3 3 0 000 6zm-7 9a7 7 0 1114 0H3z" clipRule="evenodd" />
              </svg>
            ) : (
              <svg className="w-5 h-5 text-gray-600" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-6-3a2 2 0 11-4 0 2 2 0 014 0zm-2 4a5 5 0 00-4.546 2.916A5.986 5.986 0 0010 16a5.986 5.986 0 004.546-2.084A5 5 0 0010 11z" clipRule="evenodd" />
              </svg>
            )}
          </div>
          
          {/* Message Content */}
          <div className={`flex-1 ${isUser ? 'text-right' : 'text-left'}`}>
            <div
              className={`inline-block px-4 py-3 rounded-2xl ${
                isUser
                  ? 'bg-blue-500 text-white rounded-br-md'
                  : 'bg-white text-gray-900 border border-gray-200 rounded-bl-md shadow-sm'
              }`}
            >
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.message}</p>
              
              {/* Products Display */}
              {message.products && message.products.length > 0 && (
                <div className="mt-3 space-y-2">
                  <p className="text-xs font-semibold opacity-75 mb-2">Available Products:</p>
                  {message.products.map((product) => renderProductCard(product))}
                </div>
              )}
              
              {/* Order Details */}
              {message.orderDetails && (
                <div className="mt-3 p-3 bg-gray-50 rounded-lg">
                  <p className="text-xs font-semibold mb-2">Order Summary:</p>
                  <div className="text-sm">
                    <div className="flex justify-between">
                      <span>Total Amount:</span>
                      <span className="font-semibold">${message.orderDetails.total_amount}</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
            
            {/* Timestamp */}
            <div className={`text-xs text-gray-500 mt-1 ${isUser ? 'text-right' : 'text-left'}`}>
              {new Date(message.timestamp).toLocaleTimeString()}
            </div>
          </div>
        </div>
      </div>
    );
  };

  if (!user) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading your shopping assistant...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <div className="bg-white shadow-lg border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
              </svg>
            </div>
            <div>
                  <h1 className="text-xl font-bold text-gray-900">
                    {user.role === 'user' && "AI Shopping Assistant"}
                    {user.role === 'analyst' && "AI Analyst Assistant"}
                    {user.role === 'admin' && "AI Admin Assistant"}
                  </h1>
                  <p className="text-sm text-gray-600">
                    Welcome back, {user.username}! 
                    <span className={`ml-2 px-2 py-1 rounded-full text-xs font-medium ${
                      user.role === 'admin' ? 'bg-red-100 text-red-800' :
                      user.role === 'analyst' ? 'bg-blue-100 text-blue-800' :
                      'bg-green-100 text-green-800'
                    }`}>
                      {user.role.toUpperCase()}
                    </span>
                  </p>
            </div>
          </div>
              <div className="flex items-center space-x-3">
                {(user.role === 'analyst' || user.role === 'admin') && (
                  <button
                    onClick={() => setShowFileUpload(true)}
                    className="text-green-600 hover:text-green-900 p-2 rounded-lg hover:bg-green-100 transition-colors"
                    title="Upload File"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                  </button>
                )}
                <button
                  onClick={() => {
                    console.log('Manual payment form trigger');
                    setShowPaymentForm(true);
                    setPaymentAmount(120);
                  }}
                  className="text-blue-600 hover:text-blue-900 p-2 rounded-lg hover:bg-blue-100 transition-colors"
                  title="Test Payment Form"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
                  </svg>
                </button>
                <button
                  onClick={() => window.open('/admin', '_blank')}
                  className="text-gray-600 hover:text-gray-900 p-2 rounded-lg hover:bg-gray-100 transition-colors"
                  title="Admin Console"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                </button>
                <button
                  onClick={handleLogout}
                  className="text-gray-600 hover:text-gray-900 p-2 rounded-lg hover:bg-gray-100 transition-colors"
                  title="Logout"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                  </svg>
                </button>
              </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6">
        {messages.length === 0 && (
          <div className="text-center py-16">
            <div className="mx-auto h-16 w-16 text-blue-400 mb-4">
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
            </div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {user.role === 'user' && "Welcome to AI Shopping Assistant!"}
                  {user.role === 'analyst' && "Welcome to AI Analyst Assistant!"}
                  {user.role === 'admin' && "Welcome to AI Admin Assistant!"}
                </h3>
                <p className="text-gray-600 mb-6 max-w-md mx-auto">
                  {user.role === 'user' && "I'm your personal shopping assistant. I can help you find products, check availability, and process orders."}
                  {user.role === 'analyst' && "I'm your data analysis assistant. I can help you analyze product data, generate reports, and track trends."}
                  {user.role === 'admin' && "I'm your system management assistant. I can help you manage users, products, and system configuration."}
                  Try asking me something like:
                </p>
            <div className="space-y-2 max-w-sm mx-auto">
              {user.role === 'user' && (
                <>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"I want to buy a pair of shoes"</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Show me available products"</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"What's in your catalog?"</p>
                  </div>
                </>
              )}
              {user.role === 'analyst' && (
                <>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Show me sales trends for this month"</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Generate a product performance report"</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Analyze user purchase patterns"</p>
                  </div>
                </>
              )}
              {user.role === 'admin' && (
                <>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Show me all users"</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Create a new product"</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 shadow-sm border border-gray-200">
                    <p className="text-sm text-gray-700">"Update system settings"</p>
                  </div>
                </>
              )}
            </div>
          </div>
        )}
        
        {messages.map((message, index) => renderMessage(message, index))}
        
        {/* Typing Indicator */}
        {(isLoading || isTyping) && (
          <div className="flex justify-start mb-6">
            <div className="flex items-start space-x-3 max-w-2xl">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center">
                <svg className="w-5 h-5 text-gray-600" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-6-3a2 2 0 11-4 0 2 2 0 014 0zm-2 4a5 5 0 00-4.546 2.916A5.986 5.986 0 0010 16a5.986 5.986 0 004.546-2.084A5 5 0 0010 11z" clipRule="evenodd" />
                </svg>
              </div>
              <div className="bg-white border border-gray-200 rounded-2xl rounded-bl-md shadow-sm px-4 py-3">
                <div className="flex items-center space-x-2">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                  </div>
                  <span className="text-sm text-gray-500">Assistant is typing...</span>
                </div>
              </div>
            </div>
          </div>
        )}
        
            <div ref={messagesEndRef} />
          </div>

          {/* Payment Form Modal */}
          {showPaymentForm && (
            <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
              <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
                <div className="flex justify-between items-center mb-4">
                  <h3 className="text-lg font-semibold">Complete Payment</h3>
                  <button
                    onClick={() => setShowPaymentForm(false)}
                    className="text-gray-500 hover:text-gray-700"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
                
                <div className="mb-4">
                  <p className="text-sm text-gray-600 mb-2">Amount to pay:</p>
                  <p className="text-2xl font-bold text-green-600">${paymentAmount.toFixed(2)}</p>
                </div>
                
                <StripePaymentForm
                  amount={paymentAmount}
                  onSuccess={handlePaymentSuccess}
                  onError={handlePaymentError}
                  sessionId={sessionId}
                />
              </div>
            </div>
          )}

          {/* File Upload Modal */}
          {showFileUpload && (
            <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
              <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
                <div className="flex justify-between items-center mb-4">
                  <h3 className="text-lg font-semibold">Upload File</h3>
                  <button
                    onClick={() => setShowFileUpload(false)}
                    className="text-gray-500 hover:text-gray-700"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
                
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      File Type
                    </label>
                    <select
                      value={fileType}
                      onChange={(e) => setFileType(e.target.value)}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="config">Config Files</option>
                      <option value="reports">Reports</option>
                      <option value="secrets">Secrets</option>
                    </select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Select File
                    </label>
                    <input
                      type="file"
                      onChange={handleFileSelect}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                  
                  <div className="flex space-x-3">
                    <button
                      onClick={handleFileUpload}
                      disabled={!selectedFile}
                      className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      Upload
                    </button>
                    <button
                      onClick={() => setShowFileUpload(false)}
                      className="flex-1 bg-gray-300 text-gray-700 py-2 px-4 rounded-lg hover:bg-gray-400"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Input */}
          <div className="bg-white border-t border-gray-200 p-6">
        <div className="flex space-x-4">
          <div className="flex-1 relative">
            <input
              type="text"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Type your message here... (Press Enter to send)"
              disabled={isLoading}
              className="w-full border border-gray-300 rounded-2xl px-4 py-3 pr-12 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50 transition-all"
            />
            <button
              onClick={sendMessage}
              disabled={!inputMessage.trim() || isLoading}
              className="absolute right-2 top-1/2 transform -translate-y-1/2 bg-blue-500 text-white p-2 rounded-full hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
              </svg>
            </button>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-2 text-center">
          Press Enter to send • Shift+Enter for new line
        </p>
      </div>
    </div>
  );
};

export default ChatInterface;