# 🔑 Walmart Consumer ID Setup Guide

Since you have a **Walmart Consumer ID**, here's how to configure the system to use it:

## 📋 **Quick Setup for Consumer ID**

### 1. **Configure Your Environment**

Add these variables to your `.env` file:

```bash
# Walmart API Configuration - Consumer ID Method
WALMART_CONSUMER_ID=your_actual_consumer_id_here
WALMART_PRIVATE_KEY=your_actual_private_key_here
WALMART_API_BASE_URL=https://developer.api.walmart.com
```

### 2. **What You Need**

- ✅ **Consumer ID** (you already have this)
- ❓ **Private Key** (you need to get this from your Walmart developer account)

### 3. **Get Your Private Key**

1. **Log in to Walmart Developer Portal**:
   - Go to [developer.walmart.com](https://developer.walmart.com)
   - Sign in with your account

2. **Navigate to API Keys**:
   - Look for "API Keys" or "Credentials" section
   - Find your Consumer ID
   - Download or copy your Private Key

3. **Private Key Format**:
   - Usually a long string of characters
   - May be in PEM format (starts with `-----BEGIN PRIVATE KEY-----`)
   - Or a simple string format

### 4. **Test Your Configuration**

Run the test script to verify everything works:

```bash
python test_walmart_integration.py
```

## 🔧 **How It Works**

### **Consumer ID Authentication Flow**

1. **System detects** Consumer ID + Private Key credentials
2. **No separate authentication step** needed (unlike OAuth)
3. **Each request** includes Consumer ID and timestamp
4. **Walmart validates** the Consumer ID for each API call

### **Request Headers Used**

```http
WM_CONSUMER.ID: your_consumer_id
WM_CONSUMER.INTIMESTAMP: 1234567890
Accept: application/json
```

## ⚠️ **Important Notes**

### **Consumer ID vs OAuth 2.0**

| Method | Consumer ID | OAuth 2.0 |
|--------|-------------|-----------|
| **Setup** | ✅ You have this | ❌ Need Client ID + Secret |
| **Security** | ⚠️ Less secure | ✅ More secure |
| **Rate Limits** | ✅ Same limits | ✅ Same limits |
| **API Access** | ✅ Full access | ✅ Full access |
| **Future Support** | ⚠️ Legacy method | ✅ Modern standard |

### **Why Consumer ID Still Works**

- **Legacy authentication** method still supported
- **Same API access** as OAuth 2.0
- **No functional differences** in product search
- **Easier setup** if you already have credentials

## 🚀 **Next Steps**

1. **Add your Consumer ID** to `.env` file
2. **Get your Private Key** from Walmart Developer Portal
3. **Run the database migration**:
   ```bash
   psql -h localhost -U postgres -d agentic_shopping -f backend/migrations/add_walmart_fields.sql
   ```
4. **Start the system**:
   ```bash
   docker-compose up
   ```
5. **Test the integration**:
   ```bash
   python test_walmart_integration.py
   ```

## 🆘 **Troubleshooting**

### **"No valid Walmart API credentials found"**
- Check that `WALMART_CONSUMER_ID` is set
- Check that `WALMART_PRIVATE_KEY` is set
- Make sure there are no extra spaces in the values

### **"Walmart API authentication failed"**
- Verify your Consumer ID is correct
- Check that your Private Key is valid
- Ensure your Walmart developer account is active

### **"Rate limit exceeded"**
- Wait for the rate limit to reset
- Check your API usage in Walmart Developer Portal

## 📞 **Need Help?**

1. **Check Walmart Developer Portal** for your Private Key
2. **Verify your Consumer ID** is active
3. **Run the test script** to identify issues
4. **Check the logs** for detailed error messages

---

**You're all set! 🎉** Your Consumer ID will work perfectly with the Walmart integration.
