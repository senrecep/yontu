# Hosted MCP server for yontu (/mcp) and yontu-english (/en/mcp).
# Build from the repository root, so the image holds the code of this commit:
#   docker build -f deploy/mcp/Dockerfile -t yontu-mcp .
# python:3.12-slim (Python 3.12.16, Debian 13), pinned by digest.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build
WORKDIR /src
# Only what the two packages build from; scripts/yontu in the English package is a link
# into skills/, so the relative layout stays as in the repository.
COPY pyproject.toml README.md LICENSE MANIFEST.in ./
COPY skills/yontu skills/yontu
COPY english/yontu-english english/yontu-english
# --no-deps: yontu-english's pin may name the yontu version of the next release, which is
# the one in this checkout. pip fetches setuptools into a throwaway build environment.
RUN pip wheel --no-cache-dir --no-deps -w /wheels . ./english/yontu-english

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8080
RUN --mount=type=bind,from=build,source=/wheels,target=/wheels \
    pip install --no-cache-dir --no-deps --no-index /wheels/*.whl
COPY deploy/mcp/serve.py /app/serve.py
USER nobody
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('PORT', '8080'), timeout=4)"]
CMD ["python", "/app/serve.py"]
