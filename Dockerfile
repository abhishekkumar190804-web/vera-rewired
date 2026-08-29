FROM python:3.12-slim

# Prevent Python from writing .pyc files and buffer logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies if needed by Python packages
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files first if present
COPY requirements.txt* ./

# Install Python dependencies when requirements.txt exists
RUN if [ -f requirements.txt ]; then \
        pip install --no-cache-dir -r requirements.txt; \
    fi

# Copy the project
COPY . .

# The FastAPI application listens on 8080
EXPOSE 8080

# Start the judge-harness API
CMD ["uvicorn", "bot:app", "--host", "0.0.0.0", "--port", "8080"]