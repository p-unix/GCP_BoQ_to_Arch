# Dockerfile

# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY app2.py .

# Set the PORT environment variable as required by Cloud Run
ENV PORT 8080

# Expose the port
EXPOSE $PORT

# Command to run the Streamlit application
# Cloud Run requires the app to listen on $PORT
CMD ["streamlit", "run", "app2.py", "--server.port", "8080", "--server.address", "0.0.0.0"]