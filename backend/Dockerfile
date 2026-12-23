FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.12-slim AS build
COPY --from=uv /uv /bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
COPY migrations ./migrations
RUN uv sync --locked --no-dev
# uv compiles the packages, but not the app itself.
RUN .venv/bin/python -m compileall -q src migrations

FROM python:3.12-slim
RUN useradd --system --no-create-home refundry
WORKDIR /app
COPY --from=build /app ./
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER refundry
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=12 CMD ["python", "-c", \
  "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2)"]
# Trusts X-Forwarded-For, so this port must be reachable only through the web server.
# One worker: login attempts and requests are counted in memory.
CMD ["python", "-m", "uvicorn", "refundry.main:app", "--host", "0.0.0.0", "--port", "8000", \
  "--proxy-headers", "--forwarded-allow-ips", "*", "--no-server-header"]
