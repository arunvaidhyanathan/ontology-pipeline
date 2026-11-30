# Built as a stage of the pipeline image; can also be built on its own.
FROM docker.io/library/rust:1-slim AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release --locked

FROM docker.io/library/debian:bookworm-slim
COPY --from=build /src/target/release/mailparse /usr/local/bin/mailparse
ENTRYPOINT ["mailparse"]
