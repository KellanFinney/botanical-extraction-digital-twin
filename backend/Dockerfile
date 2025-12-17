# Use Python base image
FROM python:3.10

# Set working directory
WORKDIR /app

# Copy only requirements first (to leverage Docker cache)
COPY backend/requirements.txt ./

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire backend directory
COPY backend /app/

# Ensure database file exists
RUN touch /app/db.sqlite3 && chmod 777 /app/db.sqlite3

# Expose port 8000
EXPOSE 8000

# Start the Django development server
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
