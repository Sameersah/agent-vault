/**
 * Authentication Manager for Multi-Tab Support
 * Allows separate authentication sessions for different tabs
 */

class AuthManager {
  constructor() {
    this.tabId = this.generateTabId();
    this.currentTabKey = `tab_${this.tabId}`;
    
    // No cross-tab communication needed - complete isolation
  }

  generateTabId() {
    // Generate a unique tab ID
    return Date.now().toString(36) + Math.random().toString(36).substr(2);
  }

  getTabId() {
    return this.tabId;
  }

  setToken(token, userInfo = null) {
    // Generate a new tab ID for each login to ensure complete isolation
    this.tabId = this.generateTabId();
    this.currentTabKey = `tab_${this.tabId}`;
    
    const authData = {
      token,
      userInfo,
      timestamp: Date.now(),
      tabId: this.tabId
    };

    // Store ONLY in sessionStorage for this tab (complete isolation)
    sessionStorage.setItem(this.currentTabKey, JSON.stringify(authData));
    
    
    // Clear any old sessions from this tab to prevent conflicts
    this.clearOldSessions();
  }

  getToken() {
    // Only use sessionStorage (tab-specific, no cross-tab interference)
    const sessionData = sessionStorage.getItem(this.currentTabKey);
    
    if (sessionData) {
      const authData = JSON.parse(sessionData);
      
      // Check if token is still valid (not expired)
      if (this.isTokenValid(authData)) {
        return authData.token;
      }
    }

    // If no session found with current tab key, try to find the most recent session
    if (!sessionData) {
      const mostRecentSession = this.findMostRecentSession();
      if (mostRecentSession) {
        // Update current tab key to the most recent session
        this.currentTabKey = mostRecentSession.key;
        this.tabId = mostRecentSession.tabId;
        return mostRecentSession.token;
      }
    }

    return null;
  }

  getUserInfo() {
    // Only use sessionStorage (tab-specific, no cross-tab interference)
    const sessionData = sessionStorage.getItem(this.currentTabKey);
    if (sessionData) {
      const authData = JSON.parse(sessionData);
      if (this.isTokenValid(authData)) {
        return authData.userInfo;
      }
    }

    // If no session found with current tab key, try to find the most recent session
    const mostRecentSession = this.findMostRecentSession();
    if (mostRecentSession) {
      // Update current tab key to the most recent session
      this.currentTabKey = mostRecentSession.key;
      this.tabId = mostRecentSession.tabId;
      return mostRecentSession.userInfo;
    }

    return null;
  }

  isTokenValid(authData) {
    if (!authData || !authData.token) return false;
    
    // Check if token is expired (assuming 24 hour expiry)
    const tokenAge = Date.now() - authData.timestamp;
    const maxAge = 24 * 60 * 60 * 1000; // 24 hours
    
    return tokenAge < maxAge;
  }

  // Removed getAllSessions - no longer needed for complete isolation

  clearToken() {
    // Clear from sessionStorage only (complete isolation)
    sessionStorage.removeItem(this.currentTabKey);
  }

  clearOldSessions() {
    // Clear any old sessions from this tab to prevent conflicts
    const keysToRemove = [];
    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);
      if (key && key.startsWith('tab_') && key !== this.currentTabKey) {
        keysToRemove.push(key);
      }
    }
    keysToRemove.forEach(key => sessionStorage.removeItem(key));
  }

  findMostRecentSession() {
    // Find the most recent session in sessionStorage
    let mostRecent = null;
    let latestTimestamp = 0;
    
    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);
      if (key && key.startsWith('tab_')) {
        try {
          const sessionData = JSON.parse(sessionStorage.getItem(key));
          if (sessionData && sessionData.timestamp > latestTimestamp) {
            latestTimestamp = sessionData.timestamp;
            mostRecent = {
              key,
              tabId: sessionData.tabId,
              token: sessionData.token,
              userInfo: sessionData.userInfo,
              timestamp: sessionData.timestamp
            };
          }
        } catch (e) {
          // Invalid session data, skip
        }
      }
    }
    
    return mostRecent;
  }

  isAuthenticated() {
    return this.getToken() !== null;
  }

  getAuthRole() {
    const userInfo = this.getUserInfo();
    return userInfo ? userInfo.role : null;
  }

  isAdmin() {
    return this.getAuthRole() === 'admin';
  }

  isUser() {
    const role = this.getAuthRole();
    return role === 'user' || role === 'analyst';
  }

  // Removed cross-tab communication methods - complete isolation
}

// Create a singleton instance
const authManager = new AuthManager();

export default authManager;
