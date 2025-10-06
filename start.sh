#!/bin/bash

echo "🚀 Starting Agentic Shopping System with Docker..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp env.example .env
    echo "📝 Please update .env with your API keys before running again."
    echo "   Required: OPENAI_API_KEY, STRIPE_SECRET_KEY, STRIPE_PUBLISHABLE_KEY"
    exit 1
fi

# Start services with Docker Compose
echo "🐳 Starting Docker containers..."
docker-compose up --build

echo "✅ System started!"
echo "🌐 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📊 Admin Console: http://localhost:3000/admin"
