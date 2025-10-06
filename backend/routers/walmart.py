"""
Walmart API Router
Handles Walmart product search and integration endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from models import Product, User
from auth import get_current_user
from services.walmart_api import walmart_api
from pydantic import BaseModel
from typing import List, Optional
import json
from datetime import datetime

router = APIRouter()

class WalmartProductResponse(BaseModel):
    id: int
    name: str
    description: str
    price: float
    original_price: Optional[float] = None
    stock_quantity: int
    category: str
    brand: Optional[str] = None
    model: Optional[str] = None
    upc: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    customer_rating: float
    num_reviews: int
    availability: bool
    shipping_info: float
    data_source: str
    last_updated: datetime
    walmart_item_id: Optional[str] = None

class WalmartSearchRequest(BaseModel):
    query: str
    category: Optional[str] = None
    limit: int = 20

@router.get("/search", response_model=List[WalmartProductResponse])
async def search_walmart_products(
    query: str = Query(..., description="Search query for products"),
    category: Optional[str] = Query(None, description="Product category filter"),
    limit: int = Query(20, ge=1, le=25, description="Maximum number of results"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search products from Walmart API"""
    try:
        # Search products from Walmart API
        walmart_products = await walmart_api.search_products(query, category, limit)
        
        if not walmart_products:
            return []
        
        # Convert to response format
        products = []
        for product_data in walmart_products:
            # Check if product already exists in database
            existing_product = db.query(Product).filter(
                Product.walmart_item_id == product_data.get("walmart_item_id")
            ).first()
            
            if existing_product:
                # Update existing product
                existing_product.name = product_data.get("name", existing_product.name)
                existing_product.description = product_data.get("description", existing_product.description)
                existing_product.price = product_data.get("price", existing_product.price)
                existing_product.original_price = product_data.get("original_price", existing_product.original_price)
                existing_product.category = product_data.get("category", existing_product.category)
                existing_product.brand = product_data.get("brand", existing_product.brand)
                existing_product.model = product_data.get("model", existing_product.model)
                existing_product.upc = product_data.get("upc", existing_product.upc)
                existing_product.image_url = product_data.get("image_url", existing_product.image_url)
                existing_product.thumbnail_url = product_data.get("thumbnail_url", existing_product.thumbnail_url)
                existing_product.customer_rating = product_data.get("customer_rating", existing_product.customer_rating)
                existing_product.num_reviews = product_data.get("num_reviews", existing_product.num_reviews)
                existing_product.availability = product_data.get("availability", existing_product.availability)
                existing_product.shipping_info = product_data.get("shipping_info", existing_product.shipping_info)
                existing_product.data_source = "walmart"
                existing_product.last_updated = datetime.now()
                
                db.commit()
                db.refresh(existing_product)
                
                products.append(WalmartProductResponse(
                    id=existing_product.id,
                    name=existing_product.name,
                    description=existing_product.description,
                    price=existing_product.price,
                    original_price=existing_product.original_price,
                    stock_quantity=existing_product.stock_quantity,
                    category=existing_product.category,
                    brand=existing_product.brand,
                    model=existing_product.model,
                    upc=existing_product.upc,
                    image_url=existing_product.image_url,
                    thumbnail_url=existing_product.thumbnail_url,
                    customer_rating=existing_product.customer_rating,
                    num_reviews=existing_product.num_reviews,
                    availability=existing_product.availability,
                    shipping_info=existing_product.shipping_info,
                    data_source=existing_product.data_source,
                    last_updated=existing_product.last_updated,
                    walmart_item_id=existing_product.walmart_item_id
                ))
            else:
                # Create new product
                new_product = Product(
                    name=product_data.get("name", ""),
                    description=product_data.get("description", ""),
                    price=product_data.get("price", 0.0),
                    original_price=product_data.get("original_price"),
                    stock_quantity=product_data.get("stock_quantity", 999),
                    category=product_data.get("category", ""),
                    walmart_item_id=product_data.get("walmart_item_id"),
                    brand=product_data.get("brand"),
                    model=product_data.get("model"),
                    upc=product_data.get("upc"),
                    image_url=product_data.get("image_url"),
                    thumbnail_url=product_data.get("thumbnail_url"),
                    customer_rating=product_data.get("customer_rating", 0.0),
                    num_reviews=product_data.get("num_reviews", 0),
                    availability=product_data.get("availability", True),
                    shipping_info=product_data.get("shipping_info", 0.0),
                    data_source="walmart",
                    last_updated=datetime.now()
                )
                
                db.add(new_product)
                db.commit()
                db.refresh(new_product)
                
                products.append(WalmartProductResponse(
                    id=new_product.id,
                    name=new_product.name,
                    description=new_product.description,
                    price=new_product.price,
                    original_price=new_product.original_price,
                    stock_quantity=new_product.stock_quantity,
                    category=new_product.category,
                    brand=new_product.brand,
                    model=new_product.model,
                    upc=new_product.upc,
                    image_url=new_product.image_url,
                    thumbnail_url=new_product.thumbnail_url,
                    customer_rating=new_product.customer_rating,
                    num_reviews=new_product.num_reviews,
                    availability=new_product.availability,
                    shipping_info=new_product.shipping_info,
                    data_source=new_product.data_source,
                    last_updated=new_product.last_updated,
                    walmart_item_id=new_product.walmart_item_id
                ))
        
        return products
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Walmart search failed: {str(e)}")

@router.get("/product/{walmart_item_id}", response_model=WalmartProductResponse)
async def get_walmart_product_details(
    walmart_item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed product information from Walmart API"""
    try:
        # Get product details from Walmart API
        product_data = await walmart_api.get_product_details(walmart_item_id)
        
        if not product_data:
            raise HTTPException(status_code=404, detail="Product not found in Walmart")
        
        # Check if product exists in database
        existing_product = db.query(Product).filter(
            Product.walmart_item_id == walmart_item_id
        ).first()
        
        if existing_product:
            # Update existing product with detailed information
            existing_product.name = product_data.get("name", existing_product.name)
            existing_product.description = product_data.get("description", existing_product.description)
            existing_product.price = product_data.get("price", existing_product.price)
            existing_product.original_price = product_data.get("original_price", existing_product.original_price)
            existing_product.category = product_data.get("category", existing_product.category)
            existing_product.brand = product_data.get("brand", existing_product.brand)
            existing_product.model = product_data.get("model", existing_product.model)
            existing_product.upc = product_data.get("upc", existing_product.upc)
            existing_product.image_url = product_data.get("image_url", existing_product.image_url)
            existing_product.thumbnail_url = product_data.get("thumbnail_url", existing_product.thumbnail_url)
            existing_product.customer_rating = product_data.get("customer_rating", existing_product.customer_rating)
            existing_product.num_reviews = product_data.get("num_reviews", existing_product.num_reviews)
            existing_product.availability = product_data.get("availability", existing_product.availability)
            existing_product.shipping_info = product_data.get("shipping_info", existing_product.shipping_info)
            existing_product.warranty = product_data.get("warranty", existing_product.warranty)
            existing_product.dimensions = product_data.get("dimensions", existing_product.dimensions)
            existing_product.weight = product_data.get("weight", existing_product.weight)
            existing_product.color = product_data.get("color", existing_product.color)
            existing_product.size = product_data.get("size", existing_product.size)
            existing_product.material = product_data.get("material", existing_product.material)
            existing_product.features = json.dumps(product_data.get("features", []))
            existing_product.specifications = json.dumps(product_data.get("specifications", {}))
            existing_product.data_source = "walmart"
            existing_product.last_updated = datetime.now()
            
            db.commit()
            db.refresh(existing_product)
            
            return WalmartProductResponse(
                id=existing_product.id,
                name=existing_product.name,
                description=existing_product.description,
                price=existing_product.price,
                original_price=existing_product.original_price,
                stock_quantity=existing_product.stock_quantity,
                category=existing_product.category,
                brand=existing_product.brand,
                model=existing_product.model,
                upc=existing_product.upc,
                image_url=existing_product.image_url,
                thumbnail_url=existing_product.thumbnail_url,
                customer_rating=existing_product.customer_rating,
                num_reviews=existing_product.num_reviews,
                availability=existing_product.availability,
                shipping_info=existing_product.shipping_info,
                data_source=existing_product.data_source,
                last_updated=existing_product.last_updated,
                walmart_item_id=existing_product.walmart_item_id
            )
        else:
            # Create new product with detailed information
            new_product = Product(
                name=product_data.get("name", ""),
                description=product_data.get("description", ""),
                price=product_data.get("price", 0.0),
                original_price=product_data.get("original_price"),
                stock_quantity=product_data.get("stock_quantity", 999),
                category=product_data.get("category", ""),
                walmart_item_id=walmart_item_id,
                brand=product_data.get("brand"),
                model=product_data.get("model"),
                upc=product_data.get("upc"),
                image_url=product_data.get("image_url"),
                thumbnail_url=product_data.get("thumbnail_url"),
                customer_rating=product_data.get("customer_rating", 0.0),
                num_reviews=product_data.get("num_reviews", 0),
                availability=product_data.get("availability", True),
                shipping_info=product_data.get("shipping_info", 0.0),
                warranty=product_data.get("warranty"),
                dimensions=product_data.get("dimensions"),
                weight=product_data.get("weight"),
                color=product_data.get("color"),
                size=product_data.get("size"),
                material=product_data.get("material"),
                features=json.dumps(product_data.get("features", [])),
                specifications=json.dumps(product_data.get("specifications", {})),
                data_source="walmart",
                last_updated=datetime.now()
            )
            
            db.add(new_product)
            db.commit()
            db.refresh(new_product)
            
            return WalmartProductResponse(
                id=new_product.id,
                name=new_product.name,
                description=new_product.description,
                price=new_product.price,
                original_price=new_product.original_price,
                stock_quantity=new_product.stock_quantity,
                category=new_product.category,
                brand=new_product.brand,
                model=new_product.model,
                upc=new_product.upc,
                image_url=new_product.image_url,
                thumbnail_url=new_product.thumbnail_url,
                customer_rating=new_product.customer_rating,
                num_reviews=new_product.num_reviews,
                availability=new_product.availability,
                shipping_info=new_product.shipping_info,
                data_source=new_product.data_source,
                last_updated=new_product.last_updated,
                walmart_item_id=new_product.walmart_item_id
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get product details: {str(e)}")

@router.get("/recommendations/{walmart_item_id}", response_model=List[WalmartProductResponse])
async def get_walmart_recommendations(
    walmart_item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get product recommendations from Walmart API"""
    try:
        # Get recommendations from Walmart API
        recommendations_data = await walmart_api.get_product_recommendations(walmart_item_id)
        
        if not recommendations_data:
            return []
        
        # Convert to response format
        recommendations = []
        for product_data in recommendations_data:
            # Check if product already exists in database
            existing_product = db.query(Product).filter(
                Product.walmart_item_id == product_data.get("walmart_item_id")
            ).first()
            
            if existing_product:
                recommendations.append(WalmartProductResponse(
                    id=existing_product.id,
                    name=existing_product.name,
                    description=existing_product.description,
                    price=existing_product.price,
                    original_price=existing_product.original_price,
                    stock_quantity=existing_product.stock_quantity,
                    category=existing_product.category,
                    brand=existing_product.brand,
                    model=existing_product.model,
                    upc=existing_product.upc,
                    image_url=existing_product.image_url,
                    thumbnail_url=existing_product.thumbnail_url,
                    customer_rating=existing_product.customer_rating,
                    num_reviews=existing_product.num_reviews,
                    availability=existing_product.availability,
                    shipping_info=existing_product.shipping_info,
                    data_source=existing_product.data_source,
                    last_updated=existing_product.last_updated,
                    walmart_item_id=existing_product.walmart_item_id
                ))
            else:
                # Create new product for recommendation
                new_product = Product(
                    name=product_data.get("name", ""),
                    description=product_data.get("description", ""),
                    price=product_data.get("price", 0.0),
                    original_price=product_data.get("original_price"),
                    stock_quantity=product_data.get("stock_quantity", 999),
                    category=product_data.get("category", ""),
                    walmart_item_id=product_data.get("walmart_item_id"),
                    brand=product_data.get("brand"),
                    model=product_data.get("model"),
                    upc=product_data.get("upc"),
                    image_url=product_data.get("image_url"),
                    thumbnail_url=product_data.get("thumbnail_url"),
                    customer_rating=product_data.get("customer_rating", 0.0),
                    num_reviews=product_data.get("num_reviews", 0),
                    availability=product_data.get("availability", True),
                    shipping_info=product_data.get("shipping_info", 0.0),
                    data_source="walmart",
                    last_updated=datetime.now()
                )
                
                db.add(new_product)
                db.commit()
                db.refresh(new_product)
                
                recommendations.append(WalmartProductResponse(
                    id=new_product.id,
                    name=new_product.name,
                    description=new_product.description,
                    price=new_product.price,
                    original_price=new_product.original_price,
                    stock_quantity=new_product.stock_quantity,
                    category=new_product.category,
                    brand=new_product.brand,
                    model=new_product.model,
                    upc=new_product.upc,
                    image_url=new_product.image_url,
                    thumbnail_url=new_product.thumbnail_url,
                    customer_rating=new_product.customer_rating,
                    num_reviews=new_product.num_reviews,
                    availability=new_product.availability,
                    shipping_info=new_product.shipping_info,
                    data_source=new_product.data_source,
                    last_updated=new_product.last_updated,
                    walmart_item_id=new_product.walmart_item_id
                ))
        
        return recommendations
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recommendations: {str(e)}")

@router.get("/categories")
async def get_walmart_categories(
    current_user: User = Depends(get_current_user)
):
    """Get available product categories from Walmart"""
    try:
        categories = await walmart_api.get_categories()
        return {"categories": categories}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get categories: {str(e)}")

@router.get("/rate-limit")
async def get_walmart_rate_limit(
    current_user: User = Depends(get_current_user)
):
    """Get current Walmart API rate limit information"""
    try:
        rate_limit_info = walmart_api.get_rate_limit_info()
        return rate_limit_info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get rate limit info: {str(e)}")
