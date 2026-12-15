# Both stages start from Chainguard's Wolfi base: glibc, few packages, patched
# daily, so the venv is built against the libc and the Python it runs on.
# The digest pins the content of the tag.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:cfff18f50a493b2187d38f35387a4ba2c906ecbc9fc80c3434fdb526837ed063 AS builder

RUN apk add --no-cache python-3.12 uv

# uv uses the Python of the image, the one the final stage installs too.
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_PYTHON=/usr/bin/python3.12 \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Copy project files needed for dependency installation
COPY pyproject.toml uv.lock ./
COPY model_config.json ./

# Runtime dependencies only: ruff and pytest stay out of the image.
RUN uv sync --frozen --no-dev --no-cache

# Stage 2: Python and the venv only, no uv and no pip.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:cfff18f50a493b2187d38f35387a4ba2c906ecbc9fc80c3434fdb526837ed063 AS final

# The base lags the Wolfi package repository: take every fixed package.
RUN apk add --no-cache python-3.12 && apk upgrade --no-cache

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/uv.lock /app/uv.lock

# Copy the application code (excluding files in .dockerignore)
COPY . .

# A model run writes its sector interface pickles into the package: the
# nonroot user must own these directories.
RUN chown -R 65532:65532 /app/.venv/lib/python3.12/site-packages/*/_database/data/interface

# The image's nonroot user, numeric so k8s runAsNonRoot can verify it.
USER 65532:65532

# Set the path to include the virtual environment's binaries
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1

# Give more freed memory back after a model run: a TCAF run takes about 200 MB
ENV MALLOC_ARENA_MAX=2

EXPOSE 8081

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8081", "--proxy-headers", "--log-level", "debug", "--access-log"]
