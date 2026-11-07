FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
COPY src ./src
RUN pip install --no-cache-dir .
EXPOSE 8000
HEALTHCHECK --interval=10s --retries=5 CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "honeytwin.gateway.app:crea_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
