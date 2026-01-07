#!/bin/bash
# Build script with better error handling

set -e

echo "🔨 Building mpower Docker Images..."

# Build API
echo ""
echo "📦 Building API image..."
docker build -t mpower-api:latest -f Dockerfile . 

echo ""
echo "📦 Building Streamlit UI image..."
docker build -t mpower-ui:latest -f Dockerfile.streamlit .

echo ""
echo "✅ Build complete!"
echo ""
echo "To start services:"
echo "  docker-compose up -d"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f"
