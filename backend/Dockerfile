FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ src/
COPY config/ config/

# Expose API port
EXPOSE 8000

# Run the bot with API server
CMD ["uvicorn", "src.app.api_server:app", "--host", "0.0.0.0", "--port", "8000"]
