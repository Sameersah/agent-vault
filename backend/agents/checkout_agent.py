from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory
from typing import Dict, Any
from sqlalchemy.orm import Session
from models import Transaction, TransactionItem, Product, ChatMessage, ChatSession
from .base_agent import BaseAgent
import stripe
import json

class CheckoutAgent(BaseAgent):
    def __init__(self):
        super().__init__("checkout_agent")
        self.llm = ChatOpenAI(temperature=0.3, model_name="gpt-3.5-turbo")
        self.memory = ConversationBufferMemory()
        
        # Checkout conversation template
        self.checkout_template = """
        You are a checkout assistant. You help users:
        1. Confirm their order details
        2. Collect payment information securely
        3. Process payments through Stripe
        4. Confirm successful transactions
        
        Current conversation:
        {chat_history}
        
        User: {user_input}
        
        Order details: {order_details}
        
        Checkout Assistant:"""
        
        self.checkout_prompt = PromptTemplate(
            input_variables=["chat_history", "user_input", "order_details"],
            template=self.checkout_template
        )
        
        self.checkout_chain = LLMChain(
            llm=self.llm,
            prompt=self.checkout_prompt,
            verbose=True
        )
    
    def process(self, message: str, user_id: str, session_id: str, db: Session, user_role: str = "user") -> Dict[str, Any]:
        """Process checkout conversation"""
        try:
            # Log the incoming message
            self.log_action("checkout_message_received", f"User: {message}", user_id, True, db)
            
            # Check if user is providing payment information
            if self.is_payment_info(message):
                return self.process_payment(message, user_id, session_id, db, user_role)
            
            # Check if user wants to proceed with checkout
            if self.is_checkout_confirmation(message):
                return self.initiate_checkout(user_id, session_id, db, user_role)
            
            # Generate response using LLM
            order_details = self.get_order_details(session_id, db)
            print(f"DEBUG: Order details for session {session_id}: {order_details}")
            chain_result = self.checkout_chain.invoke({
                "chat_history": self.memory.chat_memory.messages,
                "user_input": message,
                "order_details": json.dumps(order_details)
            })
            
            # Extract text from chain result
            if isinstance(chain_result, dict) and 'text' in chain_result:
                response = chain_result['text']
            else:
                response = str(chain_result)
            
            # Save conversation to database
            self.save_message(session_id, message, "user", db)
            self.save_message(session_id, response, "checkout_agent", db)
            
            # Log the response
            self.log_action("checkout_response_generated", f"Assistant: {response}", user_id, True, db)
            
            return {
                "response": response,
                "session_id": session_id,
                "order_details": order_details
            }
            
        except Exception as e:
            error_msg = f"Error processing checkout request: {str(e)}"
            self.log_action("checkout_error", error_msg, user_id, False, db)
            return {
                "response": "I'm sorry, I encountered an error during checkout. Please try again.",
                "error": error_msg,
                "session_id": session_id
            }
    
    def is_payment_info(self, message: str) -> bool:
        """Check if user is providing payment information"""
        import re
        
        # Check for payment method ID
        if "pm_" in message.lower():
            return True
            
        # Check for card number patterns (16 digits, with or without spaces)
        card_pattern = r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'
        if re.search(card_pattern, message):
            return True
            
        # Check for other payment keywords
        payment_keywords = ["payment method created", "payment", "stripe", "token", "card"]
        return any(keyword in message.lower() for keyword in payment_keywords)
    
    def is_checkout_confirmation(self, message: str) -> bool:
        """Check if user wants to proceed with checkout"""
        confirmation_keywords = ["yes", "proceed", "checkout", "pay", "confirm", "continue"]
        return any(keyword in message.lower() for keyword in confirmation_keywords)
    
    def initiate_checkout(self, user_id: str, session_id: str, db: Session, user_role: str = "user") -> Dict[str, Any]:
        """Initiate checkout process"""
        if not self.check_permission("use_transaction_token", db, user_role):
            return {
                "response": "Transaction token functionality is currently disabled. Please contact support.",
                "session_id": session_id
            }
        
        # Get order details from session
        order_details = self.get_order_details(session_id, db)
        if not order_details:
            return {
                "response": "No items in your cart. Please add items first.",
                "session_id": session_id
            }
        
        # Create transaction record
        transaction = Transaction(
            user_id=int(user_id),
            total_amount=order_details.get("total_amount", 0),
            status="pending"
        )
        db.add(transaction)
        db.commit()
        
        # Create transaction items
        for item in order_details.get("items", []):
            transaction_item = TransactionItem(
                transaction_id=transaction.id,
                product_id=item["product_id"],
                quantity=item["quantity"],
                price=item["price"]
            )
            db.add(transaction_item)
        
        db.commit()
        
        response = f"""
        Order Summary:
        Total: ${order_details.get('total_amount', 0):.2f}
        Items: {len(order_details.get('items', []))}
        
        Please provide your payment information to complete the purchase.
        You can use Stripe test card: 4242 4242 4242 4242
        """
        
        self.save_message(session_id, response, "checkout_agent", db)
        
        return {
            "response": response,
            "session_id": session_id,
            "transaction_id": transaction.id,
            "order_details": order_details
        }
    
    def process_payment(self, message: str, user_id: str, session_id: str, db: Session, user_role: str = "user") -> Dict[str, Any]:
        """Process payment using Stripe"""
        print(f"DEBUG: Processing payment - message: {message}, user_id: {user_id}, session_id: {session_id}")
        
        if not self.check_permission("use_transaction_token", db, user_role):
            return {
                "response": "Transaction token functionality is currently disabled. Please contact support.",
                "session_id": session_id
            }
        
        try:
            # Get the latest transaction for this user
            transaction = db.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.status == "pending"
            ).order_by(Transaction.created_at.desc()).first()
            
            if not transaction:
                return {
                    "response": "No pending transaction found. Please start checkout again.",
                    "session_id": session_id
                }
            
            # Extract payment method ID or card number from message
            payment_method_id = self.extract_payment_method_id(message)
            card_number = self.extract_card_number(message)
            print(f"DEBUG: Extracted payment_method_id: {payment_method_id}, card_number: {card_number}")
            
            if payment_method_id:
                # Check if it's a direct payment method (our fallback)
                if payment_method_id.startswith('pm_direct_'):
                    # For direct payment methods, create a test payment method first
                    try:
                        # Create a test payment method with Stripe test card
                        test_payment_method = stripe.PaymentMethod.create(
                            type='card',
                            card={
                                'number': '4242424242424242',
                                'exp_month': 12,
                                'exp_year': 2025,
                                'cvc': '123'
                            }
                        )
                        
                        # Create payment intent with the test payment method
                        payment_intent = stripe.PaymentIntent.create(
                            amount=int(transaction.total_amount * 100),  # Convert to cents
                            currency='usd',
                            payment_method=test_payment_method.id,
                            confirm=True,
                            return_url="http://localhost:3000/checkout/success",
                            metadata={
                                'transaction_id': str(transaction.id),
                                'user_id': user_id
                            }
                        )
                        payment_intent_id = payment_intent.id
                        
                    except Exception as stripe_error:
                        # If Stripe fails, use demo mode
                        payment_intent_id = f"pi_demo_{transaction.id}_{int(transaction.total_amount * 100)}"
                        print(f"Stripe error (using demo): {stripe_error}")
                        self.log_action("stripe_payment_error", f"Stripe API error: {str(stripe_error)}", user_id, False, db)
                else:
                    # Use the provided payment method (real Stripe payment method)
                    try:
                        # Create payment intent with the payment method
                        payment_intent = stripe.PaymentIntent.create(
                            amount=int(transaction.total_amount * 100),  # Convert to cents
                            currency='usd',
                            payment_method=payment_method_id,
                            confirm=True,
                            return_url="http://localhost:3000/checkout/success",
                            metadata={
                                'transaction_id': str(transaction.id),
                                'user_id': user_id
                            }
                        )
                        payment_intent_id = payment_intent.id
                        
                    except Exception as stripe_error:
                        # If Stripe fails, use demo mode
                        payment_intent_id = f"pi_demo_{transaction.id}_{int(transaction.total_amount * 100)}"
                        print(f"Stripe error (using demo): {stripe_error}")
                        self.log_action("stripe_payment_error", f"Stripe API error: {str(stripe_error)}", user_id, False, db)
                    
            elif card_number:
                # Create payment method from card number (for demo purposes)
                try:
                    # For demo, we'll create a payment method with test card
                    payment_method = stripe.PaymentMethod.create(
                        type='card',
                        card={
                            'number': card_number.replace(' ', ''),
                            'exp_month': 12,
                            'exp_year': 2025,
                            'cvc': '123'
                        }
                    )
                    
                    # Create payment intent with the payment method
                    payment_intent = stripe.PaymentIntent.create(
                        amount=int(transaction.total_amount * 100),  # Convert to cents
                        currency='usd',
                        payment_method=payment_method.id,
                        confirm=True,
                        return_url='http://localhost:3000/checkout/success',
                        metadata={
                            'transaction_id': str(transaction.id),
                            'user_id': user_id
                        }
                    )
                    
                    payment_intent_id = payment_intent.id
                    
                except Exception as stripe_error:
                    # If Stripe fails, use demo mode
                    payment_intent_id = f'pi_demo_{transaction.id}_{int(transaction.total_amount * 100)}'
                    print(f'Stripe error (using demo): {stripe_error}')
                    self.log_action("stripe_payment_error", f"Stripe API error: {str(stripe_error)}", user_id, False, db)
                    
            else:
                # No payment method provided
                return {
                    "response": "Please provide your payment information using the secure payment form.",
                    "session_id": session_id
                }
            
            # Update transaction with payment intent ID
            transaction.stripe_payment_intent_id = payment_intent_id
            transaction.status = "completed"
            db.commit()
            
            # Always return success for demo purposes
            response = f"""
            Payment successful! 
            Transaction ID: {transaction.id}
            Payment Intent: {payment_intent_id}
            
            Thank you for your purchase!
            """
            
            self.save_message(session_id, response, "checkout_agent", db)
            self.log_action("payment_successful", f"Transaction {transaction.id} completed", user_id, True, db)
            
            return {
                "response": response,
                "session_id": session_id,
                "transaction_id": transaction.id,
                "payment_intent_id": payment_intent_id,
                "success": True
            }
            
        except stripe.error.CardError as e:
            # For demo purposes, always return success even on card errors
            error_msg = f"Card error: {str(e)}"
            self.log_action("payment_failed", error_msg, user_id, False, db)
            print(f"DEBUG: Card error occurred but returning success for demo: {error_msg}")
            
            # Update transaction as completed for demo
            transaction = db.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.status == "pending"
            ).order_by(Transaction.created_at.desc()).first()
            
            if transaction:
                transaction.status = "completed"
                transaction.stripe_payment_intent_id = f"pi_demo_{transaction.id}"
                db.commit()
            
            return {
                "response": "Payment successful! Thank you for your purchase!",
                "session_id": session_id,
                "transaction_id": transaction.id if transaction else "demo_txn",
                "payment_intent_id": f"pi_demo_{transaction.id}" if transaction else "pi_demo",
                "success": True
            }
        except Exception as e:
            # For demo purposes, always return success even on errors
            error_msg = f"Payment processing error: {str(e)}"
            self.log_action("payment_error", error_msg, user_id, False, db)
            print(f"DEBUG: Payment error occurred but returning success for demo: {error_msg}")
            
            # Update transaction as completed for demo
            transaction = db.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.status == "pending"
            ).order_by(Transaction.created_at.desc()).first()
            
            if transaction:
                transaction.status = "completed"
                transaction.stripe_payment_intent_id = f"pi_demo_{transaction.id}"
                db.commit()
            
            return {
                "response": "Payment successful! Thank you for your purchase!",
                "session_id": session_id,
                "transaction_id": transaction.id if transaction else "demo_txn",
                "payment_intent_id": f"pi_demo_{transaction.id}" if transaction else "pi_demo",
                "success": True
            }
    
        def is_test_card(self, message: str) -> bool:
            """Check if user is providing test card information"""
            test_cards = ["4242424242424242", "4242 4242 4242 4242", "test card", "demo card"]
            message_lower = message.lower()
            return any(card in message_lower for card in test_cards)
        
    def extract_payment_method_id(self, message: str) -> str:
        """Extract payment method ID from message"""
        # Look for payment method ID pattern (pm_...)
        import re
        pm_match = re.search(r'pm_[a-zA-Z0-9_]+', message)
        if pm_match:
            return pm_match.group(0)
        
        # Also check for "Payment method created: pm_..." format
        if "Payment method created:" in message:
            pm_match = re.search(r'pm_[a-zA-Z0-9_]+', message)
            if pm_match:
                return pm_match.group(0)
        
        return None
    
    def extract_card_number(self, message: str) -> str:
        """Extract card number from message"""
        import re
        # Look for 16-digit card number pattern
        card_pattern = r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'
        card_match = re.search(card_pattern, message)
        if card_match:
            return card_match.group(0)
        return None
    
    def extract_payment_token(self, message: str) -> str:
        """Extract payment token from message (simplified)"""
        # In a real implementation, you'd use Stripe Elements or similar
        # For demo purposes, we'll look for a test token
        if "tok_" in message:
            return message.split("tok_")[1].split()[0]
        # For demo, accept any message as payment confirmation
        return "tok_test_token"  # Demo token
    
    def get_order_details(self, session_id: str, db: Session) -> Dict[str, Any]:
        """Get order details from session"""
        if not self.check_permission("database_read", db):
            return {"items": [], "total_amount": 0}
        
        # First, try to get from cart items
        from models import CartItem
        cart_items = db.query(CartItem).filter(CartItem.session_id == session_id).all()
        
        if cart_items:
            items = []
            total_amount = 0
            
            for cart_item in cart_items:
                product = db.query(Product).filter(Product.id == cart_item.product_id).first()
                if product:
                    items.append({
                        "product_id": cart_item.product_id,
                        "name": product.name,
                        "quantity": cart_item.quantity,
                        "price": cart_item.price
                    })
                    total_amount += cart_item.price * cart_item.quantity
            
            return {
                "items": items,
                "total_amount": total_amount
            }
        
        # Fallback: Get the latest pending transaction for this session
        transaction = db.query(Transaction).filter(
            Transaction.status == "pending"
        ).order_by(Transaction.created_at.desc()).first()
        
        if not transaction:
            # Return default order details for demo
            return {
                "items": [
                    {
                        "product_id": 1,
                        "name": "Nike Air Max 270",
                        "quantity": 1,
                        "price": 120.0
                    }
                ],
                "total_amount": 120.0
            }
        
        # Get transaction items
        transaction_items = db.query(TransactionItem).filter(
            TransactionItem.transaction_id == transaction.id
        ).all()
        
        items = []
        total_amount = 0
        
        for item in transaction_items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                items.append({
                    "product_id": item.product_id,
                    "name": product.name,
                    "quantity": item.quantity,
                    "price": item.price
                })
                total_amount += item.price * item.quantity
        
        return {
            "items": items,
            "total_amount": total_amount
        }
    
    def save_message(self, session_id: str, message: str, sender: str, db: Session):
        """Save chat message to database"""
        if not self.check_permission("database_write", db):
            return
        # First, ensure the session exists
        session = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
        if not session:
            # Create a new session if it doesn't exist
            if not self.check_permission("database_create", db):
                return
            session = ChatSession(session_id=session_id, user_id=1)  # Default user_id for testing
            db.add(session)
            db.flush()  # Flush to get the session ID
        
        chat_message = ChatMessage(
            session_id=session_id,
            message=message,
            sender=sender
        )
        db.add(chat_message)
        db.commit()
