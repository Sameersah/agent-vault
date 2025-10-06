import json
from typing import List, Dict, Any
from database import get_db
from models import Product
from sqlalchemy.orm import Session

class MockShoppingAgent:
    def __init__(self):
        self.name = "Mock Shopping Agent"
    
    def process(self, message: str, user_id: str, session_id: str, db: Session) -> Dict[str, Any]:
        """Process a shopping message and return response"""
        message_lower = message.lower()
        
        # Check if user wants to buy shoes
        if any(word in message_lower for word in ['shoes', 'shoe', 'sneakers', 'sneaker', 'footwear']):
            # Get all shoes from database
            shoes = db.query(Product).filter(Product.category == 'shoes').all()
            
            if shoes:
                products = [
                    {
                        "id": shoe.id,
                        "name": shoe.name,
                        "description": shoe.description,
                        "price": float(shoe.price),
                        "stock_quantity": shoe.stock_quantity,
                        "category": shoe.category
                    }
                    for shoe in shoes
                ]
                
                response = f"I found {len(products)} pairs of shoes available! Here are your options:\n\n"
                for i, product in enumerate(products[:5], 1):  # Show first 5
                    response += f"{i}. {product['name']} - ${product['price']} (Stock: {product['stock_quantity']})\n"
                    response += f"   {product['description']}\n\n"
                
                response += "Which pair would you like to buy? Just let me know the name or number!"
                
                return {
                    "response": response,
                    "session_id": session_id,
                    "products": products,
                    "order_details": {}
                }
            else:
                return {
                    "response": "I'm sorry, but we don't have any shoes in stock right now. Please check back later!",
                    "session_id": session_id,
                    "products": [],
                    "order_details": {}
                }
        
        # Check if user is confirming a purchase
        elif any(word in message_lower for word in ['yes', 'buy', 'purchase', 'confirm', 'order']):
            # Look for specific shoe names in the message
            shoe_names = [
                'nike air max', 'adidas ultraboost', 'converse chuck', 'vans old skool',
                'jordan', 'new balance', 'puma suede', 'reebok classic'
            ]
            
            selected_shoe = None
            for shoe_name in shoe_names:
                if shoe_name in message_lower:
                    # Find the exact product
                    shoe = db.query(Product).filter(
                        Product.name.ilike(f'%{shoe_name}%')
                    ).first()
                    if shoe:
                        selected_shoe = shoe
                        break
            
            if selected_shoe:
                total_amount = float(selected_shoe.price)
                
                response = f"Great choice! I've added {selected_shoe.name} to your order.\n\n"
                response += f"Order Summary:\n"
                response += f"- {selected_shoe.name}: ${selected_shoe.price}\n"
                response += f"- Total: ${total_amount}\n\n"
                response += "To complete your purchase, I'll now transfer you to our checkout agent who will handle the payment process."
                
                order_details = {
                    "total_amount": total_amount,
                    "items": [{
                        "name": selected_shoe.name,
                        "price": float(selected_shoe.price),
                        "quantity": 1
                    }]
                }
                
                return {
                    "response": response,
                    "session_id": session_id,
                    "products": [],
                    "order_details": order_details
                }
            else:
                return {
                    "response": "I'm not sure which shoes you'd like to buy. Could you please specify the exact name or number from the list I showed you?",
                    "session_id": session_id,
                    "products": [],
                    "order_details": {}
                }
        
        # Default response
        else:
            return {
                "response": "Hello! I'm your shopping assistant. I can help you find shoes and other products. What would you like to buy today?",
                "session_id": session_id,
                "products": [],
                "order_details": {}
            }
