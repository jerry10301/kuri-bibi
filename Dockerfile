# 栗比比 in URL mode, for a cloud host such as Google Cloud Run.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN uv sync --frozen --no-dev
# Cloud Run sets PORT; listen on every interface inside the container.
ENV HOST=0.0.0.0
CMD ["uv", "run", "--no-sync", "kuri-bibi-mcp", "--http"]
