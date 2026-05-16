FROM python:3.12-slim

WORKDIR /app

# Install uv for fast dependency management
RUN pip install uv

# Copy only requirements first for better caching
COPY requirements.txt .
RUN uv pip install --system -r requirements.txt

# Copy the rest of the source code
COPY . .

# Expose the FastAPI port
EXPOSE 8080

# Run the FastAPI app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
