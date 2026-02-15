FROM python:3.11-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY . .

# Create directories for data persistence
RUN mkdir -p /app/chroma_db /app/data

# Environment
ENV PYTHONPATH=/app
ENV APP_ENV=production

# Expose ports (API + Streamlit)
EXPOSE 8000 8501

# Default: run the API server
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
