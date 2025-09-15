FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements*.txt ./
# Upgrade pip and install setuptools
RUN pip install --upgrade pip setuptools wheel
# Use the Python 3.11 compatible requirements
RUN pip install --no-cache-dir -r requirements-python311.txt

# Copy application code
COPY . .

# Create data directories
RUN mkdir -p data/raw data/processed data/chromadb

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]