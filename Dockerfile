FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml requirements.lock README.md ./
COPY src ./src
COPY web ./web
COPY docs ./docs

RUN pip install --no-cache-dir -e .

EXPOSE 8000
CMD ["python", "-m", "actuglyph", "serve", "--host", "0.0.0.0", "--port", "8000"]
