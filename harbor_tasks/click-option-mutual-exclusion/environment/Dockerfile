FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

RUN git clone https://github.com/pallets/click.git /workspace/click \
    && cd /workspace/click \
    && git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

WORKDIR /workspace/click

RUN pip install --upgrade pip pytest flit-core \
    && pip install --no-build-isolation --no-deps -e /workspace/click

CMD ["bash"]
