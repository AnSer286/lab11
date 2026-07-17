# --- build stage ---
FROM rust:1.94-slim AS builder
WORKDIR /src
# Pre-build dependencies against a dummy main to cache the layer.
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && echo "fn main() {}" > src/main.rs \
    && cargo build --release \
    && rm -rf src
# Now build the real sources.
COPY src ./src
RUN touch src/main.rs && cargo build --release

# --- final stage: small runtime ---
FROM debian:bookworm-slim
COPY --from=builder /src/target/release/rust-service /usr/local/bin/rust-service
EXPOSE 8081
ENV PORT=8081
USER 10001:10001
ENTRYPOINT ["rust-service"]
