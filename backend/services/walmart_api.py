"""
Walmart API Service
Handles authentication, product search, and data retrieval from Walmart APIs
"""
import os
import httpx
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import logging
import hashlib
import hmac
import base64
from urllib.parse import urlparse, parse_qs, urlencode
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend

logger = logging.getLogger(__name__)

class WalmartAPIService:
    def __init__(self):
        # OAuth 2.0 credentials (preferred method)
        self.client_id = os.getenv("WALMART_CLIENT_ID")
        self.client_secret = os.getenv("WALMART_CLIENT_SECRET")
        
        # Legacy Consumer ID + Private Key credentials
        self.consumer_id = os.getenv("WALMART_CONSUMER_ID")
        self.private_key = os.getenv("WALMART_PRIVATE_KEY")
        
        self.base_url = os.getenv("WALMART_API_BASE_URL", "https://developer.api.walmart.com")
        self.access_token = None
        self.token_expires_at = None
        self.rate_limit_remaining = 1000  # Default rate limit
        self.rate_limit_reset = None
        
        # Rate limiting configuration
        self.max_requests_per_minute = 60
        self.request_timestamps = []
        
        # Determine authentication method
        self.auth_method = self._determine_auth_method()
    
    def _determine_auth_method(self) -> str:
        """Determine which authentication method to use"""
        if self.client_id and self.client_secret:
            return "oauth2"
        elif self.consumer_id and self.private_key:
            return "consumer_key"
        else:
            raise ValueError("No valid Walmart API credentials found. Please set either OAuth2 (CLIENT_ID + CLIENT_SECRET) or Consumer Key (CONSUMER_ID + PRIVATE_KEY) credentials.")
        
    async def authenticate(self) -> bool:
        """Authenticate with Walmart API using the determined method"""
        try:
            if self.auth_method == "oauth2":
                return await self._authenticate_oauth2()
            elif self.auth_method == "consumer_key":
                return await self._authenticate_consumer_key()
            else:
                raise ValueError(f"Unknown authentication method: {self.auth_method}")
                
        except Exception as e:
            logger.error(f"Walmart API authentication failed: {str(e)}")
            return False
    
    async def _authenticate_oauth2(self) -> bool:
        """Authenticate using OAuth 2.0 (Client ID + Client Secret)"""
        if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at:
            return True
            
        auth_url = f"{self.base_url}/v3/oauth/token"
        auth_data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(auth_url, data=auth_data)
            response.raise_for_status()
            
            auth_response = response.json()
            self.access_token = auth_response.get("access_token")
            expires_in = auth_response.get("expires_in", 3600)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            logger.info("Successfully authenticated with Walmart API using OAuth2")
            return True
    
    async def _authenticate_consumer_key(self) -> bool:
        """Authenticate using Consumer ID + Private Key (Legacy method)"""
        # For Consumer ID + Private Key, we don't need a separate auth step
        # The credentials are used directly in each request
        logger.info("Using Consumer ID + Private Key authentication")
        return True
    
    async def _check_rate_limit(self) -> bool:
        """Check if we can make a request based on rate limits"""
        now = datetime.now()
        
        # Remove timestamps older than 1 minute
        self.request_timestamps = [
            ts for ts in self.request_timestamps 
            if now - ts < timedelta(minutes=1)
        ]
        
        # Check if we're under the rate limit
        if len(self.request_timestamps) >= self.max_requests_per_minute:
            return False
            
        # Add current timestamp
        self.request_timestamps.append(now)
        return True
    
    async def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make authenticated request to Walmart API with rate limiting"""
        try:
            # Check rate limit
            if not await self._check_rate_limit():
                raise Exception("Rate limit exceeded. Please try again later.")
            
            # Ensure we're authenticated
            if not await self.authenticate():
                raise Exception("Failed to authenticate with Walmart API")
            
            url = f"{self.base_url}{endpoint}"
            headers = await self._get_auth_headers(endpoint, params)
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
                
                # Update rate limit info from headers
                if "X-RateLimit-Remaining" in response.headers:
                    self.rate_limit_remaining = int(response.headers["X-RateLimit-Remaining"])
                if "X-RateLimit-Reset" in response.headers:
                    self.rate_limit_reset = int(response.headers["X-RateLimit-Reset"])
                
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise Exception("Walmart API rate limit exceeded. Please try again later.")
            elif e.response.status_code == 401:
                raise Exception("Walmart API authentication failed. Please check credentials.")
            else:
                raise Exception(f"Walmart API error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            logger.error(f"Walmart API request failed: {str(e)}")
            raise Exception(f"Failed to fetch data from Walmart: {str(e)}")
    
    async def _get_auth_headers(self, endpoint: str = "", params: Dict = None) -> Dict[str, str]:
        """Get authentication headers based on the authentication method"""
        if self.auth_method == "oauth2":
            return {
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/json"
            }
        elif self.auth_method == "consumer_key":
            # Generate digital signature for Consumer ID + Private Key authentication
            timestamp = str(int(datetime.now().timestamp()))
            signature = self._generate_signature(endpoint, params, timestamp)
            
            return {
                "WM_CONSUMER.ID": self.consumer_id,
                "WM_CONSUMER.INTIMESTAMP": timestamp,
                "WM_SEC.AUTH_SIGNATURE": signature,
                "Accept": "application/json"
            }
        else:
            raise ValueError(f"Unknown authentication method: {self.auth_method}")
    
    def _generate_signature(self, endpoint: str, params: Dict = None, timestamp: str = None) -> str:
        """Generate digital signature for Walmart API authentication using RSA"""
        if not timestamp:
            timestamp = str(int(datetime.now().timestamp()))
        
        # Create the string to sign according to Walmart API spec
        # Format: ConsumerID\nTimestamp\nEndpoint\nQueryString
        string_to_sign = f"{self.consumer_id}\n{timestamp}\n{endpoint}"
        
        # Add query parameters if any
        if params:
            sorted_params = sorted(params.items())
            query_string = urlencode(sorted_params)
            string_to_sign += f"\n{query_string}"
        
        try:
            # Load private key from PEM format
            private_key = serialization.load_pem_private_key(
                self.private_key.encode('utf-8'),
                password=None,
                backend=default_backend()
            )
            
            # Sign the string using RSA with SHA-256
            signature = private_key.sign(
                string_to_sign.encode('utf-8'),
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            
            # Return base64 encoded signature
            return base64.b64encode(signature).decode('utf-8')
            
        except Exception as e:
            logger.error(f"Error generating RSA signature: {str(e)}")
            # Fallback: return a simple hash for testing
            return hashlib.sha256(string_to_sign.encode('utf-8')).hexdigest()
    
    async def search_products(self, query: str, category: Optional[str] = None, limit: int = 20) -> List[Dict]:
        """Search products using Walmart Search API"""
        try:
            params = {
                "query": query,
                "format": "json",
                "numItems": min(limit, 25)  # Walmart API max is 25
            }
            
            if category:
                params["categoryId"] = category
            
            response = await self._make_request("/v3/search", params)
            
            if not response or "items" not in response:
                return []
            
            products = []
            for item in response["items"]:
                product = self._map_walmart_item_to_product(item)
                if product:
                    products.append(product)
            
            logger.info(f"Found {len(products)} products for query: {query}")
            return products
            
        except Exception as e:
            logger.error(f"Product search failed: {str(e)}")
            raise Exception(f"Product search failed: {str(e)}")
    
    async def get_product_details(self, item_id: str) -> Optional[Dict]:
        """Get detailed product information using Walmart Item API"""
        try:
            response = await self._make_request(f"/v3/items/{item_id}")
            
            if not response or "item" not in response:
                return None
            
            return self._map_walmart_item_to_product(response["item"], detailed=True)
            
        except Exception as e:
            logger.error(f"Failed to get product details for {item_id}: {str(e)}")
            return None
    
    async def get_product_recommendations(self, item_id: str) -> List[Dict]:
        """Get product recommendations using Walmart Recommendations API"""
        try:
            response = await self._make_request(f"/v3/nbp?itemId={item_id}")
            
            if not response or "items" not in response:
                return []
            
            recommendations = []
            for item in response["items"]:
                product = self._map_walmart_item_to_product(item)
                if product:
                    recommendations.append(product)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to get recommendations for {item_id}: {str(e)}")
            return []
    
    def _map_walmart_item_to_product(self, item: Dict, detailed: bool = False) -> Optional[Dict]:
        """Map Walmart API item to our product format"""
        try:
            # Basic product mapping
            product = {
                "walmart_item_id": str(item.get("itemId", "")),
                "name": item.get("name", ""),
                "description": item.get("shortDescription", ""),
                "price": float(item.get("salePrice", 0)),
                "original_price": float(item.get("msrp", 0)),
                "category": item.get("categoryPath", ""),
                "brand": item.get("brandName", ""),
                "model": item.get("modelNumber", ""),
                "upc": item.get("upc", ""),
                "image_url": item.get("largeImage", ""),
                "thumbnail_url": item.get("thumbnailImage", ""),
                "customer_rating": float(item.get("customerRating", 0)),
                "num_reviews": int(item.get("numReviews", 0)),
                "stock_quantity": 999,  # Walmart doesn't provide exact stock
                "availability": item.get("availableOnline", True),
                "shipping_info": item.get("standardShipRate", 0),
                "data_source": "walmart",
                "last_updated": datetime.now().isoformat()
            }
            
            # Add detailed fields if requested
            if detailed and "attributes" in item:
                attributes = item["attributes"]
                product.update({
                    "warranty": attributes.get("warranty", ""),
                    "dimensions": attributes.get("dimensions", ""),
                    "weight": attributes.get("weight", ""),
                    "color": attributes.get("color", ""),
                    "size": attributes.get("size", ""),
                    "material": attributes.get("material", ""),
                    "features": attributes.get("features", []),
                    "specifications": attributes.get("specifications", {})
                })
            
            return product
            
        except Exception as e:
            logger.error(f"Failed to map Walmart item: {str(e)}")
            return None
    
    async def get_categories(self) -> List[Dict]:
        """Get available product categories"""
        try:
            response = await self._make_request("/v3/taxonomy")
            
            if not response or "categories" not in response:
                return []
            
            return response["categories"]
            
        except Exception as e:
            logger.error(f"Failed to get categories: {str(e)}")
            return []
    
    def get_rate_limit_info(self) -> Dict:
        """Get current rate limit information"""
        return {
            "remaining": self.rate_limit_remaining,
            "reset_time": self.rate_limit_reset,
            "requests_this_minute": len(self.request_timestamps),
            "max_per_minute": self.max_requests_per_minute
        }

# Global instance
walmart_api = WalmartAPIService()
