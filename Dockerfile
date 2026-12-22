FROM python:3.11-slim

WORKDIR /app

# The CPU build of torch is much smaller than the default one
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download the embedding model while building, so the first start is fast
ENV HF_HOME=/opt/hf
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"

COPY src ./src
COPY data ./data

# Do not run as root. The question log is written to /app/data.
RUN useradd --create-home app && chown -R app:app /app/data
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

# GEMINI_API_KEY is passed when the container starts. It is never baked into the image.
CMD ["uvicorn", "api:app", "--app-dir", "src/askz", "--host", "0.0.0.0", "--port", "8000"]