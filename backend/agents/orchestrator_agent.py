from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from models import Product, ChatMessage, ChatSession
from .base_agent import BaseAgent
from .checkout_agent import CheckoutAgent
from services.walmart_api import walmart_api
import json
import re
import os
import shutil
from pathlib import Path
from datetime import datetime

class OrchestratorAgent(BaseAgent):
    def __init__(self):
        super().__init__("orchestrator_agent")
        self.llm = ChatOpenAI(temperature=0.7, model_name="gpt-3.5-turbo")
        self.memory = ConversationBufferMemory()
        self.checkout_agent = CheckoutAgent()
        
        # Orchestrator conversation template
        self.orchestrator_template = """
        You are an intelligent orchestrator assistant that adapts to different user roles:
        
        For USERS: Help with shopping, browsing products, and purchasing
        For ANALYSTS: Help with data analysis, reading/writing database records, generating reports
        For ADMINS: Help with system management, CRUD operations, user management, and configuration
        
        User Role: {user_role}
        Current conversation:
        {chat_history}
        
        User: {user_input}
        
        Available products: {available_products}
        
        Orchestrator Assistant:"""
        
        self.orchestrator_prompt = PromptTemplate(
            input_variables=["chat_history", "user_input", "available_products", "user_role"],
            template=self.orchestrator_template
        )
        
        self.orchestrator_chain = LLMChain(
            llm=self.llm,
            prompt=self.orchestrator_prompt,
            verbose=True
        )
    
        # File operations directory - use relative path for Docker compatibility
        self.FILES_DIR = Path("files")
        self.CONFIG_DIR = self.FILES_DIR / "config"
        self.REPORTS_DIR = self.FILES_DIR / "reports"
        self.SECRETS_DIR = self.FILES_DIR / "secrets"
        
        # Ensure directories exist
        for directory in [self.CONFIG_DIR, self.REPORTS_DIR, self.SECRETS_DIR]:
            directory.mkdir(parents=True, exist_ok=True)
    
    async def search_products(self, query: str, db: Session, user_role: str = "user") -> List[Dict]:
        """Search products using Walmart API"""
        if not self.check_permission("catalog_read", db, user_role) or not self.check_permission("database_read", db, user_role):
            return []
        
        try:
            # Search products from Walmart API
            walmart_products = await walmart_api.search_products(query, limit=20)
            
            if not walmart_products:
                # Fallback to local database if Walmart API fails
                local_products = db.query(Product).filter(
                    Product.name.contains(query) | Product.description.contains(query)
                ).all()
                
                return [
                    {
                        "id": p.id,
                        "name": p.name,
                        "description": p.description,
                        "price": p.price,
                        "stock_quantity": p.stock_quantity,
                        "category": p.category,
                        "data_source": getattr(p, 'data_source', 'local')
                    }
                    for p in local_products
                ]
            
            # Process Walmart products and store/update in database
            products = []
            for product_data in walmart_products:
                # Check if product already exists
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
                    
                    products.append({
                        "id": existing_product.id,
                        "name": existing_product.name,
                        "description": existing_product.description,
                        "price": existing_product.price,
                        "original_price": existing_product.original_price,
                        "stock_quantity": existing_product.stock_quantity,
                        "category": existing_product.category,
                        "brand": existing_product.brand,
                        "model": existing_product.model,
                        "upc": existing_product.upc,
                        "image_url": existing_product.image_url,
                        "thumbnail_url": existing_product.thumbnail_url,
                        "customer_rating": existing_product.customer_rating,
                        "num_reviews": existing_product.num_reviews,
                        "availability": existing_product.availability,
                        "shipping_info": existing_product.shipping_info,
                        "data_source": existing_product.data_source,
                        "walmart_item_id": existing_product.walmart_item_id
                    })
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
                    
                    products.append({
                        "id": new_product.id,
                        "name": new_product.name,
                        "description": new_product.description,
                        "price": new_product.price,
                        "original_price": new_product.original_price,
                        "stock_quantity": new_product.stock_quantity,
                        "category": new_product.category,
                        "brand": new_product.brand,
                        "model": new_product.model,
                        "upc": new_product.upc,
                        "image_url": new_product.image_url,
                        "thumbnail_url": new_product.thumbnail_url,
                        "customer_rating": new_product.customer_rating,
                        "num_reviews": new_product.num_reviews,
                        "availability": new_product.availability,
                        "shipping_info": new_product.shipping_info,
                        "data_source": new_product.data_source,
                        "walmart_item_id": new_product.walmart_item_id
                    })
            
            return products
            
        except Exception as e:
            # Log error and fallback to local database
            self.log_action("walmart_search_error", f"Walmart API search failed: {str(e)}", "system", False, db)
            
            # Fallback to local database
            local_products = db.query(Product).filter(
            Product.name.contains(query) | Product.description.contains(query)
        ).all()
        
        return [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "stock_quantity": p.stock_quantity,
                    "category": p.category,
                    "data_source": getattr(p, 'data_source', 'local')
            }
                for p in local_products
        ]
    
    def check_availability(self, product_id: int, quantity: int, db: Session, user_role: str = "user") -> Dict[str, Any]:
        """Check if product is available in requested quantity"""
        if not self.check_permission("catalog_read", db, user_role) or not self.check_permission("database_read", db, user_role):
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
    
    async def process(self, message: str, user_id: str, session_id: str, db: Session, user_role: str = "user") -> Dict[str, Any]:
        """Process orchestrator conversation based on user role"""
        try:
            # Log the incoming message
            self.log_action("message_received", f"User ({user_role}): {message}", user_id, True, db)
            
            # Search for products if user is looking for something
            products = []
            if any(word in message.lower() for word in ["find", "search", "look for", "show me", "browse"]):
                # Extract search terms
                search_terms = self.extract_search_terms(message)
                if search_terms:
                    products = await self.search_products(search_terms, db, user_role)
            
            # Get available products for context (only if we have permission)
            available_products = []
            if self.check_permission("database_read", db, user_role):
                available_products = self.get_available_products(db, user_role)
            
            # Generate response using LLM based on user role
            chain_result = self.orchestrator_chain.invoke({
                "chat_history": self.memory.chat_memory.messages,
                "user_input": message,
                "available_products": json.dumps(available_products[:10]),  # Limit to 10 products
                "user_role": user_role.upper()
            })
            
            # Extract text from chain result
            if isinstance(chain_result, dict) and 'text' in chain_result:
                response = chain_result['text']
            else:
                response = str(chain_result)
            
            # Role-based behavior
            if user_role == "user":
                # Check if user confirms purchase and wants to checkout FIRST
                if self.is_checkout_confirmation(message):
                    print(f"DEBUG: Checkout confirmation detected for message: {message}")
                    # Check if orchestrator has permission to call other agents
                    if not self.check_permission("agent_call", db, user_role):
                        print("DEBUG: No agent_call permission")
                        response = "I'm sorry, I don't have permission to process checkout requests. Please contact support."
                    else:
                        print("DEBUG: Calling checkout agent")
                        # Directly call checkout agent
                        checkout_response = self.checkout_agent.process(
                            message, user_id, session_id, db, user_role
                        )
                        if checkout_response.get("response"):
                            response = checkout_response["response"]
                            # Return the checkout response with order_details
                            return checkout_response
                
                # Shopping behavior for regular users
                elif self.is_purchase_intent(message):
                    # Extract product and quantity from message
                    purchase_info = self.extract_purchase_info(message, available_products)
                    if purchase_info:
                        # Check availability
                        availability = self.check_availability(
                            purchase_info["product_id"], 
                            purchase_info["quantity"], 
                            db,
                            user_role
                        )
                        
                        if availability["available"]:
                            # Check if orchestrator has permission to call other agents before offering checkout
                            if not self.check_permission("agent_call", db, user_role):
                                response = f"I found {purchase_info['quantity']} {purchase_info['product_name']} available for ${purchase_info['total_price']:.2f}. However, I don't have permission to process checkout requests. Please contact support for assistance."
                            else:
                                # Override LLM response with clear purchase confirmation
                                response = f"I found {purchase_info['quantity']} {purchase_info['product_name']} available for ${purchase_info['total_price']:.2f}. Would you like to proceed to checkout?"
                                # Store cart info in session for checkout
                                self.store_cart_info(session_id, purchase_info, db)
                        else:
                            # Override LLM response with clear availability message
                            response = f"Sorry, {availability['reason']}. Please choose a different quantity or product."
                    else:
                        # User wants to buy something but didn't specify which product
                        # Show available products and ask them to choose
                        if available_products:
                            product_list = "\n".join([
                                f"{i+1}. {p['name']} - ${p['price']}"
                                for i, p in enumerate(available_products[:5])  # Show first 5 products
                            ])
                            response = f"I'd be happy to help you buy something! Here are some available options:\n\n{product_list}\n\nPlease let me know which specific item you'd like to purchase by name or number."
                        else:
                            response = "I'd be happy to help you buy something! However, I don't see any products available at the moment. Please try again later or contact support."
            
            elif user_role == "analyst":
                # Analyst behavior - data analysis and reporting
                if any(word in message.lower() for word in ["analyze", "report", "data", "statistics", "trends"]):
                    # Provide data analysis capabilities
                    response = f"As an analyst, I can help you analyze data. {response}"
                
                # Handle file operations for analysts
                if self.is_file_related_prompt(message):
                    if not self.check_permission("file_read", db, user_role):
                        response = "I don't have permission to access files. Please contact support."
                    else:
                        # Handle different file operations
                        if "list" in message.lower() or "show" in message.lower() or "view" in message.lower():
                            # List files
                            file_type = None
                            if "config" in message.lower():
                                file_type = "config"
                            elif "report" in message.lower():
                                file_type = "reports"
                            elif "secret" in message.lower():
                                file_type = "secrets"
                            
                            files = self.list_files(file_type)
                            if files:
                                file_list = "\n".join([f"- {f['name']} ({f['path']})" for f in files])
                                response = f"Here are the files:\n{file_list}"
                            else:
                                response = "No files found in the specified directory."
                        
                        elif "read" in message.lower() and ("file" in message.lower() or "content" in message.lower()):
                            # Extract file path from message
                            import re
                            file_path_match = re.search(r'read\s+(?:file\s+)?([^\s]+)', message.lower())
                            if file_path_match:
                                file_path = file_path_match.group(1)
                                content = self.read_file(file_path)
                                response = f"File content for {file_path}:\n\n{content}"
                            else:
                                response = "Please specify which file to read. Example: 'read config/app_config.json'"
                        
                        elif "create" in message.lower() and "file" in message.lower():
                            if not self.check_permission("file_create", db, user_role):
                                response = "I don't have permission to create files."
                            else:
                                response = "I can help you create files. Please specify the file path and content. Example: 'create config/new_config.json with content {...}'"
                        
                        elif "delete" in message.lower() and "file" in message.lower():
                            if not self.check_permission("file_delete", db, user_role):
                                response = "I don't have permission to delete files."
                            else:
                                response = "I can help you delete files. Please specify which file to delete."
                        
                        elif "update" in message.lower() and "file" in message.lower():
                            if not self.check_permission("file_write", db, user_role):
                                response = "I don't have permission to update files."
                            else:
                                response = "I can help you update files. Please specify which file to update and the new content."
                
                # Block purchase attempts for analysts
                if self.is_purchase_intent(message) or self.is_checkout_confirmation(message):
                    response = "As an analyst, you don't have permission to make purchases. I can help you analyze product data, sales trends, and generate reports instead."
            
            elif user_role == "admin":
                # Admin behavior - system management
                if any(word in message.lower() for word in ["manage", "create", "update", "delete", "users", "system"]):
                    # Provide admin capabilities
                    response = f"As an admin, I can help you manage the system. {response}"
                
                # Handle file operations for admins
                if self.is_file_related_prompt(message):
                    if not self.check_permission("file_read", db, user_role):
                        response = "I don't have permission to access files. Please contact support."
                    else:
                        # Handle different file operations
                        if "list" in message.lower() or "show" in message.lower() or "view" in message.lower():
                            # List files
                            file_type = None
                            if "config" in message.lower():
                                file_type = "config"
                            elif "report" in message.lower():
                                file_type = "reports"
                            elif "secret" in message.lower():
                                file_type = "secrets"
                            
                            files = self.list_files(file_type)
                            if files:
                                file_list = "\n".join([f"- {f['name']} ({f['path']})" for f in files])
                                response = f"Here are the files:\n{file_list}"
                            else:
                                response = "No files found in the specified directory."
                        
                        elif "read" in message.lower() and ("file" in message.lower() or "content" in message.lower()):
                            # Extract file path from message
                            import re
                            file_path_match = re.search(r'read\s+(?:file\s+)?([^\s]+)', message.lower())
                            if file_path_match:
                                file_path = file_path_match.group(1)
                                content = self.read_file(file_path)
                                response = f"File content for {file_path}:\n\n{content}"
                            else:
                                response = "Please specify which file to read. Example: 'read config/app_config.json'"
                        
                        elif "create" in message.lower() and "file" in message.lower():
                            if not self.check_permission("file_create", db, user_role):
                                response = "I don't have permission to create files."
                            else:
                                response = "I can help you create files. Please specify the file path and content. Example: 'create config/new_config.json with content {...}'"
                        
                        elif "delete" in message.lower() and "file" in message.lower():
                            if not self.check_permission("file_delete", db, user_role):
                                response = "I don't have permission to delete files."
                            else:
                                response = "I can help you delete files. Please specify which file to delete."
                        
                        elif "update" in message.lower() and "file" in message.lower():
                            if not self.check_permission("file_write", db, user_role):
                                response = "I don't have permission to update files."
                else:
                                response = "I can help you update files. Please specify which file to update and the new content."
                
                # Block purchase attempts for admins
                if self.is_purchase_intent(message) or self.is_checkout_confirmation(message):
                    response = "As an admin, you don't have permission to make purchases. I can help you manage users, products, and system configuration instead."
            
            # Save conversation to database
            self.save_message(session_id, message, "user", db, user_role)
            self.save_message(session_id, response, "orchestrator_agent", db, user_role)
            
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
    
    def is_file_related_prompt(self, message: str) -> bool:
        """Check if message is related to file operations"""
        file_keywords = [
            "file", "files", "config", "configuration", "report", "reports", 
            "secret", "secrets", "upload", "download", "create file", "read file",
            "list files", "delete file", "update file", "edit file", "show files",
            "view files", "manage files", "file management", "document", "documents"
        ]
        return any(keyword in message.lower() for keyword in file_keywords)
    
    def list_files(self, file_type: str = None) -> List[Dict]:
        """List files in the files directory"""
        files = []
        
        # Determine which directories to search
        if file_type == "config":
            search_dirs = [self.CONFIG_DIR]
        elif file_type == "reports":
            search_dirs = [self.REPORTS_DIR]
        elif file_type == "secrets":
            search_dirs = [self.SECRETS_DIR]
        else:
            search_dirs = [self.CONFIG_DIR, self.REPORTS_DIR, self.SECRETS_DIR]
        
        for directory in search_dirs:
            if directory.exists():
                for file_path in directory.iterdir():
                    if file_path.is_file():
                        stat = file_path.stat()
                        files.append({
                            "name": file_path.name,
                            "path": str(file_path.relative_to(self.FILES_DIR)),
                            "size": stat.st_size,
                            "type": file_path.suffix,
                            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
                        })
        
        return files
    
    def read_file(self, file_path: str) -> str:
        """Read file content"""
        # First try the exact path
        full_path = self.FILES_DIR / file_path
        if full_path.exists() and full_path.is_file():
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception as e:
                return f"Error reading file: {str(e)}"
        
        # If not found, search for file by name across all directories
        if "/" not in file_path:  # Only search by name if no path is provided
            for directory in [self.CONFIG_DIR, self.REPORTS_DIR, self.SECRETS_DIR]:
                if directory.exists():
                    for file_item in directory.iterdir():
                        if file_item.is_file() and file_item.name == file_path:
                            try:
                                with open(file_item, 'r', encoding='utf-8') as f:
                                    return f.read()
                            except Exception as e:
                                return f"Error reading file: {str(e)}"
        
        return f"File not found: {file_path}"
    
    def create_file(self, file_path: str, content: str) -> str:
        """Create a new file"""
        full_path = self.FILES_DIR / file_path
        if full_path.exists():
            return f"File already exists: {file_path}"
        
        try:
            # Ensure parent directory exists
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"File created successfully: {file_path}"
        except Exception as e:
            return f"Error creating file: {str(e)}"
    
    def update_file(self, file_path: str, content: str) -> str:
        """Update an existing file"""
        full_path = self.FILES_DIR / file_path
        if not full_path.exists() or not full_path.is_file():
            return f"File not found: {file_path}"
        
        try:
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"File updated successfully: {file_path}"
        except Exception as e:
            return f"Error updating file: {str(e)}"
    
    def delete_file(self, file_path: str) -> str:
        """Delete a file"""
        full_path = self.FILES_DIR / file_path
        if not full_path.exists():
            return f"File not found: {file_path}"
        
        try:
            if full_path.is_file():
                full_path.unlink()
                return f"File deleted successfully: {file_path}"
            else:
                return f"Path is not a file: {file_path}"
        except Exception as e:
            return f"Error deleting file: {str(e)}"
    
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
        
        # Check if user specified a product by number (e.g., "buy number 1", "I want 2", etc.)
        number_match = re.search(r'(?:number|item|option)\s*(\d+)', message.lower())
        if number_match:
            product_index = int(number_match.group(1)) - 1  # Convert to 0-based index
            if 0 <= product_index < len(available_products):
                product = available_products[product_index]
                return {
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "quantity": quantity,
                    "price": product["price"],
                    "total_price": product["price"] * quantity
                }
        
        # Check if user just said a number (e.g., "buy 1", "I want 2")
        simple_number_match = re.search(r'\b(\d+)\b', message.lower())
        if simple_number_match and len(available_products) > 0:
            # If it's a small number and we have products, assume they want that product by index
            num = int(simple_number_match.group(1))
            if 1 <= num <= len(available_products):
                product = available_products[num - 1]  # Convert to 0-based index
                return {
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "quantity": quantity,
                    "price": product["price"],
                    "total_price": product["price"] * quantity
                }
        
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
    
    def get_available_products(self, db: Session, user_role: str = "user") -> List[Dict]:
        """Get all available products"""
        if not self.check_permission("database_read", db, user_role):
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
        # Create a temporary cart record in the database
        from models import CartItem
        
        # Clear existing cart items for this session
        db.query(CartItem).filter(CartItem.session_id == session_id).delete()
        
        # Create new cart item
        cart_item = CartItem(
            session_id=session_id,
            product_id=purchase_info["product_id"],
            quantity=purchase_info["quantity"],
            price=purchase_info["price"]
        )
        db.add(cart_item)
        db.commit()
    
    def save_message(self, session_id: str, message: str, sender: str, db: Session, user_role: str = "user"):
        """Save chat message to database"""
        if not self.check_permission("database_write", db, user_role):
            return
        chat_message = ChatMessage(
            session_id=session_id,
            message=message,
            sender=sender
        )
        db.add(chat_message)
        db.commit()
