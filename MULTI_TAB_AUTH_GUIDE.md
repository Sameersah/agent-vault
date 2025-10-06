# 🔐 Multi-Tab Authentication Guide

## Problem Solved
Previously, logging in as admin in one tab would overwrite the user session in another tab because both tabs shared the same `localStorage.getItem('token')`. Now each tab maintains its own authentication session.

## ✅ Solution Implemented

### 1. **AuthManager Class** (`/src/utils/authManager.js`)
- **Tab-specific sessions**: Each tab gets a unique tab ID
- **SessionStorage + LocalStorage**: Combines tab-specific storage with cross-tab communication
- **Token validation**: Automatic expiry checking (24 hours)
- **Cross-tab communication**: Tabs can see each other's sessions but maintain independence

### 2. **Updated Components**
- **ChatInterface**: Now uses `authManager.getToken()` instead of `localStorage.getItem('token')`
- **AdminConsole**: Same update for admin authentication
- **Login**: Stores tokens via `authManager.setToken(token, userInfo)`

### 3. **AuthDebugger Component** (`/src/components/AuthDebugger.js`)
- **Real-time monitoring**: Shows current tab's auth status
- **Session switching**: Switch between different user sessions
- **Visual feedback**: Color-coded roles and status indicators

## 🧪 How to Test Multi-Tab Authentication

### **Step 1: Start the Application**
```bash
# Start backend (if not already running)
cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload &

# Start frontend
npm start
```

### **Step 2: Test User Authentication**
1. **Open Tab 1**: Go to `http://localhost:3000`
2. **Register/Login as User**: 
   - Username: `testuser`
   - Email: `testuser@example.com`
   - Password: `password123`
   - Role: `user`
3. **Navigate to Chat**: You should see the chat interface
4. **Check AuthDebugger**: Bottom-right corner shows your auth status

### **Step 3: Test Admin Authentication**
1. **Open Tab 2**: Open a new tab to `http://localhost:3000`
2. **Register/Login as Admin**:
   - Username: `testadmin`
   - Email: `testadmin@example.com`
   - Password: `password123`
   - Role: `admin`
3. **Navigate to Admin**: Go to `http://localhost:3000/admin`
4. **Check AuthDebugger**: Should show admin role

### **Step 4: Verify Independence**
1. **Switch between tabs**: Both should maintain their respective sessions
2. **Check AuthDebugger**: Each tab shows different user info
3. **Test functionality**: 
   - Tab 1 (User): Can use chat interface
   - Tab 2 (Admin): Can access admin console

### **Step 5: Test Session Switching**
1. **In AuthDebugger**: You should see both sessions listed
2. **Click "Switch"**: Switch between user and admin sessions
3. **Verify**: Each tab can switch to the other's session

## 🔍 AuthDebugger Features

### **Real-time Information**
- **Tab ID**: Unique identifier for each tab
- **Authentication Status**: ✅/❌ indicator
- **User Info**: Username and role
- **Token**: Truncated token for debugging
- **Role Badge**: Color-coded role indicator

### **Session Management**
- **All Sessions**: Shows all active sessions across tabs
- **Switch Sessions**: Click to switch to another user's session
- **Clear Auth**: Logout from current tab
- **Refresh**: Reload the page

### **Visual Indicators**
- 🟢 **Green**: User role
- 🟡 **Yellow**: Analyst role  
- 🔴 **Red**: Admin role

## 🛠️ Technical Implementation

### **Storage Strategy**
```javascript
// Each tab gets unique storage
sessionStorage.setItem(`tab_${tabId}`, authData);

// Cross-tab communication via localStorage
localStorage.setItem('auth_sessions', allSessions);
```

### **Token Management**
```javascript
// Get current tab's token
const token = authManager.getToken();

// Set token with user info
authManager.setToken(token, userInfo);

// Check authentication
const isAuth = authManager.isAuthenticated();
```

### **Role-based Access**
```javascript
// Check specific roles
const isAdmin = authManager.isAdmin();
const isUser = authManager.isUser();
const role = authManager.getAuthRole();
```

## 🎯 Expected Behavior

### **✅ What Works Now**
1. **Independent Sessions**: Each tab maintains its own authentication
2. **Role-based Access**: Admin tab can't access user features and vice versa
3. **Session Persistence**: Sessions survive page refreshes
4. **Cross-tab Visibility**: Tabs can see each other's sessions
5. **Session Switching**: Ability to switch between different user sessions

### **🔒 Security Features**
1. **Token Expiry**: Automatic 24-hour token expiration
2. **Tab Isolation**: Each tab's session is independent
3. **Role Validation**: Server-side role checking
4. **Session Cleanup**: Automatic cleanup of expired sessions

## 🚀 Usage Scenarios

### **Scenario 1: Developer Testing**
- **Tab 1**: User interface testing
- **Tab 2**: Admin interface testing
- **Benefit**: Test both interfaces simultaneously

### **Scenario 2: Support Team**
- **Tab 1**: Customer support (user view)
- **Tab 2**: Admin console (system monitoring)
- **Benefit**: Provide support while monitoring system

### **Scenario 3: Multi-role Testing**
- **Tab 1**: Regular user testing
- **Tab 2**: Analyst role testing
- **Tab 3**: Admin role testing
- **Benefit**: Test all user roles simultaneously

## 🐛 Troubleshooting

### **Issue: Sessions Not Persisting**
- **Check**: Browser developer tools → Application → Session Storage
- **Solution**: Ensure cookies/localStorage is enabled

### **Issue: AuthDebugger Not Showing**
- **Check**: Console for JavaScript errors
- **Solution**: Refresh the page

### **Issue: Can't Switch Sessions**
- **Check**: Both tabs are logged in
- **Solution**: Ensure both users are registered and logged in

### **Issue: Token Expired**
- **Check**: AuthDebugger shows "❌ No" for authenticated
- **Solution**: Re-login to get fresh token

## 📊 Monitoring

The AuthDebugger provides real-time monitoring of:
- Current tab's authentication status
- All active sessions across tabs
- User roles and permissions
- Token status and expiry
- Session switching capabilities

This implementation ensures that you can now have **separate authentication sessions** for different tabs, allowing you to test both user and admin interfaces simultaneously! 🎉
