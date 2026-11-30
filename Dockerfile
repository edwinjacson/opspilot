FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    OPSPILOT_RUNBOOKS_DIR=/app/runbooks

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY opspilot ./opspilot
COPY runbooks ./runbooks

# Run as a non-root user.
RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://localhost:8080/healthz'); sys.exit(0)"
CMD ["uvicorn", "opspilot.api:app", "--host", "0.0.0.0", "--port", "8080"]
