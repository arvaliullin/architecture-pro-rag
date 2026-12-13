FROM node:24.22.2-alpine AS frontend
WORKDIR /app
COPY web/rag/package.json web/rag/package-lock.json web/rag/.npmrc ./
RUN npm ci
COPY web/rag/ ./
RUN npm run build

FROM golang:1.27.5-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY cmd cmd
COPY internal internal
RUN CGO_ENABLED=0 GOOS=linux go build -o /web ./cmd/web

FROM alpine:3.22
WORKDIR /app
COPY --from=builder /web /app/web
COPY --from=frontend /app/dist /app/static
ENV WEB_ADDRESS=:8080 \
    WEB_STATIC_DIR=/app/static
EXPOSE 8080
CMD ["/app/web"]
