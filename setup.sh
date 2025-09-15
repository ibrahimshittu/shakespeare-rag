#!/bin/bash

echo "🎭 Shakespeare RAG System Setup"
echo "================================"

# Check for required tools
check_command() {
    if ! command -v $1 &> /dev/null; then
        echo "❌ $1 is not installed. Please install it first."
        exit 1
    fi
    echo "✅ $1 is installed"
}

echo "Checking prerequisites..."
check_command python3
check_command node
check_command npm

# Check for .env file
if [ ! -f ".env" ]; then
    echo ""
    echo "⚠️  No .env file found. Creating from template..."
    echo "OPENAI_API_KEY=your_openai_api_key_here" > .env
    echo "📝 Please edit .env and add your OpenAI API key"
    echo ""
    read -p "Press enter after adding your API key to continue..."
fi

# Setup backend
echo ""
echo "Setting up backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate and install dependencies
source venv/bin/activate
pip install -q -r requirements.txt
echo "✅ Backend dependencies installed"

# Check if data needs to be scraped
if [ ! -f "data/raw/shakespeare_complete.json" ]; then
    echo ""
    echo "📚 Scraping Shakespeare data from MIT..."
    cd scripts
    python scrape_shakespeare.py
    
    echo ""
    echo "🔄 Ingesting data into vector store..."
    echo "This may take 10-15 minutes..."
    python ingest_data.py
    cd ..
else
    echo "✅ Shakespeare data already exists"
fi

cd ..

# Setup frontend
echo ""
echo "Setting up frontend..."
cd frontend

# Install dependencies
npm install
echo "✅ Frontend dependencies installed"

cd ..

echo ""
echo "================================"
echo "✅ Setup complete!"
echo ""
echo "To start the application:"
echo ""
echo "1. In one terminal, start the backend:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   uvicorn app.main:app --reload"
echo ""
echo "2. In another terminal, start the frontend:"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "3. Open http://localhost:3000 in your browser"
echo ""
echo "Enjoy exploring Shakespeare with AI! 🎭"