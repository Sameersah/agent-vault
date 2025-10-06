# Agentic Shopping Platform

A sophisticated multi-agent e-commerce platform that leverages AI agents for intelligent shopping assistance, payment processing, and user management with role-based access control.

## 🎯 Goal

To create an intelligent shopping platform where AI agents work together to provide personalized shopping experiences, handle complex transactions, and manage user interactions through a secure, role-based system.

## 📋 Overview/Summary

The Agentic Shopping Platform is a cutting-edge e-commerce solution that employs multiple specialized AI agents to handle different aspects of the shopping experience:

- **Orchestrator Agent**: Coordinates user interactions and routes requests based on user roles
- **Shopping Agent**: Provides product recommendations and handles browsing
- **Checkout Agent**: Manages payment processing and order completion
- **Analyst Agent**: Performs data analysis and generates reports
- **Admin Agent**: Handles system management and user administration

### Key Features

- 🤖 **Multi-Agent Architecture**: Specialized AI agents for different tasks
- 🔐 **Role-Based Access Control**: User, Analyst, and Admin roles with fine-grained permissions
- 💳 **Secure Payment Processing**: Stripe integration for secure transactions
- 🛒 **Intelligent Shopping**: AI-powered product recommendations and assistance
- 📊 **Analytics Dashboard**: Real-time insights and reporting capabilities
- 🐳 **Dockerized Deployment**: Easy setup and deployment with Docker Compose
- 🔒 **JWT Authentication**: Secure user authentication and session management

## 🛠 Tech Stack

### Backend
- **Python 3.9+**
- **FastAPI**: Modern, fast web framework for building APIs
- **SQLAlchemy**: SQL toolkit and Object-Relational Mapping (ORM)
- **PostgreSQL**: Robust, open-source relational database
- **LangChain**: Framework for developing applications powered by language models
- **OpenAI GPT-3.5-turbo**: Large language model for AI agents
- **Stripe**: Payment processing platform
- **JWT**: JSON Web Tokens for authentication
- **Pydantic**: Data validation using Python type annotations

### Frontend
- **React 18**: Modern JavaScript library for building user interfaces
- **Axios**: Promise-based HTTP client for API communication
- **Stripe Elements**: Secure payment form components
- **CSS3**: Modern styling and responsive design

### Infrastructure
- **Docker & Docker Compose**: Containerization and orchestration
- **PostgreSQL**: Database server
- **Nginx**: Reverse proxy (optional)

### AI/ML
- **OpenAI API**: GPT-3.5-turbo for natural language processing
- **LangChain**: Agent orchestration and prompt management
- **Custom Agent Framework**: Specialized agents for different tasks

## 🚀 Installation & Setup

### Prerequisites

- **Docker** and **Docker Compose** installed
- **Git** for version control
- **Node.js 16+** (for local development)
- **Python 3.9+** (for local development)

### Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone https://github.com/Sameersah/agent-vault.git
   cd agent-vault
   ```

2. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your API keys and configuration
   ```

3. **Start all services**
   ```bash
   docker-compose up --build
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Manual Setup (Development)

1. **Backend Setup**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

2. **Frontend Setup**
   ```bash
   cd src
   npm install
   npm start
   ```

3. **Database Setup**
   ```bash
   # Start PostgreSQL
   docker run -d --name postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:15
   
   # Run migrations
   cd backend
   python -c "from database import engine; from models import Base; Base.metadata.create_all(bind=engine)"
   ```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/agentic_shopping

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here

# Stripe
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key

# JWT
SECRET_KEY=your_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Walmart API (Optional)
WALMART_CONSUMER_ID=your_walmart_consumer_id
WALMART_PRIVATE_KEY=your_walmart_private_key
```

### Agent Configuration

The system uses specialized prompts for each agent:

- **Orchestrator Agent**: Role-adaptive assistant for shopping, analysis, and admin tasks
- **Checkout Agent**: Payment processing assistant for Stripe transactions
- **Shopping Agent**: Product recommendation and browsing assistance
- **Analyst Agent**: Data analysis and reporting capabilities
- **Admin Agent**: System management and user administration

## 📖 Usage

### User Roles

1. **User**: Standard shopping experience with product browsing and purchasing
2. **Analyst**: Access to data analysis tools and reporting features
3. **Admin**: Full system management capabilities

### Key Features

#### Shopping Experience
- Browse products with AI-powered recommendations
- Add items to cart with intelligent quantity suggestions
- Secure checkout with Stripe payment processing
- Order tracking and history

#### Analytics Dashboard
- Real-time sales analytics
- User behavior insights
- Product performance metrics
- Custom report generation

#### Admin Panel
- User management and role assignment
- System configuration
- Permission management
- Agent monitoring and logs

### API Endpoints

- `POST /api/auth/login` - User authentication
- `POST /api/chat/message` - Send messages to AI agents
- `GET /api/products` - Retrieve product catalog
- `POST /api/checkout` - Process payments
- `GET /api/analytics` - Access analytics data

## 🤝 Contributing

We welcome contributions to the Agentic Shopping Platform! Here's how you can help:

### Development Setup

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes**
4. **Run tests**
   ```bash
   # Backend tests
   cd backend
   python -m pytest
   
   # Frontend tests
   cd src
   npm test
   ```
5. **Commit your changes**
   ```bash
   git commit -m "Add your feature description"
   ```
6. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```
7. **Create a Pull Request**

### Contribution Guidelines

- Follow the existing code style and conventions
- Add tests for new features
- Update documentation as needed
- Ensure all tests pass before submitting
- Use descriptive commit messages

### Areas for Contribution

- **New AI Agents**: Add specialized agents for specific tasks
- **Enhanced Analytics**: Improve reporting and insights
- **UI/UX Improvements**: Better user experience
- **Security Enhancements**: Additional security measures
- **Performance Optimization**: Speed and efficiency improvements
- **Documentation**: Better guides and examples

## 🚀 Next Steps

### Short-term Goals (Next 3 months)

1. **Enhanced Agent Capabilities**
   - Implement more specialized agents (inventory, customer service)
   - Add agent-to-agent communication protocols
   - Improve agent decision-making algorithms

2. **Advanced Analytics**
   - Real-time dashboard improvements
   - Predictive analytics for inventory management
   - Customer behavior analysis

3. **Mobile Application**
   - React Native mobile app
   - Push notifications for order updates
   - Mobile-optimized shopping experience

### Medium-term Goals (3-6 months)

1. **AI Model Improvements**
   - Fine-tuned models for specific use cases
   - Multi-language support
   - Voice interaction capabilities

2. **Enterprise Features**
   - Multi-tenant architecture
   - Advanced role management
   - Enterprise SSO integration

3. **Performance Optimization**
   - Caching strategies
   - Database optimization
   - Load balancing

### Long-term Vision (6+ months)

1. **Advanced AI Integration**
   - Computer vision for product recognition
   - Natural language understanding improvements
   - Predictive shopping assistance

2. **Ecosystem Expansion**
   - Third-party integrations
   - Marketplace for custom agents
   - API for external developers

3. **Global Scale**
   - Multi-region deployment
   - International payment methods
   - Localization support

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for providing the GPT-3.5-turbo API
- Stripe for payment processing capabilities
- LangChain for agent orchestration framework
- FastAPI for the excellent web framework
- React team for the powerful frontend library

## 📞 Support

For support, email support@agentic-shopping.com or join our community discussions.

---

**Built with ❤️ by the Agentic Shopping Team**