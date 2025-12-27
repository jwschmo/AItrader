#!/bin/bash
set -e

# HedgeFundFlow Development Environment Setup
# This script sets up the local development environment

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🚀 Setting up HedgeFundFlow development environment"

# Check required tools
echo "🔍 Checking required tools..."
REQUIRED_TOOLS=("docker" "docker-compose" "python3" "node" "npm")

for tool in "${REQUIRED_TOOLS[@]}"; do
    if ! command -v $tool &> /dev/null; then
        echo "❌ $tool is required but not installed."
        exit 1
    fi
    echo "✅ $tool installed"
done

# Check Python version
PYTHON_VERSION=$(python3 --version | awk '{print $2}')
if [[ ! "$PYTHON_VERSION" =~ ^3\.1[1-9] ]]; then
    echo "⚠️  Warning: Python 3.11+ is recommended (found $PYTHON_VERSION)"
fi

# Check Node version
NODE_VERSION=$(node --version | sed 's/v//')
if [[ ! "$NODE_VERSION" =~ ^2[0-9] ]]; then
    echo "⚠️  Warning: Node 20+ is recommended (found $NODE_VERSION)"
fi

# Create .env file if it doesn't exist
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    echo "📝 Creating .env file from .env.example..."
    cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"
    echo "⚠️  Please edit .env and add your API keys"
fi

# Create data directories
echo "📁 Creating data directories..."
mkdir -p "$PROJECT_ROOT/data/raw"
mkdir -p "$PROJECT_ROOT/data/processed"
mkdir -p "$PROJECT_ROOT/data/backtest"
touch "$PROJECT_ROOT/data/raw/.gitkeep"
touch "$PROJECT_ROOT/data/processed/.gitkeep"
touch "$PROJECT_ROOT/data/backtest/.gitkeep"

# Set up Python virtual environment (optional)
read -p "🐍 Create Python virtual environment? (y/n): " create_venv
if [ "$create_venv" = "y" ]; then
    echo "Creating virtual environment..."
    cd "$PROJECT_ROOT/backend"
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -e ".[dev]"
    echo "✅ Virtual environment created and dependencies installed"
fi

# Install frontend dependencies
read -p "📦 Install frontend dependencies? (y/n): " install_frontend
if [ "$install_frontend" = "y" ]; then
    echo "Installing frontend dependencies..."
    cd "$PROJECT_ROOT/frontend"
    npm install
    echo "✅ Frontend dependencies installed"
fi

# Start Docker services
read -p "🐳 Start Docker services? (y/n): " start_docker
if [ "$start_docker" = "y" ]; then
    echo "Starting Docker services..."
    cd "$PROJECT_ROOT"
    docker-compose up -d postgres timescaledb redis minio
    echo "⏳ Waiting for services to be ready..."
    sleep 10
    echo "✅ Docker services started"
fi

# Display status
echo ""
echo "✅ Development environment setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env and add your API keys"
echo "  2. Start services: make dev-up"
echo "  3. Access the app:"
echo "     - Frontend: http://localhost:3000"
echo "     - API Gateway: http://localhost:8000"
echo "     - API Docs: http://localhost:8000/docs"
echo "     - Grafana: http://localhost:3001"
echo ""
