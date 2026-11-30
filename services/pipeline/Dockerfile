# Build context: repo root (needs services/mailparse, ontology/, graphdb/).
FROM docker.io/library/rust:1-slim AS mailparse
WORKDIR /src
COPY services/mailparse/Cargo.toml services/mailparse/Cargo.lock ./
COPY services/mailparse/src ./src
RUN cargo build --release --locked

FROM docker.io/library/python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MAILPARSE_BIN=/usr/local/bin/mailparse DATA_DIR=/data
WORKDIR /app/services/pipeline
COPY services/pipeline/requirements ./requirements
RUN pip install --no-cache-dir -r requirements/prod.txt
COPY --from=mailparse /src/target/release/mailparse /usr/local/bin/mailparse
COPY ontology /app/ontology
COPY graphdb /app/graphdb
COPY services/pipeline/src ./src
COPY services/pipeline/logging.ini .
# OpenShift runs with a random UID in group 0
RUN chgrp -R 0 /app && chmod -R g=u /app
USER 1001
EXPOSE 8001
CMD ["uvicorn", "src.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8001", "--log-config", "logging.ini"]
