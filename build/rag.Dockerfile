FROM python:3.11-slim-trixie

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

CMD [ "sleep", "infinity" ]
