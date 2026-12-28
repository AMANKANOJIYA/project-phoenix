FROM golang:1.27-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/ingestion-gateway ./cmd/ingestion-gateway

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/ingestion-gateway /ingestion-gateway
EXPOSE 8081
ENTRYPOINT ["/ingestion-gateway"]
