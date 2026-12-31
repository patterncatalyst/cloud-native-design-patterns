# Example 18 — Errors & Problem Details (Quarkus)

RFC 9457 Problem Details for REST errors, gRPC status codes with rich error details, and retry-aware error responses.

## Framework & libraries

- **Framework**: Quarkus 3.40.2.1 LTS (RESTEasy Reactive, gRPC)
- **Libraries**: quarkus-rest, quarkus-rest-jackson, quarkus-grpc, quarkus-opentelemetry
- **Container base**: `registry.access.redhat.com/ubi10/openjdk-25:1.24-47` (build), `registry.access.redhat.com/ubi10/openjdk-25-runtime:1.24-47` (runtime)

## Run

```bash
docker compose up -d --build --wait
```

Wait for healthy, then verify from the example root:

```bash
cd .. && bash verify.sh
```

## Project structure

| Path | Description |
|------|-------------|
| `order-service/` | OrderResource.java — JAX-RS endpoints with structured error responses; InventoryClient — gRPC client with deadline |
| `inventory-service/` | InventoryServiceImpl.java — @GrpcService with stock tracking and fail modes |

## Implementation notes

Uses Quarkus RESTEasy Reactive with Jackson for REST and quarkus-grpc for inter-service communication. gRPC errors are mapped to structured JSON error responses with trace IDs from OpenTelemetry.

## Environment variables

Key variables (set by compose.yaml, override for local dev):

`QUARKUS_GRPC_CLIENTS_INVENTORY_HOST`, `QUARKUS_GRPC_CLIENTS_INVENTORY_PORT`, `GRPC_DEADLINE_MS`

## Local development (without containers)

Requires JDK 25+, Maven.

```bash
mvn quarkus:dev
```

## Tear down

```bash
docker compose down -v
```

## Shared proto

The gRPC contract lives in `proto/` next to the services. The poms set `quarkus.grpc.codegen.proto-directory` to `${project.basedir}/../proto`, so `mvn package` works from a service directory with no copy into `src/main/proto`. Containerfiles copy `proto/` beside the service sources for the same reason.
