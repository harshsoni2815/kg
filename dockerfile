FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Copy files
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Don't copy venv
# (we'll ignore via .dockerignore)

# Run your app
CMD ["python", "main.py"]