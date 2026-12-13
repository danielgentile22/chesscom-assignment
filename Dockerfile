# The web app only: Stockfish runs in the browser, so the image needs no engine.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1
WORKDIR /app

# Dependencies first, so code changes don't reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project
COPY coach ./coach
RUN uv sync --frozen \
    && useradd --create-home coach \
    && mkdir .cache && chown coach .cache
USER coach

EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "coach.app:app", "--host", "0.0.0.0", "--port", "8000"]
