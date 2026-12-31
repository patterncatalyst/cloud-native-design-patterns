# R2 plan: move C++ out of cloud-native-design-patterns (five-language edition)

Status: **APPROVED 2026-12-31**; all owner decisions at their recommendations, including leak hygiene fixed in R2. Steps S0, A1-A5, B1, B2 and C1 done; V1 and re-validation done, review APPROVE, all findings fixed; PR next. Planned by Opus against main e1e2c9b. Paths are relative to the repo root.

Baseline: `main` = e1e2c9b. All counts below were measured read-only on that tree.

## Inventory (evidence)

| Surface | Today | R2 action |
|---|---|---|
| `examples/*/cpp` | 251 tracked files in 18 examples (01-06, 11, 12, 16-19, 21, 22, 24-27). No example is C++-only: 09 and 28 have no language dirs and 30 is .NET-only, so there are still 21 examples afterwards. | delete |
| C++ files outside `cpp/` | 0 (`.cpp`/`.hpp`/`.h`/CMakeLists/conan* outside `/cpp/`: none) | n/a |
| k8s overlays | `examples/05-event-driven/k8s/overlays/{cpp,dotnet,go,python,quarkus,spring-boot}`. `lib.sh:15` has LANGS with cpp. `verify-matrix.sh:6`, `images.sh:6` ("6 languages x 3 = 18") and `README.md:41` say six. | delete `overlays/cpp`, fix the 4 lines |
| OpenShift | GC-only already. Only `openshift/README.md:15` says "(five languages, no C++)". | edit that one line, touch nothing else (the systems repo restores from e1e2c9b in R8, so history stays intact) |
| Codetabs | 58 groups of `Spring Boot\|Quarkus\|.NET\|Python\|C++\|Go` plus 1 five-lang group (Appendix S), on 26 pages. 55 ```` ```cpp ```` fences, all inside groups. 3 C++ slots use `lua` (22), `bash` (28) or `yaml` (31). Standalone raw guards wrap the C++ block at 09:130/150, 09:295/313 and 10:155/176. 12:680 has raw inside the fence. | filter by position |
| Prose outside fences | about 75 lines over 27 docs: 17 "each of the six languages" Build-run-observe lines, C++ list members (01:275, 04:265/284, 05:839, 06:43/202/280, 11:201-202, 18:422/787, 19:346-349, 21:240-252, 24:345), 22:189 alt "Lua in C++ and Go", 23-J:12/66, 28:72/80/81/258/279, 31:7/15/81/170/218/233/239, 32:23-24, glossary RAII row 29:135, 30-Q:182 "not six languages". Full list: the "six" plus C++ grep in Acceptance. | rewrite |
| Six/five wording | 116 lines match the acceptance regex (excluding `_plans`, `edits/`, cpp dirs, the Cpp text copy). One is a false positive to keep: the DotNet deck text, line 110, "Kubernetes gives you all six" (pillars). | 116 → 1 |
| Site shell | `index.html` (eyebrow, stat "6", two labels, section-sub), `_config.yml:9`, `README.md` (5, 16-17, 23, 64, copyright line 89), `diagrams.html:137,172`, `_includes/codetabs.html:11,25-26`, `_example_pages/index.md` (description, a C++ column in 4 tables, tree at line 93), `_example_pages/prerequisites.md` and `examples/PREREQUISITES.md` (C++ row and "C++ toolchain"), `examples/README.md` (24 hits: 18 table rows plus lines 77 and 81-85), `.gitattributes` (C++ lines, "largest of the six") | edit |
| Figures | `27-black-box` (generator `scripts/gen_27_diagrams.py`, `IMPLS` plus a 6-entry `starts`). `22-business-rule-routing` has no generator; the label "Lua in C++ and Go" is in the SVG, both Excalidraw fields and two alt texts. | regenerate / hand-edit |
| Decks | Delete the C++ deck, its text copy, 7 `edits/…Cpp*.json`, `png/{04-dual-write-outbox-cpp,22-business-rule-routing-cpp,22-hop-cost-cpp}.png` and `png/src/{22-business-rule-routing-cpp,22-hop-cost-cpp}.svg` (only Cpp edit files reference them). The five GC decks hold 14-17 matching lines each (13 string families common to all five, e.g. "all six languages", "for all six", "C++ 103 s", "a cold C++ build", "an HS256 JWT in Go and C++", "Python, C++ or Go", "six backends"). The Go deck also has "the same ruleset the C++ deck loads with sol2". All five embed `png/27-black-box.png`, which shows the C++ box: sldId 524 in Spring, 534 in DotNet, 520 in Quarkus, Python and Go, `shape_id` 6. | edit in place |
| CI | `examples.yml`: `changes.outputs.cpp`, the cpp job with its Conan cache, buildkit-cache-dance and prune (lines ~200-318), the cache-budget comment, 3 "see the cache note above the cpp job" pointers, the "(no C++)" comment in the k8s job, and `examples-ok.needs`. `ci_changed_projects.py`: cpp marker, `LANG_DIRS`, `cpp-context`, `is_recipe`. `scripts/verify-matrix.sh` LANGS. `content.yml`, `pages.yml` and `cache-cleanup.yml` are clean. | edit |
| CI selection | `ci_changed_projects.py --all` today: jvm 62, dotnet 32, go 31, python 32, cpp 31, compose 111, scripts 35, k8s 2 | afterwards: same without cpp, compose 93 |
| Ruleset | Active ruleset `main`, required contexts exactly `site`, `content-ok`, `examples-ok` (checked through the API). The summary job names do not change. | none |
| Actions cache | Usage is 0 entries / 0 bytes today; every `Linux-conan2-`, `conan-Linux-`, `maven-Linux-` and `go-Linux-` entry has aged out. | Conan deletion becomes an idempotent check |
| Tools | This repo already has `deck_edit.py`, `deck_text.py`, `deck_fit.py`, `deck_font.py`, `deck_render.sh` and `generate_diagram.py`, byte-identical to the systems repo. It lacks `codetabs_filter.py`, `removed-stack.json` and rules 10/11 in `validate_site.py`. The systems `validate_site.py` is a strict superset: its diff is additions only, and it adds `Report.notes`, which this copy lacks. | copy |
| `deck-denylist.json` | Entry `five-implementations` bans "five implementations/backends", so it would fail the new wording. 5 C++ entries (`modern-cpp-kafka`, `libpqxx`, `cxx-old-standard`, `gcc-old`, `cmake-old`). | flip / prune |
| Leak gate | Not installed in this repo (`.git/hooks` has no pre-push hook). The installed lgtm-host-scrub scanner flags files R2 must touch: 248-262 `home-path` hits per GC pptx (sandbox alt paths) plus `owner-name` on each title slide; `owner-name` on line 9 of every deck text copy and on `README.md:89`; `local-path` ×4 in `examples.yml` (the default Go module cache under the home directory). The vendored CI copy reports 0, so CI is green today, but the pre-push gate would block R2. | fix at source |
| Other | Repo description says "in six languages". No tags in either repo. Untracked: `.claude/` (with `settings.local.json`) and `Gemfile.lock`. | see decisions |

## Approach

1. **Scripted codetab cut.** Copy `scripts/codetabs_filter.py` from the systems repo and add a `--drop LANG` mode:
   - `--keep` and `--drop` are mutually exclusive and one is required.
   - Drop removes the block at the label's position, together with its leading blank run and the standalone raw lines that belong to it, and rewrites `langs` without the label.
   - Groups without the label are left alone (the Appendix S group).
   - `--verify-against REV` in drop mode asserts that each new group's blocks equal the old group's blocks minus the dropped one, byte for byte.
2. **Guard, same design as systems R1.** Take the systems `validate_site.py` as the base and retarget it:
   - `ALLOWED_LANGS` = {Spring Boot, Quarkus, .NET, Python, Go}.
   - `FENCE_LANGS` = {"", bash, sh, java, csharp, python, go, yaml, json, proto, lua, graphql, http, dockerfile, properties, sql, text, toml}, so `cpp` and `rust` are out.
   - New `scripts/removed-stack.json` with C++ terms. Each term gets an id and regex: `C\+\+`, `\bcpp\b`, `Drogon` (i), `\bConan\b|conanfile` (i), `rdkafka\+\+|RdKafka::`, `librdkafka`, `\blibpq\b`, `cppgraphqlgen`, `redis\+\+|redis-plus-plus`, `jwt-cpp`, `boost::sml|Boost\.SML`, `\bsol2\b`, `spdlog`, `gcc-toolset`, `\bCMake` (i), `CMakeLists`, `\bRAII\b`, `grpc\+\+`, `opentelemetry-cpp`, `co_await|co_return|co_yield`, `std::`, `\btrantor\b` (i), `\.(cpp|hpp)\b`.
   - Allow entries use an exact path, an anchored line regex, non-empty `terms` and a `why`. A stale entry fails.
   - `REMOVED_GLOBS` = the systems site set plus GC example sources and config: `examples/**/*.{java,cs,py,go,sh,yaml,yml,properties,toml}`, `examples/**/Containerfile*`, `examples/**/verify.sh`, `.github/workflows/*.yml`, `scripts/ci_changed_projects.py`, `scripts/verify-matrix.sh`, `lgtm-presentation/text/*.md`. `uv.lock` is excluded; the pre-check found 0 hits in GC sources except `k8s/lib.sh`, which R2 fixes.
   - New **rule 12, removed paths**: fail on any file under `examples/*/cpp/`, any `conanfile.py`, `conan.lock` or `CMakeLists.txt`, any `*.cpp` or `*.hpp`, or `lgtm-presentation/*Cpp*`. Skip-dirs as in rule 10.
   - Self-tests: positives for every C++ term; negatives "cppcheck-free text", "sixth", "standard", "five pillars"; fences: `cpp`, `c++` and `rust` rejected, `java`, `csharp`, `go` and `python` accepted.
   - `content.yml` gains a `python scripts/validate_site.py --self-test` step.
3. **Prose rule (R0 rule, mirrored).** Rewrite a sentence that:
   - (a) counts or enumerates the languages;
   - (b) presents C++ as on the page or runnable;
   - (c) is a C++-only conceptual aside (RAII, Drogon, rdkafka++ loop, co_return, "the C++ deadline"). Cut it; do not swap in a pointer, because reader pages stand alone.
   - Keep factual C/C++ comparisons inside .NET material (29-P "GCC or Clang", the P/Invoke list `libpq`, `librdkafka`, the DotNet deck "identical to C or C++"), allowlisted.
   - Cut the glossary RAII row, since no page uses the term after R2.
   - Link the sibling book only from `index.html` and `README.md`.
4. **Decks: edit slides, do not delete them.** Use one fix file per GC deck with exact `expect` counts, `replace_picture` for the new Figure O.3 PNG, and a title-slide brand via `set_text` addressed by `shape_id`. Never put the owner's name in a `find` string. Then run `host_ids.py scrub` on each pptx, then `deck_text.py --write`. Slide counts stay the same.
5. **Leak hygiene limited to touched files**, so the pre-push gate passes without a bypass.

Rejected alternatives, one line each:
- Hand-editing 58 groups: the raw guards and the lua/bash/yaml C++ slots make it error-prone, and the filter verifies byte-identity.
- A pointer to the sibling book in chapters: it breaks the stand-alone rule.
- Deleting multi-language deck slides: those slides cover all languages, so only strings and one picture change.
- Keeping `cpp` in `ci_changed_projects.py` "for later": it is dead code, and rule 12 is the guard.
- Extending `voice-scan` or `deck-denylist` for the guard: the scanner is vendored and skips fences, and the denylist covers decks only.
- Allowlisting the default Go module cache under the home directory in `.host-scrub.toml`: the gate reports any config change.
- `git push --no-verify`: that is the owner's call alone, and the hits can be fixed at source.
- A ghost "other implementation" box in Figure O.3: nothing else runs here.

## Steps

Branch `release/r02` from `main`. Commit after each step. Commit subjects follow Conventional Commits with scope `r2.0`, under 72 chars, with trailer `Assisted-by: Claude Code:<model>` and no Co-Authored-By. Stage explicit paths, never `git add -A` (untracked `.claude/` and `Gemfile.lock`). No worktrees.

| id | title | files | depends | group / executor |
|---|---|---|---|---|
| S0 | Checkpoint | Create the branch. Commit `_plans/rust-plan.md`, `_plans/gc-lts-upgrade-plan.md` and the new `_plans/r2-cpp-removal-plan.md`. Install the leak gate (`~/.claude/skills/lgtm-github/scripts/pre-push-leak-gate.sh install .`). Optionally add `Gemfile.lock` and `.claude/` to `.gitignore`. Record baselines: validator, codetab counts, `ci_changed_projects --all` counts, voice scan. | none | 0 / orchestrator |
| A1 | Tools | `scripts/codetabs_filter.py` (copy plus `--drop`); `scripts/validate_site.py` (systems base, retargeted, rule 12, self-tests); `scripts/removed-stack.json` with terms and an empty allow list; `.github/workflows/content.yml` self-test step. Output: `validate_site.py --report` hit list as the worklist for A2-A5, B1 and B2. | S0 | A / Sonnet-1 |
| A2 | Cut codetabs and example dirs | Run `codetabs_filter.py --drop C++` (default globs), then `--check --drop C++` and `--verify-against main --drop C++`. `git rm -r examples/*/cpp examples/05-event-driven/k8s/overlays/cpp`. | A1 | A / Sonnet-1 (sequential after A1) |
| A3 | CI and example tooling | `examples.yml`: drop the cpp output, job, Conan comment block and pointers; rewrite the cache-budget comment for Maven, Go, layers and Pages (typical about 1.0 GB); `examples-ok.needs`; the k8s job asserts minikube overlays == `dotnet go python quarkus spring-boot` (same form as the OpenShift assertion) and the "(no C++)" comment goes; move the Go module cache off the default Go module cache under the home directory with job `env: GOMODCACHE: ${{ github.workspace }}/.gomodcache` and the same `path:` in all 4 places. `scripts/ci_changed_projects.py`: drop the cpp kind, `cpp-context` and `is_recipe`; update the docstring. `scripts/verify-matrix.sh` LANGS. `examples/05-event-driven/k8s/{lib.sh,verify-matrix.sh,images.sh,README.md}`. `examples/05-event-driven/openshift/README.md:15` (text only). `.gitattributes`. | S0 | A / Sonnet-2 (parallel) |
| A5 | Figures and site shell | `gen_27_diagrams.py`: `IMPLS` five, `starts=[-10,-5,0,5,10]`, comment. Regenerate `27-black-box.{svg,excalidraw}` and confirm that `27-ci-gate` is unchanged or only reformatted. Render `lgtm-presentation/edits/png/27-black-box.png` with cairosvg 2.9.1 (S12 venv). Hand-edit `22-business-rule-routing.{svg,excalidraw}` ("Lua in Go"; both `text` and `originalText`; recompute width/x). `index.html`: eyebrow, stat 5, labels, section-sub, one sibling sentence linking https://patterncatalyst.github.io/cloud-native-design-patterns-systems/ titled "Cloud-Native Design Patterns in C++ and Rust". `README.md`: five languages, seven decks, sibling paragraph mirroring systems README:9-11, drop the parenthetical owner name on line 89. `_config.yml`, `diagrams.html:137,172`, `_includes/codetabs.html`, `_example_pages/{index,prerequisites}.md` (drop the C++ column in 4 tables), `examples/PREREQUISITES.md`, `examples/README.md`. | S0 | A / Sonnet-3 (parallel) |
| A4 | Decks | Deletions listed in the inventory. New `edits/Designing-Cloud-Native-APIs-{Spring.fix11,DotNet.fix11,Quarkus.fix9,Python.fix9,Go.fix7}.json`: replace ops for each family (dry-run first to fix `expect`), the Go sol2 line, `replace_picture` (sldId 524 / 534 / 520 / 520 / 520, `shape_id` 6), title-slide author `set_text` by `shape_id` with "PatternCatalyst". Apply with `deck_edit.py` from the venv outside the repo, then `host_ids.py scrub` on each pptx, then `deck_text.py --write` and `--check`. Render the edited slides plus the black-box slide with `deck_render.sh`, then `deck_fit.py`. `BUILD.md`: deck table, the "all six language decks" line becomes "every language deck at the time", C++ stack lines 80 and 98-102. `scripts/deck-denylist.json`: `five-implementations` becomes `six-implementations` (`\b(six\|6) (implementations\|backends)\b`, why "five language implementations since R2"); drop the 5 C++ entries. | A5 (the PNG only) | A / Sonnet-4 (starts once A5 has rendered the PNG) |
| B1 | Prose `_docs` 00-13 | Apply the prose rule to the A1 worklist lines in 00-13 (01, 02, 03, 04, 05, 06, 09, 11, 12, the 12 valet-key "Go and C++"). Keep list grammar and the voice rules (no em dashes, no rule-of-three, no positional language). | A2 | B / Sonnet-1 |
| B2 | Prose `_docs` 14-32 and glossary | 14, 16 (528, 558, 565), 17, 18 (422, 787, 863), 19, 21 (240-252, 329), 22 (alt 189 matches A5's label; 678), 23-J (12, 66), 24, 25, 26, 28 (description, heading "One collection, five backends", 80-81 alt and caption Figure O.3 "all five implementations", 258, 279), 29-glossary RAII row, 30-Q:182, 31 (7, 15, 81 tree, 170, 218, drop the C++ row at 233, 239), 32:23-24. | A2 | B / Sonnet-2 |
| C1 | Allowlist and records | Fill `removed-stack.json` allow entries for the residual legitimate lines only: the index and README sibling lines, `_docs/29-appendix-p-dotnet-on-linux.md:75`, and the DotNet deck text-copy lines for P/Invoke (×2) and "C or C++". Rewrite `CLAUDE.md`: what-this-is (five tabs, seven decks), current focus, CI cache (no Conan; keep the legacy-prefix delete loop and add `Linux-conan2-`), locked stacks (drop the C++ bullet, C++ logging, the C++ resilience note and the Conan lock note), codetabs convention `langs="Spring Boot\|Quarkus\|.NET\|Python\|Go"` with 5 blocks `java, java, csharp, python, go`, the removed-stack rule, the decks section, and the sibling edition. `_plans/modernization-plan.md`: F1-F3 moved to the systems repo, F5 becomes 93 targets. `_plans/verification-log.md`: R2 header note; do not rewrite the history. `_plans/rust-plan.md`: R2 status. Leave `gc-lts-upgrade-plan.md` as is. | A1-A5, B1, B2 | C / Sonnet-1 |
| V1 | Opus validation | All acceptance criteria, rendered spot-checks, the lgtm-professional-voice pass, an lgtm-idiomatic-review pass on the scripts only. Fix every nit, then re-validate. | C1 | D / Opus |
| P1 | Push and PR | `pre-push-leak-gate.sh scan .` clean, push, open the PR "refactor(r2.0): move C++ out, five-language edition", watch the three checks, squash-merge. Post-merge: main CI green; cache checks; `gh repo edit --description "Cloud-native API design patterns in five languages"`; Pages shows five tabs. | V1 | E / orchestrator (owner-gated) |

A1→A2→B1/B2 is the critical path. A3, A5 and A4 run beside it, and the file sets are disjoint: B owns `_docs` except for what A2's filter writes; A5 owns site-shell files and `assets/`; A4 owns `lgtm-presentation/` and `deck-denylist.json`; A3 owns CI and `examples/05` scripts.

## Acceptance criteria (V1)

- `grep -rhoE 'include codetabs.html langs="[^"]*"' _docs | sort | uniq -c` gives exactly `59 …langs="Spring Boot|Quarkus|.NET|Python|Go"`, over 26 pages.
- `grep -rnE '^\s*(```|~~~)cpp' _docs _example_pages | wc -l` gives 0.
- `codetabs_filter.py --check --drop C++` exits 0; `--verify-against main --drop C++` exits 1 with exactly one line, `_docs/22-appendix-i-l7-routing.md: group 1 differs`, by design: the Go `orders_rules.lua` tab in `_docs/22-appendix-i-l7-routing.md`, whose comment lost its "SAME externalised DSL" referent (the B2 comment rewrite). Any other difference fails.
- `git ls-files examples | grep -c '/cpp/'` gives 0 (was 251). `ls examples/05-event-driven/k8s/overlays` gives `dotnet go python quarkus spring-boot`.
- `git ls-files | grep -E '(^|/)(conanfile\.py|conan\.lock|CMakeLists\.txt)$|\.(cpp|hpp|h)$|Cpp' | grep -v '^_plans/'` gives 0.
- `python3 scripts/ci_changed_projects.py --all | jq -c 'with_entries(.value|=length)'` gives `{"jvm":62,"dotnet":32,"go":31,"python":32,"compose":93,"scripts":35,"k8s":2}` (no `cpp` key).
- `grep -nE 'cpp|[Cc]onan|C\+\+|buildkit-cache-dance|~/go' .github/workflows/*.yml` gives 0.
- `git grep -nIiE '\bsix[ -](languages?|implementations|backends|stacks)\b|\b(all|each of the) six\b|\bnot six\b|six-language|\b6 languages' -- . ':(exclude)_plans' ':(exclude)lgtm-presentation/edits'` gives exactly 1 line, the DotNet deck text-copy line about the six pillars (`lgtm-presentation/text/Designing-Cloud-Native-APIs-DotNet.md:108`, "all six" properties, unrelated to languages). The denylist regex in `scripts/deck-denylist.json` (id `stale-impl-count`) does not match this grep. Baseline is 116.
- `python3 scripts/validate_site.py` gives 0 errors and 0 warnings (rules 10, 11 and 12 active, no stale allow entries). `--self-test` gives 0 failures. `--report` gives no hits outside the allow list.
- `scripts/voice-scan.sh` gives 0 ban-tier hits; watch-tier hits on changed lines are reviewed.
- `python3 scripts/deck_text.py --check` is ok; `ls lgtm-presentation/*.pptx | wc -l` gives 7; `ls lgtm-presentation/text | grep -c Cpp` gives 0.
- Each GC text copy matches 0 for `C\+\+|sol2` except the allowlisted DotNet lines. Slide counts are unchanged (Spring 285, Quarkus 281, DotNet 312, Python 281, Go 281).
- `deck_fit.py` reports no overflow on the rendered edited slides. The black-box slide shows five boxes at the correct aspect.
- `python3 ~/.claude/skills/lgtm-host-scrub/scripts/host_ids.py check --repo .` gives 0 hits in every file R2 changed (the five pptx, the text copies, `README.md`, `examples.yml`). `pre-push-leak-gate.sh scan .` is clean with no override. `python3 scripts/host_ids.py check` (the vendored CI copy) gives 0.
- `bundle exec jekyll build` exits 0 (fallback: the `ruby:3.3` container). Internal links: 0 missing. Rendered spot-check shows five tabs, raw content intact, on 09, 10, 12, 22, 28 and 31, plus the Appendix S five-tab group.
- `kubectl kustomize --load-restrictor LoadRestrictionsNone` of each of the 5 overlays passes `kubeconform -strict -kubernetes-version 1.36.5`. `shellcheck` is clean on changed `.sh` files. `actionlint` is clean if it is installed.
- PR: `site`, `content-ok` and `examples-ok` are green. Expect the full matrix, because `examples.yml` and the selector changed: 62 + 32 + 31 + 32 + 93 compose on cold caches.
- After merge: main green. `gh cache list --key Linux-conan2- --json id --jq length` gives 0 and the same for `conan-Linux-`. If anything appears, delete it with the CLAUDE.md per-key loop, never `--all`. `maven-Linux-` and `go-Linux-` each give 1 after warm-maven and warm-go. Ruleset contexts are still `site`, `content-ok`, `examples-ok`.
- Live site: the hero says five languages and the index links the systems edition.

## Risks and how to detect them

1. **Filter mangling at the raw-guard sites** (09, 10) or the non-cpp C++ slots (22 lua, 28 bash, 31 yaml). Detect with `--verify-against`, the validator's raw-balance and block-count checks, and the rendered spot-check.
2. **Leak gate blocks the push** (pptx alt paths, title-slide owner name, text copies, README:89, the default Go module cache under the home directory). Detect with `host_ids.py check` on touched files during A3, A4 and A5, and the gate `scan` before P1.
3. **Long CI on cold caches** (0 entries now; full selection). Expected and owner-accepted in kind. warm-maven and warm-go repopulate on main.
4. **`deck_edit` count drift** between decks. Dry-run every file; `expect` must match exactly.
5. **Picture aspect:** Figure O.3 loses a row. Detect with `deck_render` plus `deck_fit` on the black-box slide; resize with `resize_shape` if needed.
6. **Denylist conflict on "five implementations".** Flipped in A4; the validator catches it if missed.
7. **Guard false positives** (`cpp` in a URL, `CMake` in casing, `std::` in Rust-free text). Detect with self-test negatives and A1's `--report` run before enforcement.
8. **Broken list grammar or voice** after dropping C++ from enumerations. Detect with the voice scan and an Opus read of every B diff.
9. **Collateral damage to OpenShift material.** Only `openshift/README.md:15` and `_docs/32:23-24` change; R8 restores from e1e2c9b regardless.
10. **Accidental commit of `.claude/settings.local.json` or `Gemfile.lock`.** Use explicit staging (or the optional `.gitignore`), plus `git status` before every commit.
11. **Parallel executor collisions.** Disjoint ownership table; B waits for A2.
12. **External surfaces still saying "six"** (repo description, the patterncatalyst hub `books.yml`). The description is fixed in P1; the hub belongs to rust-plan R10.

## Owner decisions (recommended default first)

1. **Sibling link:** one sentence in the `index.html` "What this tutorial is" section plus a README paragraph mirroring the systems README, both allowlisted. Default: yes.
2. **Figure O.3:** five boxes, no ghost. Default: five.
3. **C++ conceptual asides** (RAII, Drogon, rdkafka++ loop, co_return, glossary RAII row): cut, with no pointer to the sibling book. Default: cut.
4. **Keep factual C/C++ references inside .NET material** (29-P P/Invoke list and GCC/Clang, DotNet deck "C or C++"), allowlisted. Default: keep.
5. **Gate-driven hygiene in R2:**
   - brand the five GC deck title slides "PatternCatalyst" and scrub their alt paths;
   - drop the personal-name parenthetical from README's copyright line;
   - move the CI Go module cache to the workspace.
   - `LICENSE-docs.md` is not touched, so the gate does not see it.

   Default: yes to all of these, and leave `LICENSE-docs.md` for a later host-scrub pass.
6. **Repo description:** update it to "five languages" after the merge. Default: yes.
7. **`.gitignore`:** add `Gemfile.lock` and `.claude/` in S0. Default: yes.
8. **Release tag:** none, since neither repo has tags so far. Default: no tag.
9. **`_plans/s12-manifest/*Cpp*`:** keep as history (plans are unpublished). Default: keep.
10. **Back-porting `--drop` and rule 12 to the systems repo:** later, in a separate PR. Default: later.

### Critical Files for Implementation
- <systems-repo>/scripts/codetabs_filter.py (copy here, then add `--drop`)
- <systems-repo>/scripts/validate_site.py and <systems-repo>/scripts/removed-stack.json (guard base, retargeted to C++ terms plus rule 12)
- .github/workflows/examples.yml and scripts/ci_changed_projects.py
- scripts/gen_27_diagrams.py, scripts/deck_edit.py, scripts/deck-denylist.json
- CLAUDE.md