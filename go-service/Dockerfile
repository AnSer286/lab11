# --- build stage ---
FROM golang:1.26-alpine AS builder
WORKDIR /src
# Cache module downloads (no external deps here, but keeps the pattern correct).
COPY go.mod ./
RUN go mod download
COPY . .
# Static build so the binary runs in scratch. TARGETARCH keeps it multi-arch.
ARG TARGETARCH=amd64
RUN CGO_ENABLED=0 GOOS=linux GOARCH=${TARGETARCH} \
    go build -ldflags="-s -w" -o /server .

# --- final stage: empty base ---
FROM scratch
COPY --from=builder /server /server
EXPOSE 8080
ENV PORT=8080
# Numeric non-root user works even without /etc/passwd in scratch.
USER 10001:10001
ENTRYPOINT ["/server"]
