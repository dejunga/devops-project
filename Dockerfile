# tempconverter image — Flask app, MySQL backend
# Task 1: update packages, expose 5000, install requirements, correct start command
FROM python:3.12-slim

# 1a. Update all OS packages as part of the build
RUN apt-get update && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

# Run as non-root for safety
RUN useradd --create-home --uid 1001 appuser
WORKDIR /app

# 1c. Install Python requirements (cache layer: copy reqs first)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir gunicorn

# App code
COPY app.py .
COPY templates/ templates/

USER appuser

# 1b. Expose Flask port
EXPOSE 5000/tcp

# 1d. Start the Flask app (gunicorn = production WSGI server, supports replicas)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
