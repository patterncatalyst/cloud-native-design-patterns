# Example 27 — Feature Flags (Quarkus)

OpenFeature SDK with flagd provider — runtime feature toggles without redeployment.

## Framework & libraries

- **Framework**: Quarkus 3.40.2.1 LTS (REST + Jackson)
- **Libraries**: OpenFeature Java SDK, flagd provider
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
| `flag-service/` | FlagResource.java — JAX-RS API checking feature flags via OpenFeature; OpenFeatureSetup.java — OpenFeature client setup with flagd provider |

## Implementation notes

Uses `dev.openfeature:sdk` and `dev.openfeature.contrib.providers:flagd` as plain Maven dependencies (not Quarkus extensions). Flag evaluation in request handlers — no custom annotation magic.

## Environment variables

Key variables (set by compose.yaml, override for local dev):

`flagd.host, flagd.port`

## Local development (without containers)

Requires JDK 25+, Maven (wrapper included).

```bash
./mvnw quarkus:dev
```

Requires a running flagd — see the compose.yaml `depends_on` for which infrastructure services are needed.

## Tear down

```bash
docker compose down -v
```
