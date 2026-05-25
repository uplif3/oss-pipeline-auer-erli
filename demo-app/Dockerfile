# Multi-stage build: compile in Go builder, run in minimal image
FROM golang:1.22-alpine AS builder

WORKDIR /app

# Download dependencies first (cached layer)
COPY go.mod go.sum ./
RUN go mod download

# Build
COPY main.go .
RUN CGO_ENABLED=0 GOOS=linux go build -o demo-app .

# ── Runtime image (tiny) ──────────────────────────────────────────────────────
FROM alpine:3.19

WORKDIR /app
COPY --from=builder /app/demo-app .

EXPOSE 5000
CMD ["./demo-app"]
