# Use an official Python runtime as a parent image
FROM python:3.9-slim-buster

# Set the working directory in the container
WORKDIR /app

# Install system dependencies required for Dash/Plotly (if any, add here)
# For example, for some Plotly features, you might need build-essential, or specific libs
# RUN apt-get update && apt-get install -y --no-install-recommends 
#     build-essential 
#     && rm -rf /var/lib/apt/lists/*

# Copy the requirements file into the container at /app
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code into the container at /app
COPY . .

# Ensure the data directory exists and ETL is run once to create the database
# This step ensures the SQLite DB is created and populated within the Docker image
# or on container startup if it's meant to be persistent.
# For simplicity in this example, we run ETL during image build.
# In a real-world scenario, you might mount a volume for /app/data and run ETL on startup
# or via a separate job.
RUN mkdir -p data && python -m src.etl_pipeline

# Expose the port that Dash runs on
EXPOSE 8050

# Define environment variable for Dash production server
ENV PYTHONUNBUFFERED=1

# Run the Dash app using Gunicorn
# The command assumes your Dash app object is named 'app' inside dashboard/app.py
# and that dashboard/app.py is within the WORKDIR /app.
# Adjust the number of workers based on your server's CPU cores.
CMD ["gunicorn", "--bind", "0.0.0.0:8050", "--workers", "1", "dashboard.app:server"]
