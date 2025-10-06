# 🛒 Walmart API Integration Guide

This document explains how to set up and use the Walmart API integration in the Agentic Shopping system.

## 📋 Overview

The Walmart integration replaces the local catalog database with live product data from Walmart's APIs. This provides:

- **Real-time product data** from Walmart's extensive catalog
- **Live pricing and availability** information
- **Rich product details** including images, ratings, and specifications
- **Automatic fallback** to local database if Walmart API is unavailable
- **Rate limiting** to respect Walmart's API limits
- **Caching** to improve performance and reduce API calls

## 🔧 Setup Instructions

### 1. Get Walmart API Credentials

You have **two authentication options**:

#### **Option A: OAuth 2.0 (Recommended)**
1. **Register for Walmart Marketplace**:
   - Visit [Walmart Developer Portal](https://developer.walmart.com/us-marketplace/docs/getting-started)
   - Sign up as a Walmart Marketplace seller
   - Complete the registration process

2. **Get OAuth Credentials**:
   - Log in to the Walmart Developer Portal
   - Navigate to your developer dashboard
   - Create a new application
   - Copy your `Client ID` and `Client Secret`

#### **Option B: Consumer ID + Private Key (Legacy)**
1. **If you already have Consumer ID**:
   - Use your existing `Consumer ID`
   - Get your `Private Key` from your Walmart developer account
   - This method is still supported but OAuth 2.0 is preferred

### 2. Configure Environment Variables

Update your `.env` file with Walmart credentials:

#### **Option A: OAuth 2.0 (Recommended)**
```bash
# Walmart API Configuration - OAuth 2.0
WALMART_CLIENT_ID=your_walmart_client_id_here
WALMART_CLIENT_SECRET=your_walmart_client_secret_here
WALMART_API_BASE_URL=https://developer.api.walmart.com
```

#### **Option B: Consumer ID + Private Key (Legacy)**
```bash
# Walmart API Configuration - Consumer ID
WALMART_CONSUMER_ID=your_walmart_consumer_id_here
WALMART_PRIVATE_KEY=your_walmart_private_key_here
WALMART_API_BASE_URL=https://developer.api.walmart.com
```

**Note**: The system will automatically detect which authentication method you're using based on the credentials you provide.

### 3. Run Database Migration

Apply the database migration to add Walmart-specific fields:

```bash
# Connect to your PostgreSQL database
psql -h localhost -U postgres -d agentic_shopping

# Run the migration
\i backend/migrations/add_walmart_fields.sql
```

### 4. Start the System

```bash
# Start the entire system
docker-compose up

# Or start just the backend for testing
docker-compose up backend
```

## 🧪 Testing the Integration

### Run the Test Suite

```bash
# Run the comprehensive test suite
python test_walmart_integration.py
```

### Manual Testing

1. **Test API Endpoints**:
   ```bash
   # Search for products
   curl "http://localhost:8000/api/walmart/search?query=laptop&limit=5"
   
   # Get product details
   curl "http://localhost:8000/api/walmart/product/{walmart_item_id}"
   
   # Get recommendations
   curl "http://localhost:8000/api/walmart/recommendations/{walmart_item_id}"
   
   # Check rate limits
   curl "http://localhost:8000/api/walmart/rate-limit"
   ```

2. **Test Chat Integration**:
   - Visit `http://localhost:3000`
   - Login with your account
   - Try these messages:
     - "I want to buy a laptop"
     - "Show me smartphones"
     - "Find me some headphones"
     - "I need a coffee maker"

## 🏗️ Architecture

### Components

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React UI      │    │   FastAPI        │    │   PostgreSQL    │
│   (Frontend)    │◄──►│   (Backend)      │◄──►│   (Database)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │   LangChain     │
                    │   AI Agents     │
                    └─────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
            ┌─────────────┐    ┌─────────────┐
            │Orchestrator │    │  Checkout   │
            │   Agent     │    │   Agent     │
            └─────────────┘    └─────────────┘
                    │
                    ▼
            ┌─────────────────┐
            │  Walmart API    │
            │   Service       │
            └─────────────────┘
```

### Data Flow

1. **User sends message** → Chat interface
2. **Orchestrator Agent** → Extracts search terms
3. **Walmart API Service** → Searches Walmart products
4. **Database** → Stores/updates product data
5. **LangChain LLM** → Generates response with products
6. **User** → Sees product recommendations

## 📊 API Endpoints

### Walmart API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/walmart/search` | GET | Search products from Walmart |
| `/api/walmart/product/{item_id}` | GET | Get detailed product information |
| `/api/walmart/recommendations/{item_id}` | GET | Get product recommendations |
| `/api/walmart/categories` | GET | Get available categories |
| `/api/walmart/rate-limit` | GET | Check API rate limits |

### Parameters

#### Search Endpoint
- `query` (required): Search query string
- `category` (optional): Product category filter
- `limit` (optional): Maximum results (1-25, default: 20)

#### Product Endpoint
- `walmart_item_id` (required): Walmart item ID

## 🔒 Security & Rate Limiting

### Rate Limiting
- **60 requests per minute** (configurable)
- **Automatic rate limit detection** from Walmart API headers
- **Request queuing** when rate limits are exceeded
- **Graceful degradation** to local database

### Error Handling
- **API failures** → Fallback to local database
- **Rate limit exceeded** → Show error message
- **Authentication errors** → Log and retry
- **Network timeouts** → Retry with backoff

### Data Privacy
- **No sensitive data** stored from Walmart API
- **Product data only** (no personal information)
- **Secure API credentials** in environment variables
- **Audit logging** for all API calls

## 📈 Performance Optimization

### Caching Strategy
- **Database caching** of Walmart products
- **Automatic updates** when products are accessed
- **Batch processing** for multiple products
- **Efficient queries** with proper indexing

### Database Optimization
- **Indexes** on frequently queried fields
- **Connection pooling** for database access
- **Async operations** for better concurrency
- **Query optimization** for large datasets

## 🐛 Troubleshooting

### Common Issues

1. **"Walmart API authentication failed"**
   - Check your `WALMART_CLIENT_ID` and `WALMART_CLIENT_SECRET`
   - Verify your Walmart Marketplace account is active
   - Ensure you're using the correct API base URL

2. **"Rate limit exceeded"**
   - Wait for the rate limit to reset
   - Check your API usage in the Walmart Developer Portal
   - Consider implementing request queuing

3. **"Product search failed"**
   - Check your internet connection
   - Verify the Walmart API is accessible
   - Check the backend logs for detailed error messages

4. **"Database migration failed"**
   - Ensure PostgreSQL is running
   - Check database permissions
   - Verify the migration file exists

### Debug Mode

Enable debug logging:

```bash
# Set environment variable
export LOG_LEVEL=DEBUG

# Restart the backend
docker-compose restart backend
```

### Logs

Check the logs for detailed information:

```bash
# Backend logs
docker-compose logs backend

# Database logs
docker-compose logs postgres
```

## 📚 API Documentation

### Walmart API Documentation
- [Walmart Developer Portal](https://developer.walmart.com/us-marketplace/docs)
- [Search API](https://developer.walmart.com/us-marketplace/docs/item-search-api)
- [Item Management API](https://developer.walmart.com/us-marketplace/docs/item-management-api-overview-1)
- [Recommendations API](https://developer.walmart.com/us-marketplace/docs/recommendations-api)

### Rate Limits
- **Search API**: 5,000 requests per day
- **Item API**: 5,000 requests per day
- **Recommendations API**: 1,000 requests per day

## 🚀 Production Deployment

### Environment Setup
1. **Production Walmart credentials**
2. **Secure environment variables**
3. **Database backup strategy**
4. **Monitoring and alerting**

### Scaling Considerations
- **API rate limits** (5,000 requests/day)
- **Database performance** with large product catalogs
- **Caching strategy** for high traffic
- **Load balancing** for multiple instances

## 📞 Support

### Getting Help
1. **Check the logs** for error messages
2. **Run the test suite** to identify issues
3. **Verify environment variables** are set correctly
4. **Check Walmart API status** in their developer portal

### Contact Information
- **Walmart API Support**: [Developer Portal](https://developer.walmart.com/us-marketplace/docs)
- **System Issues**: Check the project repository issues

## 🎯 Next Steps

1. **Set up your Walmart API credentials**
2. **Run the database migration**
3. **Test the integration** with the test suite
4. **Deploy to production** with proper monitoring
5. **Monitor API usage** and optimize as needed

---

**Happy Shopping! 🛒✨**
