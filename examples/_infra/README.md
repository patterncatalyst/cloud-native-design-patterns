# Shared Infrastructure

Composable infrastructure services for the runnable examples. Each example
`include:`s the pieces it needs rather than duplicating service definitions.

## Compose files

| File | Services | Use when |
|------|----------|----------|
| `compose-lgtm.yaml` | Grafana LGTM (Loki, Grafana, Tempo, Mimir) + OTel Collector | Every example (observability) |
| `compose-postgres.yaml` | Postgres 18 | Example needs relational storage |
| `compose-postgres-logical.yaml` | Postgres 18 with `wal_level=logical` | Example uses CDC / Debezium |
| `compose-kafka.yaml` | Kafka 4.3 (KRaft) | Example uses event streaming |
| `compose-redis.yaml` | Redis 8 | Example uses caching or pub/sub |
| `compose-debezium.yaml` | Debezium / Kafka Connect | Example uses change data capture |
| `compose-flagd.yaml` | flagd (OpenFeature) | Example uses feature flags |
| `compose-apicurio.yaml` | Apicurio Registry 3.3 (in-memory H2) | Example uses a schema/API registry |

## Usage

Each example contains one or more language subdirectories (`python/`, `spring-boot/`,
etc.). The `compose.yaml` inside each language directory includes the shared pieces:

```yaml
# examples/NN-slug/python/compose.yaml
include:
  - path: ../../_infra/compose-lgtm.yaml
  - path: ../../_infra/compose-postgres.yaml
  - path: ../../_infra/compose-kafka.yaml

services:
  postgres:
    volumes:
      - ../db/init:/docker-entrypoint-initdb.d:Z   # shared schema at example root

  order-service:
    build: .
    depends_on:
      lgtm:
        condition: service_healthy
      postgres:
        condition: service_healthy
      kafka:
        condition: service_healthy
    # ...
```

Shared files (`verify.sh`, `README.md`, `db/init/`) live at the example root,
not inside the language directory.

## Ports

| Service | Host port | Container port |
|---------|-----------|----------------|
| Grafana UI | 3000 | 3000 |
| OTLP HTTP | 4318 | 4318 |
| Prometheus/Mimir | 19090 | 9090 |
| Loki | 3100 | 3100 |
| Tempo | 3200 | 3200 |
| Postgres | 5432 | 5432 |
| Kafka (host) | 9092 | 9092 |
| Kafka (compose) | 9094 | 9094 |
| Redis | 6379 | 6379 |
| Kafka Connect | 8083 | 8083 |
| flagd (gRPC) | 8013 | 8013 |
| Apicurio Registry (API) | 8081 | 8080 |
| Apicurio management (`/health/ready`) | 19000 | 9000 |

## Credentials

| Service | User | Password |
|---------|------|----------|
| Postgres | appuser | apppass |
| Grafana | (anonymous admin) | (none) |
| Redis | (none) | (none) |

## Container naming convention

All containers use the `cndp-` prefix to avoid collisions with other projects
on the same machine:

| Compose service | Container name |
|----------------|----------------|
| lgtm | cndp-lgtm |
| postgres | cndp-postgres |
| kafka | cndp-kafka |
| redis | cndp-redis |
| kafka-connect | cndp-kafka-connect |
| flagd | cndp-flagd |
| apicurio | cndp-apicurio |
| (app services) | cndp-{service-name} |

The shared network is named `cndp`. Service names (used for DNS inside compose)
remain unprefixed — only `container_name:` gets the prefix.

## Application base images

Application service containers use **Red Hat UBI** (Universal Base Image):
- Python: `registry.access.redhat.com/ubi10/python-314-minimal`, tag `10.2-1791464217` (Python 3.14, non-root UID 1001)
- Go: multi-stage with `registry.access.redhat.com/ubi9/ubi-minimal` as runtime
- Java: `registry.access.redhat.com/ubi10/openjdk-25` (build) and `ubi10/openjdk-25-runtime` (runtime), tag `1.24-47` for Quarkus (Spring Boot stays on `1.24-15` until S15-2)

Infrastructure services (Postgres, Kafka, Redis, etc.) keep their upstream images.
