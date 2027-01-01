# Rust plan: split the book into a GC repo and a C++/Rust repo

Status: **SUPERSEDED** (2026-12-31). The split is done (R0 to R2); the live copy of this plan and the approved R3 pilot plan are in the sibling repo `cloud-native-design-patterns-systems` under `_plans/`. Original status: DRAFT (2026-12-29).
Saved to disk first in case the session is lost; it moves into the new repo's `_plans/`
once that repo exists.

## Goal

1. **Part A, this repo (`cloud-native-design-patterns`)** keeps only the garbage-collected
   languages: Spring Boot, Quarkus, .NET, Python, Go. C++ moves out.
2. **Part B, a new repo** starts as a full copy of this one and keeps only C++ and Rust.
   Everything GC-specific (the .NET appendices, Blazor, JVM and CLR material, the
   GC-language decks) comes out. Rust is added as a second language next to the existing C++.
3. Rust uses the most widely adopted crates (checked against crates.io below).

## Repo name (decision needed)

All four candidates are free under `patterncatalyst` (checked 2026-12-29).

| Option | Reads as | Note |
|---|---|---|
| **`cloud-native-systems-patterns`** (recommended) | systems-language edition of the book | short, no language names to go stale |
| `cloud-native-patterns-cpp-rust` | literal | clear in search results, awkward if a third language joins |
| `cloud-native-design-patterns-systems` | sibling of the current repo | long, but sorts next to it |
| `native-cloud-design-patterns` | wordplay on "native code" | too easy to confuse with the original |

Site title suggestion: *Designing Cloud-Native APIs in C++ and Rust*.

## What this repo has today (measured 2026-12-29)

| Surface | Count | Split |
|---|---|---|
| Example dirs | 21 (`01`-`30`); 18 have all six languages | 09, 28 have no language dirs; `30-blazor-signalr` is .NET-only |
| C++ example services | 23 Drogon services across 18 examples | move to Part B |
| Chapters / appendices | 33 pages in `_docs/` | 31 mention .NET; 3 are .NET-only (23 toolkit, 29 .NET on Linux, 30 Blazor/SignalR) |
| Code tabs | 59 groups over 26 pages, via `_includes/codetabs.html` | Part A drops the C++ tab, Part B keeps C++ and adds Rust |
| Decks | 6 language decks + 2 policy decks | Part A drops `Designing-Cloud-Native-APIs-Cpp.pptx`; Part B keeps C++, adds Rust, keeps the 2 policy decks |
| CI | `examples.yml` jobs `jvm`, `dotnet`, `go`, `python`, `cpp`, `compose`, `scripts`, `k8s` | each repo drops the other side's jobs |
| Pages that mention GC/JVM/virtual threads | 03, 05, 06, 12, 19, 21, 24, glossary, 31 (and the .NET-only 23, 29) | Part B rewrites those passages around ownership and explicit lifetimes |

C++ stack to match in Rust (from the conanfiles): Drogon 1.9.13, jsoncpp / nlohmann_json,
libpq 17, librdkafka 2.14.2, grpc 1.84 + protobuf 6.33, opentelemetry-cpp 1.26,
redis-plus-plus, cppgraphqlgen, jwt-cpp, spdlog. Builder: UBI 10.2 + gcc-toolset-15 + upstream
CMake/Ninja + Conan 2.33; runtime: ubi10/ubi-minimal, UID 1001, static libstdc++.

## Rust crate stack (crates.io, checked 2026-12-29)

Downloads are 90-day "recent" figures. Local toolchain: rustc/cargo 1.100.1.

| Concern | Pick | Version | Recent DL | Alternative considered | Why the pick |
|---|---|---|---|---|---|
| Async runtime | **tokio** | 1.55.1 | 413M | none | the default runtime; everything below needs it |
| HTTP server | **axum** | 0.8.9 | 223M | actix-web | tokio-team project, composes with tower middleware |
| Middleware | **tower** / **tower-http** | 0.5.3 / 0.7.1 | 327M / 303M | none | timeout, retry, load-shed, concurrency limit, trace, CORS |
| HTTP client | **reqwest** | 0.13.6 | 346M | hyper client | standard client; hyper 1.13.1 underneath |
| gRPC (02, 03) | **tonic** + **tonic-prost** / **prost** | 0.14.11 / 0.14.6 | 135M / 218M | none | standard; tonic-health for probes; 0.14 split prost codegen into `tonic-prost-build` |
| GraphQL (02, 03) | **async-graphql** + async-graphql-axum | 7.2.1 | 4.8M | juniper (0.4M) | 10x adoption, supports federation entities |
| Kafka (04, 05, 06, 17) | **rdkafka** | 0.40.0 | 11.3M | rskafka (1.4M) | wraps librdkafka, same base as the C++ code; `cmake-build` feature in the builder |
| Postgres | **sqlx** (runtime `query`/`query_as`, built-in pool) | 0.9.1 | 77.5M | tokio-postgres + deadpool (39M / 11M) | most used; use the runtime API, not the `query!` macros, so Docker builds need no offline-mode metadata |
| Serialization | **serde** + **serde_json** | 1.0.230 / 1.0.157 | 586M / 589M | none | universal |
| Errors | **thiserror** (domain) + **anyhow** (`main`) | 2.0.27 / 1.0.105 | 722M / 390M | none | idiomatic split; error-to-RFC 9457 mapping in 18 |
| Tracing | **tracing** + **tracing-subscriber** | 0.1.45 / 0.3.24 | 382M / 257M | log | structured spans, the Rust norm |
| OpenTelemetry (11) | **opentelemetry** / **opentelemetry_sdk** / **opentelemetry-otlp** + **tracing-opentelemetry** | 0.33.1 / 0.34.0 | 112M / 104M / 70M / 78M | metrics + prometheus crates | OTLP to the existing collector; one pinned set, bump all four together |
| Metrics | OTel metrics via opentelemetry-otlp | 0.33.1 | as above | `prometheus` 0.14 (stale since 2025-03), `metrics` 0.25 | one pipeline, matches the other languages' OTLP path |
| JWT (12) | **jsonwebtoken** | 12.0.0 | 95M | none | standard |
| TLS | **rustls** | 0.23.49 | 378M | native-tls | pure Rust, the reqwest/tonic default |
| Redis (25) | **redis** (tokio + connection-manager features) | 1.8.6 | 45M | deadpool-redis | standard; its connection manager is enough |
| In-process cache (25) | **moka** | 0.12.16 | 63M | none | standard async TTL cache |
| Retry (26) | **backon** or tower `retry` | 1.7.1 | 61M | none | backon for client calls, tower for middleware |
| Rate limit (26) | **governor** | 0.10.4 | 26M | tower `RateLimit` | GCRA, the common choice |
| Circuit breaker (26) | **hand-written** | n/a | n/a | tower-resilience (19k), failsafe (stale 2024) | no widely adopted crate; writing it is good teaching, same as C++ |
| WebSockets (16) | axum `ws` (tungstenite underneath) | 0.8.9 | n/a | tokio-tungstenite 0.30 | stays inside axum |
| Graceful shutdown (21) | tokio `signal` + axum `with_graceful_shutdown` + tokio-util `CancellationToken` | 0.7.20 | 323M | none | idiomatic |
| Feature flags (27) | **open-feature** + **open-feature-flagd** | 0.3.0 / 0.4.0 | 2.0M / 70k | flagd OFREP over reqwest | weakest dependency in the stack; pilot both, fall back to OFREP HTTP if the provider lags flagd |
| UUIDs | **uuid** | 1.30.0 | 349M | none | standard |
| Tests | `cargo test` + **testcontainers** | 0.29.2 | 21.6M | none | matches the house Testcontainers preference |
| Lint/format | clippy (`-D warnings`) + rustfmt | toolchain | n/a | none | CI gate |

Not used: config/figment (plain `std::env` + serde is enough for 12-factor env config),
utoipa (the examples ship hand-written OpenAPI contracts already), juniper, rskafka.

## Rust build and container pattern (settled in the pilot)

- One **Cargo workspace per example** under `examples/NN-<slug>/rust/` (services are workspace
  members, one `Cargo.lock`, one `target/`). That gives ~18 CI units instead of ~25 services.
- **Builder:** `docker.io/library/rust:1.100.1` (pinned, digest recorded), following the Go
  precedent in `CLAUDE.md` (Go builds on `golang:1.27.2` because UBI's go-toolset lags). Add
  `cmake` for rdkafka's `cmake-build` feature; BuildKit cache mounts on `~/.cargo/registry` and
  `target/`; `rust-toolchain.toml` pins 1.100.1 for local builds. Fallback if the Debian-based
  builder's glibc is newer than ubi-minimal's: UBI 10.2 + sha256-verified `rustup-init`, or a
  `musl` static target. The pilot settles which.
- **Runtime:** ubi10/ubi-minimal, UID 1001 / group 0, release profile with `lto = "thin"`,
  `strip = true`. Record image size against the C++ image.
- **CI cache:** cache only `~/.cargo/registry` + `~/.cargo/git`, under one key written by a
  `warm-cargo` job on main (the Maven/Go pattern). Do not cache `target/` per project; the
  10 GB budget can't hold it.

## Phases

Each phase is one release iteration (branch, PR, squash-merge, `rNN.x` tag), per lgtm-github.
**Order matters:** C++ is not removed from this repo until the new repo is live with it.

| Phase | Repo | Work | Exit check |
|---|---|---|---|
| **R0 Split + scaffold** | new | Create the GitHub repo (public). Copy this repo with history. Remove `examples/*/{spring-boot,quarkus,dotnet,python,go}`, `30-blazor-signalr`, chapters 23 / 29-P / 30-Q, the GC decks and their `text/` copies, the jvm/dotnet/go/python CI jobs and caches. Codetabs reduced to C++ only. Rewrite `CLAUDE.md`, README, index, nav, `validate_site.py` language rules, the "six languages" wording and the six-implementation figure (`gen_27_diagrams.py`). | Jekyll builds, `content-ok` + `examples-ok` green with the C++ matrix, all 18 C++ examples still pass `verify.sh` |
| **R1 GC-prose pass** | new | Rewrite the GC/JVM/virtual-thread passages (03, 05, 06, 12, 19, 21, 24, glossary, 31) around ownership, RAII, explicit lifetimes, no GC pauses. Voice scan. | `voice-scan.sh` clean; no `.NET`/JVM leftovers (`grep`) outside bibliography |
| **R2 Remove C++ from this repo** | this | Drop `examples/*/cpp`, the C++ tab, the C++ deck, the `cpp` CI job and Conan cache, the C++ pins; change "six" to "five" everywhere; regenerate the figure; link to the new repo from the index and README. | three required checks green; Conan cache entries removed. Status: in progress on `release/r02` (steps through C1 done; validation V1 next) |
| **R3 Rust pilot (gate)** | new | Crate pins, Containerfile, `rust` + `warm-cargo` CI jobs, `ci_changed_projects.py` support. Port **01** (simple HTTP) and **05** (Kafka + Postgres). Measure CI time, cache size, image size vs C++. | `verify.sh` green for both; **owner decides go/no-go** from the numbers |
| **R4 lgtm-skills Rust support** | lgtm-skills | Add a Rust rule set to `lgtm-idiomatic-review` (clippy-backed plus the crate picks above); consider an `lgtm-rust` scaffold skill. Before the bulk port, so every example gets the idiom pass. | skill released, `install-all.sh` run |
| **R5 Hard examples** | new | 02, 03 (tonic, async-graphql federation), 04 (Debezium/CDC consumer), 06 (hand-written stream processing on rdkafka + Postgres, as in C++). | `verify.sh` green, idiom review clean |
| **R6 Remaining examples** | new | 11, 12, 16, 17, 18, 19, 21, 22, 24, 25, 26, 27 (staged in 2-3 PRs). | `verify.sh` green for all; chapter footers flipped to verified only after green runs |
| **R7 Rust code tabs + prose** | new | Add the Rust tab beside C++ in all 59 groups (staged by Part); add short "Rust angle" passages where the borrow checker or async model changes the design (ownership of messages in 05, cancellation in 21, tower layers in 26). | validator + voice scan clean |
| **R8 Cluster appendices** | new | Appendix R (minikube) and Appendix S (OpenShift Local / CRC) for C++ and Rust: today S covers only the five GC languages, so C++ and Rust both need ports. Headless verification on both. | minikube + CRC `verify.sh` green |
| **R9 Decks (last)** | new | Keep the C++ deck, build the Rust deck from it, keep the 2 policy decks. | `deck_text.py --check` clean |
| **R10 Hub** | hub | Add the new repo to the patterncatalyst hub (`books.yml`), cross-link both repos. | hub Pages build green |

## Risks

1. **CI time.** Cold Rust builds with tonic + rdkafka + OTel: estimate 3-6 minutes per workspace.
   R3 measures it before the bulk port.
2. **OTel crate churn.** 0.x crates bump together; pin all four and upgrade as a unit.
3. **flagd provider maturity** (70k recent downloads). OFREP-over-HTTP is the fallback.
4. **rdkafka static build** needs cmake in the builder and adds build time.
5. **Loss of the side-by-side GC comparison** in the new repo. Accepted: each repo stands alone
   (house rule: sites stand alone, no sibling cross-refs inside chapter prose; a single link on the
   index page is fine).
6. **Two repos drifting.** Shared prose (patterns, diagrams) will diverge. Accepted: after the
   split they are separate books. No sync tooling.

## Decisions needed before R0

1. Repo name (recommendation: `cloud-native-systems-patterns`).
2. Copy **with history** (recommended: keeps blame for shared prose; this repo is public, so
   nothing new is exposed) or a fresh single-commit start.
3. Go/no-go gate after R3, as above.
