# One image for both services (API and Streamlit UI); docker-compose.yml picks the command.
# Data is NOT baked in: the database and the search index are mounted at run time
# (data/processed is not in the repository).
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    HOME=/home/app

RUN useradd --create-home --uid 1000 app
WORKDIR /app

# Dependencies first, so editing source code does not reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY app ./app
COPY .streamlit ./.streamlit
COPY data/examples ./data/examples
RUN uv sync --frozen --no-dev

USER app
EXPOSE 8000 8501

# Default: the API. The compose file overrides this for the UI.
CMD ["uvicorn", "kap_agent.api:app", "--host", "0.0.0.0", "--port", "8000"]
