FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY cag/ cag/
COPY config/ config/
COPY templates/ templates/
COPY data/ data/
COPY config/.env.example .env.example

EXPOSE 8000

# Run with uvicorn
CMD ["uvicorn", "cag.api.main:app", "--host", "0.0.0.0", "--port", "8000"]