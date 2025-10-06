from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from models import Product, ChatMessage, ChatSession
from .base_agent import BaseAgent
from .checkout_agent import CheckoutAgent
import json
import re

class ShoppingAgent(BaseAgent):
    def __init__(self):
        super().__init__("shopping_agent")
        self.llm = ChatOpenAI(temperature=0.7, model_name="gpt-3.5-turbo")
        self.memory = ConversationBufferMemory()
        self.checkout_agent = CheckoutAgent()
        
        # Shopping conversation template
        self.shopping_template = """
        You are a helpful shopping assistant. You can help users:
        1. Browse products in our catalog
        2. Check product availability and prices
        3. Add items to cart
        4. Process orders and hand off to checkout
        
        Current conversation:
        {chat_history}
        
        User: {user_input}
        
        Available products: {available_products}
        
        Shopping Assistant:"""
        
        self.shopping_prompt = PromptTemplate(
            input_variables=["chat_history", "user_input", "available_products"],
            template=self.shopping_template
        )
        
        self.shopping_chain = LLMChain(
            llm=self.llm,
            prompt=self.shopping_prompt,
            verbose=True
        )
    
    def search_products(self, query: str, db: Session) -> List[Dict]:
        """Search products in catalog"""
        if not self.check_permission("catalog_read", db) or not self.check_permission("database_read", db):
            return []
        
        products = db.query(Product).filter(
            Product.name.contains(query) | Product.description.contains(query)
        ).all()
        
        return [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "stock_quantity": p.stock_quantity,
                "category": p.category
            }
            for p in products
        ]
    
    def check_availability(self, product_id: int, quantity: int, db: Session) -> Dict[str, Any]:
        """Check if product is available in requested quantity"""
        if not self.check_permission("catalog_read", db) or not self.check_permission("database_read", db):
            return {"available": False, "reason": "Permission denied"}
        
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return {"available": False, "reason": "Product not found"}
        
        if product.stock_quantity < quantity:
            return {
                "available": False, 
                "reason": f"Only {product.stock_quantity} items available",
                "available_quantity": product.stock_quantity
            }
        
        return {"available": True, "product": product}
    
    def process(self, message: str, user_id: str, session_id: str, db: Session) -> Dict[str, Any]:
        """Process shopping conversation"""
        try:
            # Log the incoming message
            self.log_action("message_received", f"User: {message}", user_id, True, db)
            
            # Search for products if user is looking for something
            products = []
            if any(word in message.lower() for word in ["find", "search", "look for", "show me", "browse"]):
                # Extract search terms
                search_terms = self.extract_search_terms(message)
                if search_terms:
                    products = self.search_products(search_terms, db)
            
            # Get available products for context
            available_products = self.get_available_products(db)
            
            # Generate response using LLM
            chain_result = self.shopping_chain.invoke({
                "chat_history": self.memory.chat_memory.messages,
                "user_input": message,
                "available_products": json.dumps(available_products[:10])  # Limit to 10 products
            })
            
            # Extract text from chain result
            if isinstance(chain_result, dict) and 'text' in chain_result:
                response = chain_result['text']
            else:
                response = str(chain_result)
            
            # Check if user wants to buy something
            if self.is_purchase_intent(message):
                # Extract product and quantity from message
                purchase_info = self.extract_purchase_info(message, available_products)
                if purchase_info:
                    # Check availability
                    availability = self.check_availability(
                        purchase_info["product_id"], 
                        purchase_info["quantity"], 
                        db
                    )
                    
                    if availability["available"]:
                        # Override LLM response with clear purchase confirmation
                        response = f"I found {purchase_info['quantity']} {purchase_info['product_name']} available for ${purchase_info['total_price']:.2f}. Would you like to proceed to checkout?"
                        # Store cart info in session for checkout
                        self.store_cart_info(session_id, purchase_info, db)
                    else:
                        # Override LLM response with clear availability message
                        response = f"Sorry, {availability['reason']}. Please choose a different quantity or product."
            
            # Check if user confirms purchase and wants to checkout
            if self.is_checkout_confirmation(message):
                # Check if shopping agent has permission to call other agents
                if not self.check_permission("agent_call", db):
                    response = "I'm sorry, I don't have permission to process checkout requests. Please contact support."
                else:
                    # Directly call checkout agent
                    checkout_response = self.checkout_agent.process(
                        message, user_id, session_id, db
                    )
                    if checkout_response.get("response"):
                        response = checkout_response["response"]
            
            # Save conversation to database
            self.save_message(session_id, message, "user", db)
            self.save_message(session_id, response, "shopping_agent", db)
            
            # Log the response
            self.log_action("response_generated", f"Assistant: {response}", user_id, True, db)
            
            return {
                "response": response,
                "products": products,
                "session_id": session_id
            }
            
        except Exception as e:
            error_msg = f"Error processing shopping request: {str(e)}"
            self.log_action("error", error_msg, user_id, False, db)
            return {
                "response": "I'm sorry, I encountered an error. Please try again.",
                "error": error_msg,
                "session_id": session_id
            }
    
    def extract_search_terms(self, message: str) -> str:
        """Extract search terms from user message"""
        # Simple extraction - look for words after "find", "search", etc.
        patterns = [
            r"find\s+(.+)",
            r"search\s+for\s+(.+)",
            r"look\s+for\s+(.+)",
            r"show\s+me\s+(.+)",
            r"browse\s+(.+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message.lower())
            if match:
                return match.group(1).strip()
        
        return ""
    
    def is_purchase_intent(self, message: str) -> bool:
        """Check if user wants to buy something"""
        purchase_keywords = ["buy", "purchase", "order", "get", "take", "add to cart"]
        return any(keyword in message.lower() for keyword in purchase_keywords)
    
    def is_checkout_confirmation(self, message: str) -> bool:
        """Check if user wants to proceed to checkout"""
        checkout_keywords = ["yes", "proceed", "checkout", "pay", "confirm", "continue", "buy now"]
        return any(keyword in message.lower() for keyword in checkout_keywords)
    
    def extract_purchase_info(self, message: str, available_products: List[Dict]) -> Dict:
        """Extract product and quantity from purchase message"""
        import re
        
        # Look for explicit quantity patterns first
        quantity = 1
        quantity_patterns = [
            r'(\d+)\s+(?:pairs?|items?|units?)',
            r'(?:buy|get|order)\s+(\d+)',
            r'(\d+)\s+(?:of|for)',
        ]
        
        for pattern in quantity_patterns:
            match = re.search(pattern, message.lower())
            if match:
                quantity = int(match.group(1))
                break
        
        # If no explicit quantity found, look for standalone numbers that are likely quantities
        if quantity == 1:
            # Find standalone numbers that are reasonable quantities (1-10)
            numbers = re.findall(r'\b(\d+)\b', message)
            for num_str in numbers:
                num = int(num_str)
                if 1 <= num <= 10:  # Reasonable quantity range
                    quantity = num
                    break
        
        # Look for product name (exclude numbers that are part of product names)
        for product in available_products:
            product_name_lower = product["name"].lower()
            # Check if the product name appears in the message (excluding quantity numbers)
            message_words = message.lower().split()
            product_words = product_name_lower.split()
            
            # Count how many product words appear in the message
            matches = sum(1 for word in product_words if word in message_words)
            # If more than half the product words match, it's likely the right product
            if matches >= len(product_words) // 2:
                return {
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "quantity": quantity,
                    "price": product["price"],
                    "total_price": product["price"] * quantity
                }
        
        return None
    
    def get_available_products(self, db: Session) -> List[Dict]:
        """Get all available products"""
        if not self.check_permission("database_read", db):
            return []
        products = db.query(Product).filter(Product.stock_quantity > 0).all()
        return [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "stock_quantity": p.stock_quantity,
                "category": p.category
            }
            for p in products
        ]
    
    def store_cart_info(self, session_id: str, purchase_info: Dict, db: Session):
        """Store cart information for checkout"""
        # In a real implementation, you'd store this in a cart table
        # For now, we'll store it in the session
        pass
    
    def save_message(self, session_id: str, message: str, sender: str, db: Session):
        """Save chat message to database"""
        if not self.check_permission("database_write", db):
            return
        chat_message = ChatMessage(
            session_id=session_id,
            message=message,
            sender=sender
        )
        db.add(chat_message)
        db.commit()
