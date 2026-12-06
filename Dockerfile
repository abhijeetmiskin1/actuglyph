FROM python:3.11-slim

WORKDIR /app

# Install pinned runtime dependencies from the lockfile first (layer-cached),
# then install the package itself without re-resolving its dependencies.
COPY pyproject.toml requirements.lock README.md ./
COPY src ./src
RUN pip install --no-cache-dir -r requirements.lock && \
    pip install --no-cache-dir --no-deps .

COPY web ./web
COPY docs ./docs
COPY verification ./verification

EXPOSE 8000
CMD ["python", "-m", "actuglyph", "serve", "--host", "0.0.0.0", "--port", "8000"]