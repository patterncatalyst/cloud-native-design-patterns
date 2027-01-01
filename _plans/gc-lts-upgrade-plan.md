# GC LTS upgrade plan (Quarkus, Spring Boot, .NET on Java 25)

Status: **APPROVED 2026-12-29** (run after rust-plan R2; S15-6 skills update may start now). Owner rule: always the newest LTS line, never intermediate releases. S15-0 done; S15-1 (Quarkus) merged (PR #101, 2026-12-31); S15-2 (Spring Boot) merged (PR #102); S15-3 (.NET) merged (PR #103); S15-4 and S15-5 done on `release/s15-4` (2026-12-31); S15-6 already shipped in lgtm-skills PR #110.
Every version below was checked 2026-12-29 against Maven Central, NuGet, the Red Hat
registry/catalog (skopeo + catalog API), endoflife.date and vendor pages.

This is the "candidate S15" in `_plans/modernization-plan.md`; it closes F4 (pin refresh)
and F5 (full matrix re-run) for the three stacks.

## Version survey

| Component | Current pin | Target | Support status | Source |
|---|---|---|---|---|
| Quarkus platform BOM (31 poms) | 3.40.1 | **3.40.2.1** (LTS emergency release, 2026-12-15) | 3.40 LTS to 2027-09-30. 4.0 (latest 4.0.2.1) is **not LTS**, EOL 2027-01-01; first 4.x LTS proposed as 4.3, March 2027 | https://endoflife.date/api/quarkus-framework.json ; https://quarkus.io/blog/quarkus-3-40-2-1-released/ ; https://github.com/quarkusio/quarkus/wiki/Release-Planning |
| Quarkus CLI | 3.40.1 | 3.40.2.1 | follows core | https://api.sdkman.io/2/candidates/quarkus/linuxx64/versions/list |
| Quarkus extension renames | n/a | none in 3.40.x ("direct continuation of 3.39") | renames arrive with 4.x, out of scope | https://github.com/quarkusio/quarkus/wiki/Migration-Guide-3.40 |
| quarkus-micrometer-registry-otlp (2 poms) | 3.7.0 | **3.8.0** | Quarkiverse | Maven Central metadata |
| OpenFeature Java SDK / flagd provider (27 quarkus) | 1.23.0 / 0.14.2 | 1.23.0 / **0.15.1** | needs sdk [1.21,2) | Maven Central metadata |
| maven-surefire/failsafe (16 Quarkus poms) | 3.6.0 | **3.7.0** | | Maven Central metadata |
| maven-compiler-plugin | 3.16.0 | 3.16.0 | unchanged | |
| Spring Boot parent (31 poms) | 4.1.1 | **4.2.1** (2026-12-17) | no LTS label; OSS 4.2 to 2027-12-31, 4.1 (4.1.4) to 2027-07-31, 4.0 ends 2026-12-31. Rule: newest GA minor = longest OSS window | https://endoflife.date/api/spring-boot.json |
| Boot 4.2.1 managed | SF 7.0.9, Spring Kafka 4.1.1, Kafka 4.2.1, Spring gRPC 1.1.1, grpc-java 1.83.1, protobuf-java 4.35.1, Jackson 3.1.5, Hibernate 7.4.5 | SF 7.1.1, Spring Kafka 4.2.1, Kafka 4.4.0, Spring gRPC 1.1.2, grpc-java 1.84.1, protobuf-java 4.36.2, Jackson 3.1.9, Hibernate 7.4.18, AspectJ 1.9.27 | managed | spring-boot-dependencies-4.2.1.pom |
| resilience4j-spring-boot4 (2 poms) | 2.4.0 | 2.4.0 (only release, built against Boot 4.0.0) | Boot 4.2 compatibility unverified (Risk 1) | Maven Central metadata |
| OTel Java agent (16 Spring Containerfiles + .sha256) | 2.32.0 | **2.34.0** | | Maven Central metadata |
| Protobuf Maven plugin | xolstice 0.6.1 (HOLD, 8 poms) | hold stays unless spike S15-2b lifts it (ascopes 5.1.14) | xolstice unreleased since 2018 | |
| Maven | UBI-packaged; skills say 3.9.9 | **3.10.3** (4.0.0 still rc) | | Maven Central metadata |
| Java baseline | 25 (all JVM poms) | **25 stays** (LTS). Red Hat build of OpenJDK 25.0.5 + interim 25.0.5.1 | 26, 27 non-LTS | Red Hat OpenJDK 25.0.5 release notes |
| `ubi10/openjdk-25` / `-runtime` (78 / 62 FROM lines) | 1.24-15 | **1.24-47** (2026-12-22/23) | | skopeo, catalog API |
| .NET runtime / SDK | 10.0.12 / 10.0.112 | **10.0.16** (2026-12-08, security) / SDK 10.0.116 | 10 LTS to 2028-11-14; 11 is STS, not used | dotnet release metadata; endoflife.date |
| .NET images | `ubi9/dotnet-100:9.8-1791421718`, `-aspnet:9.8-1791363520` | **`ubi9/dotnet-100:9.9-1798065975`**, **`-aspnet:9.9-1798034142`** | ubi9 HOLD still valid: no ubi10/rhel10 `dotnet-*` repo in the catalog | catalog API |
| CI `dotnet-version` | `10.0.x` (floating) | `10.0.116` | floating breaks the house rule | `examples.yml` |
| Confluent.Kafka / Streamiz | 2.16.0 / 1.8.2 | unchanged | | NuGet |
| Grpc.AspNetCore / ClientFactory / Tools | 2.84.0 | **2.85.0 / 2.85.0 / 2.86.0** | | NuGet |
| Google.Protobuf | 3.36.2 | **3.37.1** | | NuGet |
| M.E.Http.Resilience | 10.10.0 | **11.1.0** (net10.0 closure stays in the 10.0 band) | | NuGet nuspec |
| Caching.Hybrid | 10.10.0 | **10.11.1** (HOLD on 10.x; 11.1.0's net10.0 group pulls Microsoft.Extensions.* 11.0.1, the .NET 11 STS band) | newest 10.x; net10.0 deps are 10.0.13 | NuGet nuspec |
| Polly.Extensions / RateLimiting | 8.8.0 | **8.9.1** | | NuGet |
| OpenTelemetry .NET (Hosting / OTLP / AspNetCore) | 1.19.1 / 1.19.1 / 1.19.0 | **1.22.0** | | NuGet |
| EF Core + runtime-band packages | 10.0.12 | **10.0.16** (HOLD: runtime-band Microsoft.* packages stay on 10.0.16 because 11.x is the .NET 11 STS band; EF Core 11 is net11-only) | | NuGet nuspec |
| Npgsql EF / Npgsql.OpenTelemetry | 10.0.3 | **10.0.4** (HOLD: Npgsql 11 needs EF Core 11) | | NuGet |
| StackExchange.Redis | 3.4.0 | **3.6.0** | | NuGet |
| HotChocolate.AspNetCore | 16.6.8 | **16.8.3** | | NuGet |
| OpenFeature / Flagd (.NET) | 2.14.1 / 0.5.0 | **2.14.2** / 0.5.0 | | NuGet |

## Approach

- **Per-stack slices**, one PR each: Quarkus, Spring Boot, .NET, then a validation/close-out PR;
  an lgtm-skills PR runs in parallel. Same shape as S2-S4.
- **Quarkus stays on 3.40 LTS.** 4.0 is non-LTS (EOL 2027-01-01) with renames; the 4.x LTS
  (about March 2027) is a later step.
- **Spring Boot 4.2.1**, fallback 4.1.4 if Resilience4j breaks.
- **.NET stays net10.0 (LTS).** net11 is STS; moving runtime-band packages to 11.x would split the family.
- Rejected: one big-bang PR (unreviewable, unclear failures); merging Quarkus + Spring slices to
  rotate the Maven cache once (only ~0.45 GB transient; warm-maven evicts).

### Ordering: after rust-plan R2 (C++ removal)

1. Owner order is new C++ repo, then C++ removal (R2), then Rust; this upgrade is independent and shouldn't delay them.
2. R2 rewrites codetabs, CLAUDE.md, `examples.yml` and decks; going first costs a rebase.
3. After R2 the matrix drops from 111 to 93 targets.
4. R2 frees ~2.2 GB of Conan cache, headroom for the Maven rotations.
5. No security urgency: 3.40.2.1 CVEs affect path-based HTTP auth policies; `grep -r 'quarkus.http.auth.permission\|quarkus.http.auth.policy' examples` = 0 hits.

After R2, S15 can run alongside R3-R10 (those are in the other repo).

## Steps

Pins are re-checked at each branch start. Each slice: branch, PR, `site` + `content-ok` +
`examples-ok` green, squash-merge; Opus validation with `lgtm-idiomatic-review` (stack) and
`lgtm-professional-voice` (prose).

| id | title | files | skills | depends | group | status |
|---|---|---|---|---|---|---|
| S15-0 | Commit this plan; S15 row in modernization status; F4/F5 "in S15" | `_plans/gc-lts-upgrade-plan.md`, `_plans/modernization-plan.md` | lgtm-github, lgtm-professional-voice | — | 0 | done |
| S15-1 | **Quarkus 3.40.2.1**: BOM in 31 poms; surefire/failsafe 3.7.0; micrometer-otlp 3.8.0; flagd 0.15.1; JDK images 1.24-47; CLI pin; Quarkus deck edit + `deck_text.py --write`; CLAUDE.md lock line; `_infra/README.md` | `examples/*/quarkus/**`, `examples/PREREQUISITES.md`, `_example_pages/{index,prerequisites}.md`, `examples/_infra/README.md`, Quarkus deck edit + text, `BUILD.md`, `CLAUDE.md` | lgtm-quarkus, lgtm-idiomatic-review (S13/S14 Quarkus), lgtm-docker-stack, lgtm-presentation | R2, S15-0 | A | done (PR #101) |
| S15-2 | **Spring Boot 4.2.1**: parent in 31 poms; compile on 4.1.4 with `-Xlint:deprecation` first and remove 4.0-era deprecations; prove r4j 2.4.0 in 26; OTel agent 2.34.0 + `.sha256`; JDK 1.24-47; check xolstice protoc/grpc artifacts; Spring deck edit; CLAUDE.md. Fallback Boot 4.1.4 + recorded hold | `examples/*/spring-boot/**`, READMEs, `_example_pages/*`, Spring deck edit + text, `BUILD.md`, `CLAUDE.md` | lgtm-spring-boot, lgtm-idiomatic-review (S13/S14 Spring; RestTemplate deprecated in 4.2) | R2, S15-0 | A (after S15-1) | done (PR #102) |
| S15-2b | Spike (optional): ascopes protobuf plugin 5.1.14 under UBI Maven and upstream Maven 3.10.3; adopt in 8 poms only if CI + verify pass, else re-date the hold | `examples/{02,03,11,18}/spring-boot/**`, CLAUDE.md S14 note | lgtm-spring-boot, lgtm-idiomatic-review | S15-2 | B | skipped (xolstice hold re-dated 2026-12-31) |
| S15-3 | **.NET 10.0.16**: new ubi9 image tags; NuGet per survey; `dotnet-version: 10.0.116`; docs 23 + 29; .NET deck edit; CLAUDE.md (ubi9 HOLD re-dated) | `examples/*/dotnet/**`, `examples/30-blazor-signalr/**`, `examples.yml`, `_docs/23-*.md`, `_docs/29-appendix-p-*.md`, `_example_pages/index.md`, .NET deck edit + text, `BUILD.md`, `CLAUDE.md` | lgtm-csharp, lgtm-idiomatic-review (.NET 10) | R2, S15-0 | A | done (PR #103) |
| S15-4 | **Validation + matrix (F5)**: `scripts/verify-matrix.sh quarkus spring-boot dotnet` (18+18+19); example 05 on minikube for the three stacks (CRC optional); render changed decks; update `verification-log.md` | `_plans/verification-log.md` (scrubbed) | lgtm-idiomatic-review, lgtm-professional-voice, lgtm-minikube-stack, lgtm-relay validate | S15-1..3 | C | done (`release/s15-4`) |
| S15-5 | **Close-out**: CLAUDE.md focus + F-table; modernization S15 done; deck-denylist stale-pin entries; cache usage check | `CLAUDE.md`, `_plans/modernization-plan.md`, `scripts/deck-denylist.json` | lgtm-github, lgtm-professional-voice | S15-4 | C | done (`release/s15-4`; the deck-denylist stale-pin entries landed in S15-1 to S15-3) |
| S15-6 | **lgtm-skills update**: lgtm-quarkus (1.24-47, OpenJDK 25.0.5.x, Maven 3.10.3, Quarkus 3.40.2.1); lgtm-spring-boot (4.2.1, JDK tag); lgtm-csharp (SDK 10.0.116); lgtm-idiomatic-review (Spring Boot 4.2, RestTemplate rule); lgtm-crc, lgtm-docker-stack, lgtm-camel (JDK tag); lgtm-presentation and lgtm-minikube-stack (version survey, owner-added); lgtm-relay dependency policy states "newest LTS where an LTS line exists" | `the lgtm-skills repo` | lgtm-github, lgtm-professional-voice | S15-0 | A' | done (lgtm-skills PR #110, 2026-12-31) |

## Acceptance criteria

- `grep -rhoE '<quarkus.platform.version>[^<]+' examples --include=pom.xml | sort | uniq -c` → `31 ...3.40.2.1`.
- Spring parent grep → `31 4.2.1` (or 4.1.4 with recorded hold).
- `grep -rhoE 'openjdk-25(-runtime)?:[^ ]+' examples --include='Containerfile*' | sort -u` → only the new tag; `grep -rn '1\.24-15' --exclude-dir=.git --exclude-dir=_plans .` → 0.
- `grep -rhoE 'ubi9/dotnet-100(-aspnet)?:[^ ]+' examples | sort -u` → exactly the two new tags.
- csproj versions match the survey; no `*`, `-preview`, `-rc`, `-beta`; `TargetFramework` = `net10.0` only.
- `ARG OTEL_AGENT_VERSION=` → `2.34.0`, `.sha256` matches Maven Central.
- `dotnet-version` in `examples.yml` exact (`10.0.116`).
- `grep -rnE '3\.40\.1([^.0-9]|$)|Spring Boot 4\.1\.1|10\.0\.12|10\.0\.112|2\.32\.0' --exclude-dir=.git --exclude-dir=_plans --exclude-dir=.jekyll-cache .` → 0.
- `java -version` in the runtime image ≥ 25.0.5; `dotnet --list-runtimes` lists AspNetCore 10.0.16.
- `verify-matrix.sh`: quarkus 18/18, spring-boot 18/18, dotnet 19/19 PASS, check counts unchanged.
- `RUNTIME=kubernetes` example 05: `10 passed, 0 failed` for the three stacks.
- `lgtm-idiomatic-review` scan: 0 ban hits (or justified in the PR).
- `validate_site.py` 0 errors, `voice-scan.sh` 0 ban-tier, `deck_text.py --check` clean, `host_ids.py check` clean.
- CLAUDE.md diff touches only pins/dates; S13/S14 idiom bullets survive.
- Three required checks green on every PR; after merge, one `maven-Linux-` cache entry, usage under budget.

## Risks and holds

1. **Resilience4j vs Boot 4.2**: 2.4.0 built against Boot 4.0.0; Boot 4.2 removed 4.0 deprecations. Gate: example 26 Spring verify + `/breaker-state`. Fallback Boot 4.1.4.
2. **Boot 4.2 removals/renames**: RestTemplate deprecated, `server.forward-headers-strategy` renamed, pathmatch config deprecated (none found in use; compile with `-Xlint:deprecation` first).
3. **Kafka client 4.4.0 vs broker 4.3.1**: compatible; keep the RocksDB native-access flag from S3.
4. **protoc/grpc codegen drift** (protobuf-java 4.36.2, grpc-java 1.84.1; .NET Grpc.Tools 2.86.0 vs Google.Protobuf 3.37.1).
5. **.NET holds**: runtime band 10.0.16 (EF Core 11 net11-only), Npgsql 10.0.4, images on ubi9 (no ubi10 dotnet repo), Http.Resilience 11.1.0 safe on net10, Caching.Hybrid 10.11.1 (11.x pulls the 11.0 band). Accepted exception: OpenTelemetry.Api >= 1.21 depends on System.Diagnostics.DiagnosticSource 11.0.0 on net10.0 (upstream CHANGELOG 1.21.0), so OTel projects carry an app-local DiagnosticSource 11 over the 10.0.16 framework.
6. **OTel .NET 1.19 → 1.22**: read changelogs for option renames; confirm S9 OTLP settings. 1.21+ brings DiagnosticSource 11.0.0 on net10.0 (accepted, see risk 5).
7. **Quarkus 4.x** deferred to its first LTS.
8. **xolstice hold** re-dated unless S15-2b passes.
9. **CI cache**: two Maven key rotations (~0.45 GB transient each).
10. **Tag drift**: re-run the survey at each branch start. The CI `dotnet-version` is an exact SDK pin (10.0.116), so bump it with the ubi9 image tags on every .NET patch release.
11. **Skill staleness**: fixed in S15-6.
12. Re-confirm CVE IDs and versions before release notes cite them.
