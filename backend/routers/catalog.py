from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Product
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

router = APIRouter()

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    stock_quantity: int
    category: str

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    stock_quantity: Optional[int] = None
    category: Optional[str] = None

class ProductResponse(BaseModel):
    id: int
    name: str
    description: str
    price: float
    stock_quantity: int
    category: str
    created_at: datetime
    updated_at: datetime

@router.get("/products", response_model=List[ProductResponse])
async def get_products(
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all products with optional filtering"""
    query = db.query(Product)
    
    if category:
        query = query.filter(Product.category == category)
    
    if search:
        query = query.filter(
            Product.name.contains(search) | Product.description.contains(search)
        )
    
    products = query.all()
    
    return [
        ProductResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            price=p.price,
            stock_quantity=p.stock_quantity,
            category=p.category,
            created_at=p.created_at,
            updated_at=p.updated_at
        )
        for p in products
    ]

@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get a specific product"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return ProductResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        price=product.price,
        stock_quantity=product.stock_quantity,
        category=product.category,
        created_at=product.created_at,
        updated_at=product.updated_at
    )

@router.post("/products", response_model=ProductResponse)
async def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """Create a new product"""
    db_product = Product(
        name=product.name,
        description=product.description,
        price=product.price,
        stock_quantity=product.stock_quantity,
        category=product.category
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    
    return ProductResponse(
        id=db_product.id,
        name=db_product.name,
        description=db_product.description,
        price=db_product.price,
        stock_quantity=db_product.stock_quantity,
        category=db_product.category,
        created_at=db_product.created_at,
        updated_at=db_product.updated_at
    )

@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int, 
    product_update: ProductUpdate, 
    db: Session = Depends(get_db)
):
    """Update a product"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = product_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    
    db.commit()
    db.refresh(product)
    
    return ProductResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        price=product.price,
        stock_quantity=product.stock_quantity,
        category=product.category,
        created_at=product.created_at,
        updated_at=product.updated_at
    )

@router.delete("/products/{product_id}")
async def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Delete a product"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    db.delete(product)
    db.commit()
    
    return {"message": "Product deleted successfully"}

@router.post("/products/seed")
async def seed_products(db: Session = Depends(get_db)):
    """Seed the database with sample products"""
    sample_products = [
        {
            "name": "Organic Apples",
            "description": "Fresh organic apples from local farms",
            "price": 3.99,
            "stock_quantity": 50,
            "category": "Fruits"
        },
        {
            "name": "Whole Milk",
            "description": "Fresh whole milk, 1 gallon",
            "price": 4.49,
            "stock_quantity": 30,
            "category": "Dairy"
        },
        {
            "name": "Whole Wheat Bread",
            "description": "Fresh baked whole wheat bread",
            "price": 2.99,
            "stock_quantity": 25,
            "category": "Bakery"
        },
        {
            "name": "Chicken Breast",
            "description": "Fresh chicken breast, 1 lb",
            "price": 8.99,
            "stock_quantity": 20,
            "category": "Meat"
        },
        {
            "name": "Spinach",
            "description": "Fresh organic spinach, 1 bunch",
            "price": 2.49,
            "stock_quantity": 40,
            "category": "Vegetables"
        }
    ]
    
    for product_data in sample_products:
        existing = db.query(Product).filter(Product.name == product_data["name"]).first()
        if not existing:
            product = Product(**product_data)
            db.add(product)
    
    db.commit()
    
    return {"message": "Sample products added successfully"}
