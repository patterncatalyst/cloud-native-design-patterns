#!/usr/bin/env python3
"""Static validation for the Jekyll site ("Validate before commit" in CLAUDE.md).

Checks _docs/*.md, _parts/*.md, _example_pages/*.md and index.html:

  1. front matter parses as YAML
  2. {% raw %} / {% endraw %} balance
  3. no `{{` outside raw blocks except legitimate Liquid output
  4. every codetabs include is followed by exactly len(langs) fenced blocks,
     and every langs entry is Spring Boot, Quarkus, .NET, Python or Go
  5. every excalidraw figure has assets/diagrams/<file>.svg and .excalidraw
  6. no positional terms in prose (outside code fences and inline code)

  7. no `podman` anywhere outside the historical plans
     (on by default; --allow-podman turns it off); lgtm-presentation/ is included
  8. no positional terms in lgtm-presentation/*.md and lgtm-presentation/text/*.md
  9. the stale-stack denylist (scripts/deck-denylist.json) over lgtm-presentation/text/*.md
 10. removed-stack: no name of the removed C++ stack (language, framework, library, tool)
     (scripts/removed-stack.json) anywhere in the reader-facing scan set, code fences
     included; allow entries match by exact path + line regex, and an entry that
     suppresses nothing is an error
 11. fenced code info strings in _docs, _parts, _example_pages and examples/**/*.md
     come from a language-neutral allowed set
 12. removed paths: no examples/*/cpp/ file, conanfile.py, conan.lock, conanfile.txt,
     conandata.yml, CMakeLists.txt, CMake preset files, vcpkg.json, C/C++ source or header
     files (.cpp .cc .cxx .hpp .hh .hxx .h) or lgtm-presentation/*Cpp* file anywhere in the tree

Optional: --allow-podman, --fail-on-warn, --report (rule 10 and 11 hits are printed
but do not fail), --self-test (rule 10/11 matchers against fixed strings).
Output is `path:line: message`. Exit 1 on errors.
Needs python3 stdlib and PyYAML.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE_GLOBS = ["_docs/*.md", "_parts/*.md", "_example_pages/*.md", "index.html"]

# Liquid output tags that Jekyll legitimately uses in these files. Anything
# else starting with `{{` is treated as an unguarded brace pair from code
# (Go composite literals, JSON) that Liquid would try to evaluate.
LIQUID_OK = re.compile(
    r"""\{\{-?\s*(?:
        (?:site|page|include|forloop|doc|part|part_docs|this_part|
           prev_\w+|next_\w+)\b      # variable families used in layouts/pages
      | content\b
      | ['"][^'"]*['"]\s*\|          # string literal piped to a filter
    )""",
    re.X,
)

# Positional language. CLAUDE.md: cross-reference the concept, not a position.
POSITIONAL = [
    ("above", re.compile(r"\babove\b", re.I)),
    ("below", re.compile(r"\bbelow\b", re.I)),
    ("next slide", re.compile(r"\bnext\s+slide\b", re.I)),
    ("previous slide", re.compile(r"\bprevious\s+slide\b", re.I)),
    ("previous section", re.compile(r"\bprevious\s+section\b", re.I)),
    ("following section", re.compile(r"\bfollowing\s+section\b", re.I)),
    ("see slide N", re.compile(r"\bsee\s+slide\s+\d+", re.I)),
    ("preceding", re.compile(r"\bpreceding\b", re.I)),
]

# Technical uses that are not document positions. Each is matched against the
# text right after the term (and a little before it) and suppresses the hit.
POSITIONAL_EXEMPT = [
    # numeric/threshold comparisons: "below 1024", "above 50%", "below zero"
    re.compile(r"\b(?:above|below)\s+(?:[$~<>]?\d|zero|the\s+(?:threshold|limit|cutoff|floor|ceiling))", re.I),
    # hyphenated compounds: "above-average"
    re.compile(r"\b(?:above|below)-\w+", re.I),
    # "at or above/below" a level, "above/below the line" in SLO text
    re.compile(r"\b(?:at\s+or|or)\s+(?:above|below)\b", re.I),
]

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})")
RAW_RE = re.compile(r"\{%-?\s*raw\s*-?%\}|\{%-?\s*endraw\s*-?%\}")
INCLUDE_RE = re.compile(r"\{%-?\s*include\s+([\w./-]+)(.*?)-?%\}", re.S)
ALLOWED_LANGS = {"Spring Boot", "Quarkus", ".NET", "Python", "Go"}
ATTR_RE = re.compile(r'(\w+)\s*=\s*"([^"]*)"')


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []  # --report mode: hits that do not fail the run

    def error(self, path: Path, line: int, msg: str) -> None:
        self.errors.append(f"{rel(path)}:{line}: {msg}")

    def warn(self, path: Path, line: int, msg: str) -> None:
        self.warnings.append(f"{rel(path)}:{line}: warning: {msg}")


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def split_front_matter(text: str) -> tuple[str | None, int]:
    """Return (front matter text or None, number of lines it occupies)."""
    if not text.startswith("---"):
        return None, 0
    m = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    if not m:
        return "", -1  # opened but never closed
    return m.group(1), m.group(0).count("\n")


def mask_raw(text: str, path: Path, rep: Report) -> str:
    """Blank out everything inside raw blocks (tags included), keeping newlines."""
    out = list(text)
    depth_start = None
    for m in RAW_RE.finditer(text):
        is_open = "endraw" not in m.group(0)
        if is_open:
            if depth_start is not None:
                rep.error(path, line_of(text, m.start()), "nested or repeated {% raw %} (previous one at line "
                          f"{line_of(text, depth_start)} is still open)")
                continue
            depth_start = m.start()
        else:
            if depth_start is None:
                rep.error(path, line_of(text, m.start()), "{% endraw %} without matching {% raw %}")
                continue
            for i in range(depth_start, m.end()):
                if out[i] != "\n":
                    out[i] = " "
            depth_start = None
    if depth_start is not None:
        rep.error(path, line_of(text, depth_start), "{% raw %} is never closed")
        for i in range(depth_start, len(text)):
            if out[i] != "\n":
                out[i] = " "
    return "".join(out)


def check_liquid_braces(masked: str, path: Path, rep: Report) -> None:
    for m in re.finditer(r"\{\{", masked):
        if not LIQUID_OK.match(masked, m.start()):
            snippet = masked[m.start():m.start() + 30].split("\n")[0]
            rep.error(path, line_of(masked, m.start()),
                      f"unguarded `{{{{` outside {{% raw %}}: {snippet!r}")


def fenced_regions(lines: list[str]) -> list[tuple[int, int]]:
    """(start, end) 0-based inclusive line indexes of each fenced block."""
    regions, i = [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if m:
            marker = m.group(2)
            j = i + 1
            while j < len(lines):
                c = FENCE.match(lines[j])
                if c and c.group(2)[0] == marker[0] and len(c.group(2)) >= len(marker) \
                        and lines[j].strip() == c.group(2):
                    break
                j += 1
            regions.append((i, min(j, len(lines) - 1)))
            i = j + 1
        else:
            i += 1
    return regions


def strip_raw_tags(text: str) -> str:
    """Blank only the raw/endraw tags (same offsets). Liquid emits the content of
    a raw block verbatim and drops the tags, so fenced blocks wrapped in
    {% raw %} are still ordinary blocks in the Markdown that kramdown sees."""
    return RAW_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def check_codetabs(masked: str, rendered: str, path: Path, rep: Report, fm_lines: int) -> None:
    """Mirror assets/js/codetabs.js: after the marker, absorb consecutive fenced
    blocks (blank lines between them are skipped) until prose appears. The count
    must equal the number of `|`-separated langs, because extra blocks would be
    left outside the tab group and missing ones would swallow the wrong content."""
    # `masked` finds real includes (those inside raw blocks are documentation);
    # `rendered` (raw tags only removed) is what the Markdown parser sees.
    lines = rendered.split("\n")
    regions = fenced_regions(lines)
    starts = {s: e for s, e in regions}
    for m in INCLUDE_RE.finditer(masked):
        if m.group(1) != "codetabs.html":
            continue
        attrs = dict(ATTR_RE.findall(m.group(2)))
        ln = line_of(masked, m.start())
        langs = [x.strip() for x in attrs.get("langs", "").split("|") if x.strip()]
        if not langs:
            rep.error(path, ln, "codetabs include has no langs=")
            continue
        end_line = line_of(masked, m.end() - 1)  # 1-based line holding the closing %}
        i, blocks = end_line, 0  # i is 0-based index of the line after the tag
        while i < len(lines):
            if not lines[i].strip():
                i += 1
            elif i in starts:
                blocks += 1
                i = starts[i] + 1
            else:
                break
        bad = [x for x in langs if x not in ALLOWED_LANGS]
        if bad:
            rep.error(path, ln, f"codetabs langs entry not allowed: {', '.join(bad)} "
                                f"(allowed: {', '.join(sorted(ALLOWED_LANGS))})")
        if blocks != len(langs):
            rep.error(path, ln, f"codetabs langs has {len(langs)} entries "
                                f"({'|'.join(langs)}) but {blocks} fenced block(s) follow")


def check_figures(masked: str, path: Path, rep: Report) -> None:
    captions: dict[str, int] = {}
    for m in INCLUDE_RE.finditer(masked):
        if m.group(1) != "excalidraw.html":
            continue
        attrs = dict(ATTR_RE.findall(m.group(2)))
        ln = line_of(masked, m.start())
        name = attrs.get("file")
        if not name:
            rep.error(path, ln, "excalidraw include has no file=")
            continue
        for ext in (".svg", ".excalidraw"):
            if not (ROOT / "assets" / "diagrams" / f"{name}{ext}").is_file():
                rep.error(path, ln, f"figure assets/diagrams/{name}{ext} is missing")
        if not attrs.get("alt"):
            rep.warn(path, ln, f"figure {name} has no alt text")
        cap = attrs.get("caption")
        if cap:
            if cap in captions:
                rep.warn(path, ln, f"duplicate figure caption {cap!r} (first at line {captions[cap]})")
            captions.setdefault(cap, ln)


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Prose lines: outside fenced code, outside Liquid tags, inline code removed."""
    # Blank Liquid tags in place (figure alt text and captions describe the
    # picture itself, e.g. "a band below reads ...", which is a visual layout and
    # not a cross-reference to other text), keeping the rest of the line.
    text = re.sub(r"\{%.*?%\}", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    lines = text.split("\n")
    skip = set()
    for s_, e_ in fenced_regions(lines):
        skip.update(range(s_, e_ + 1))
    out = []
    for i, line in enumerate(lines):
        if i in skip:
            continue
        line = re.sub(r"`[^`]*`", " ", line)          # inline code
        line = re.sub(r"<!--.*?-->", " ", line)       # html comments
        out.append((i + 1, line))
    return out


def check_positional(text: str, path: Path, rep: Report, fm_lines: int) -> None:
    for ln, line in prose_lines(text):
        if ln <= fm_lines:
            # front matter description/title are prose too, keep checking them
            pass
        for label, rx in POSITIONAL:
            for m in rx.finditer(line):
                ctx = line[max(0, m.start() - 4): m.end() + 20]
                if any(ex.search(ctx) for ex in POSITIONAL_EXEMPT):
                    continue
                rep.error(path, ln, f"positional term '{label}': ...{line.strip()[:100]}")


def check_file(path: Path, rep: Report) -> None:
    text = path.read_text(encoding="utf-8")
    fm, fm_lines = split_front_matter(text)
    if fm_lines == -1:
        rep.error(path, 1, "front matter opened with --- but never closed")
        fm_lines = 0
    elif fm is None:
        if path.suffix == ".md":
            rep.error(path, 1, "missing front matter")
    else:
        try:
            data = yaml.safe_load(fm)
            if not isinstance(data, dict):
                rep.error(path, 1, "front matter is not a mapping")
            elif "title" not in data and path.name != "index.html":
                rep.warn(path, 1, "front matter has no title")
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            rep.error(path, (mark.line + 2) if mark else 1, f"front matter does not parse: {exc}")
    masked = mask_raw(text, path, rep)
    check_liquid_braces(masked, path, rep)
    check_codetabs(masked, strip_raw_tags(text), path, rep, fm_lines)
    check_figures(masked, path, rep)
    check_positional(text, path, rep, fm_lines)


PODMAN_SKIP_DIRS = {"node_modules", ".git", "_site", ".bundle", "vendor"}
PODMAN_HISTORY = {
    "_plans/phase3-backlog.md",
    "_plans/qa-pass-r70.md",
    "_plans/second-pass-audit.md",
    "_plans/iteration-plan.md",
    "scripts/validate_site.py",
}
PODMAN_SCAN_ROOTS = ["examples", "assets/diagrams", "scripts", "_plans", "_docs", "lgtm-presentation",
                     "_parts", "_example_pages", ".github", "_includes", "_layouts"]
PODMAN_SCAN_SUFFIXES = {
    ".md", ".html", ".yml", ".yaml", ".py", ".sh", ".svg", ".excalidraw", ".json",
    # source and config files under examples/ and scripts/
    ".go", ".cs", ".java", ".rego", ".toml", ".properties", ".conf",
}
PODMAN_ROOT_FILES = ["_config.yml", "Gemfile"]


def check_podman(rep: Report, site_files: list[Path]) -> None:
    files = set(site_files)
    files.update(ROOT.glob("*.md"))
    files.update(ROOT.glob("*.html"))
    files.update(ROOT / name for name in PODMAN_ROOT_FILES if (ROOT / name).is_file())
    for sub in PODMAN_SCAN_ROOTS:
        base = ROOT / sub
        if base.is_dir():
            files.update(p for p in base.rglob("*") if p.is_file())
    for p in sorted(files):
        rel = p.relative_to(ROOT)
        if PODMAN_SKIP_DIRS & set(rel.parts) or rel.as_posix() in PODMAN_HISTORY:
            continue
        if p.suffix not in PODMAN_SCAN_SUFFIXES and p.name not in {"Containerfile", "Dockerfile", "Gemfile"} \
                and not p.name.startswith("Containerfile"):
            continue
        try:
            data = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        # A `dnf remove ...` command (with its backslash continuations) may name
        # the distribution's podman packages: removing them is the instruction.
        in_remove = False
        for i, line in enumerate(data.split("\n"), 1):
            if "dnf remove" in line:
                in_remove = True
            if in_remove:
                in_remove = line.rstrip().endswith("\\")
                continue
            if re.search(r"podman", line, re.I):
                rep.error(p, i, f"podman reference: {line.strip()[:100]}")


DECK_DENYLIST = ROOT / "scripts" / "deck-denylist.json"
DECK_MD_GLOBS = ["lgtm-presentation/*.md", "lgtm-presentation/text/*.md"]


def check_deck_markdown(rep: Report) -> None:
    """Positional language over the deck Markdown (text copies, companions, BUILD.md)."""
    for g in DECK_MD_GLOBS:
        for p in sorted(ROOT.glob(g)):
            check_positional(p.read_text(encoding="utf-8"), p, rep, 0)


def check_denylist(rep: Report) -> None:
    """Stale-stack denylist: every line of the deck text copies (code included).

    An entry is {id, regex, flags?, exempt?, files?, why}; a hit is an error unless the
    exemption matches the same line; `files` limits it to text copies whose name contains
    one of the given strings.
    """
    entries = json.loads(DECK_DENYLIST.read_text(encoding="utf-8"))
    rules = []
    for e in entries:
        fl = re.I if "i" in e.get("flags", "") else 0
        rules.append((e, re.compile(e["regex"], fl),
                      re.compile(e["exempt"], re.I) if e.get("exempt") else None))
    for p in sorted(ROOT.glob("lgtm-presentation/text/*.md")):
        for i, line in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            for e, rx, ex in rules:
                if e.get("files") and not any(k in p.name for k in e["files"]):
                    continue
                if rx.search(line) and not (ex and ex.search(line)):
                    rep.error(p, i, f"denylist [{e['id']}] {e['why']}: {line.strip()[:100]}")


REMOVED_STACK = ROOT / "scripts" / "removed-stack.json"
REMOVED_DIRS_SKIP = {"node_modules", ".git", "_site", ".bundle", "vendor", "build", ".cache", ".conan"}
# Paths (globs relative to ROOT) scanned by rule 10; Excalidraw files are parsed as JSON.
REMOVED_GLOBS = [
    "_docs/*", "_parts/*", "_example_pages/*", "_includes/*", "_layouts/*",
    "index.html", "README.md", "diagrams.html", "bibliography.md",
    "assets/js/*.js", "assets/diagrams/*.svg", "assets/diagrams/*.excalidraw",
    "examples/**/*.md", "examples/**/*.java", "examples/**/*.cs", "examples/**/*.py",
    "examples/**/*.go", "examples/**/*.sh", "examples/**/*.yaml", "examples/**/*.yml",
    "examples/**/*.properties", "examples/**/*.toml", "examples/**/Containerfile*",
    ".github/workflows/*.yml", "scripts/ci_changed_projects.py", "scripts/verify-matrix.sh",
    "lgtm-presentation/text/*.md", "_config.yml",
]
# Rule 11: language-neutral fence info strings (empty string = bare fence).
FENCE_LANGS = {
    "", "bash", "sh", "java", "csharp", "python", "go", "yaml", "json", "proto", "lua",
    "graphql", "http", "dockerfile", "properties", "sql", "text", "toml",
}
FENCE_GLOBS = ["_docs/*.md", "_parts/*.md", "_example_pages/*.md", "examples/**/*.md"]


def load_removed_stack() -> tuple[list[tuple[str, re.Pattern]], list[dict]]:
    cfg = json.loads(REMOVED_STACK.read_text(encoding="utf-8"))
    terms = [(t["id"], re.compile(t["regex"], re.I if "i" in t.get("flags", "") else 0))
             for t in cfg["terms"]]
    allow = []
    for a in cfg["allow"]:
        if any(c in a["path"] for c in "*?["):
            raise ValueError(f"removed-stack.json: allow path must be exact, not a glob: {a['path']}")
        if not a.get("terms"):
            raise ValueError(f"removed-stack.json: allow entry needs a non-empty terms list: {a['path']}")
        allow.append({"path": a["path"], "line": re.compile(a["line"]), "terms": set(a["terms"]),
                      "why": a["why"], "used": 0})
    return terms, allow


def removed_stack_files() -> list[Path]:
    seen: dict[Path, None] = {}
    for g in REMOVED_GLOBS:
        for p in sorted(ROOT.glob(g)):
            if p.is_file() and not (REMOVED_DIRS_SKIP & set(p.relative_to(ROOT).parts)):
                seen[p] = None
    return list(seen)


def excalidraw_lines(raw: str) -> list[tuple[int, str]]:
    """(line, text) for every element text/originalText, split on newlines."""
    raw_lines = raw.split("\n")
    out = []
    try:
        data = json.loads(raw)
    except ValueError:
        return list(enumerate(raw_lines, 1))  # not JSON: scan it as plain text
    for el in data.get("elements", []):
        for key in ("text", "originalText"):
            val = el.get(key)
            if not isinstance(val, str) or not val:
                continue
            for piece in val.split("\n"):
                ln = 1
                needle = json.dumps(piece, ensure_ascii=False)[1:-1][:40]
                for n, rl in enumerate(raw_lines, 1):
                    if needle and needle in rl:
                        ln = n
                        break
                out.append((ln, piece))
    return out


def term_hits(line: str, terms: list[tuple[str, re.Pattern]]) -> list[str]:
    return [tid for tid, rx in terms if rx.search(line)]


def check_removed_stack(rep: Report, report_only: bool) -> None:
    try:
        terms, allow = load_removed_stack()
    except (ValueError, KeyError, json.JSONDecodeError, re.error) as exc:
        rep.errors.append(f"scripts/removed-stack.json: {exc}")
        return
    sink = rep.notes if report_only else rep.errors
    for p in removed_stack_files():
        rp = p.relative_to(ROOT).as_posix()
        try:
            raw = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        lines = excalidraw_lines(raw) if p.suffix == ".excalidraw" else list(enumerate(raw.split("\n"), 1))
        seen = set()
        for ln, line in lines:
            ids = term_hits(line, terms)
            if not ids or (ln, line) in seen:
                continue
            seen.add((ln, line))
            remaining = set(ids)
            for a in allow:
                if a["path"] == rp and a["line"].search(line) and a["terms"] & remaining:
                    a["used"] += 1
                    remaining -= a["terms"]
            left = [t for t in ids if t in remaining]
            if left:
                sink.append(f"{rp}:{ln}: removed-stack [{', '.join(left)}]: {line.strip()[:110]}")
    for a in allow:
        if not a["used"]:
            rep.errors.append(f"scripts/removed-stack.json: stale allow entry matches nothing: "
                              f"{a['path']} /{a['line'].pattern}/ ({a['why']})")


def fence_info(line: str) -> str | None:
    """Info string of an opening fence line (first word), or None if not a fence."""
    m = FENCE.match(line)
    if not m:
        return None
    rest = line[m.end():].strip()
    if m.group(2)[0] == "`" and "`" in rest:
        return None  # inline code span such as ```x```, not a fence
    return rest.split()[0].lower() if rest else ""


def check_fence_languages(rep: Report, report_only: bool) -> None:
    sink = rep.notes if report_only else rep.errors
    files: dict[Path, None] = {}
    for g in FENCE_GLOBS:
        for p in sorted(ROOT.glob(g)):
            if p.is_file() and not (REMOVED_DIRS_SKIP & set(p.relative_to(ROOT).parts)):
                files[p] = None
    for p in files:
        try:
            lines = p.read_text(encoding="utf-8").split("\n")
        except (UnicodeDecodeError, OSError) as exc:
            rep.errors.append(f"{p.relative_to(ROOT).as_posix()}: unreadable: {exc}")
            continue
        for s_, _e in fenced_regions(lines):
            info = fence_info(lines[s_])
            if info is not None and info not in FENCE_LANGS:
                sink.append(f"{rel(p)}:{s_ + 1}: fence language {info!r} not allowed "
                            f"(allowed: {', '.join(sorted(x for x in FENCE_LANGS if x))})")


REMOVED_FILE_NAMES = {"conanfile.py", "conan.lock", "CMakeLists.txt", "CMakePresets.json",
                      "CMakeUserPresets.json", "conanfile.txt", "conandata.yml", "vcpkg.json"}
REMOVED_SUFFIXES = (".cpp", ".cc", ".cxx", ".c++", ".cppm", ".ixx", ".hpp", ".hh", ".hxx", ".h",
                    ".ipp", ".tpp", ".inl", ".cmake")


def removed_path_reason(rp: str) -> str | None:
    """Why a repo-relative posix path is a removed C++ artefact, or None."""
    parts = rp.split("/")
    name = parts[-1]
    if len(parts) >= 3 and parts[0] == "examples" and parts[2] == "cpp":
        return "files under examples/*/cpp/"
    if name in REMOVED_FILE_NAMES:
        return name
    if name.lower().endswith(REMOVED_SUFFIXES):
        return "C++ source file"
    if parts[0] == "lgtm-presentation" and "Cpp" in name:
        return "C++ deck artefact"
    return None


def check_removed_paths(rep: Report) -> None:
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--cached", "--others",
                        "--exclude-standard"], capture_output=True, text=True, check=False)
    files = r.stdout.splitlines() if r.returncode == 0 else [
        p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()]
    for rp in files:
        if (REMOVED_DIRS_SKIP | {".venv", ".gomodcache"}) & set(rp.split("/")):
            continue
        if not (ROOT / rp).exists():
            continue
        why = removed_path_reason(rp)
        if why:
            rep.errors.append(f"{rp}: removed path ({why}); C++ lives in the systems edition")


SELF_PATH_POSITIVE = ["examples/01-x/cpp/src/main.cpp", "examples/01-x/cpp/compose.yaml",
                      "examples/01-x/conanfile.py", "a/conan.lock", "a/CMakeLists.txt",
                      "src/x.hpp", "a/b.h", "a/b.cc", "a/b.cxx", "a/b.hh", "a/b.hxx",
                      "a/CMakePresets.json", "a/CMakeUserPresets.json", "a/conanfile.txt",
                      "a/conandata.yml", "a/vcpkg.json", "a/Main.CPP", "a/x.H", "a/m.cppm", "a/m.ixx", "a/t.ipp", "a/t.tpp", "a/t.inl", "a/x.c++",
                      "a/FindFoo.cmake", "lgtm-presentation/edits/Foo-Cpp.fix1.json",
                      "lgtm-presentation/Designing-Cloud-Native-APIs-Cpp.pptx"]
SELF_PATH_NEGATIVE = ["examples/01-x/go/main.go", "examples/01-x/python/app.py",
                      "_docs/01-x.md", "examples/cpp-notes.md", "foo.html", "x.hcl", "a/Main.HTML", "a/notes.include", "lgtm-presentation/BUILD.md"]

SELF_POSITIVE = [  # (term id, string that must hit)
    ("cpp-lang", "C++23 services"), ("cpp-lang", "modern c++ services"),
    ("cpp-lang", "g++ -O2 main"), ("cpp-lang", "clang++ -std=c++23"), ("libpq", "libpqxx wrapper"), ("cpp-word", "the cpp service"), ("drogon", "Drogon handler"),
    ("conan", "Conan 2 lock"), ("conan", "conanfile.py"), ("rdkafka-cpp", "rdkafka++ loop"),
    ("rdkafka-cpp", "RdKafka::Conf"), ("librdkafka", "librdkafka"), ("libpq", "libpq direct"),
    ("cppgraphqlgen", "cppgraphqlgen"), ("redis-plus-plus", "redis++ client"),
    ("redis-plus-plus", "redis-plus-plus"), ("jwt-cpp", "jwt-cpp"), ("boost-sml", "boost::sml"),
    ("boost-sml", "Boost.SML"), ("sol2", "sol2 binding"), ("spdlog", "spdlog sink"),
    ("gcc-toolset", "gcc-toolset-15"), ("cmake", "CMake 4"), ("cmake", "cmake preset"),
    ("cmakelists", "CMakeLists.txt"), ("raii", "RAII guard"), ("grpc-cpp", "grpc++ server"),
    ("otel-cpp", "opentelemetry-cpp"), ("coroutines", "co_await x"), ("coroutines", "co_return 1"),
    ("coroutines", "co_yield v"), ("std-ns", "std::string"), ("trantor", "Trantor loop"),
    ("cpp-file", "main.cpp"), ("cpp-file", "aggregation.hpp"),
]
SELF_NEGATIVE = ["for c := 0; c < n; c++ {", "\t\tc++", "c++;", "g++)", "Main.html", "cppcheck-free text", "c.cc.Invoke(ctx)", "abc++ is not it", "sixth", "standard", "five pillars", "stdin",
                 "the sixty-fourth", "Spring Boot, Quarkus, .NET, Python and Go"]
SELF_FENCE_POSITIVE = ["```cpp", "```c++", "  ```rust", "~~~cpp"]
SELF_FENCE_NEGATIVE = ["```java", "```csharp", "```go", "```python", "```bash", "```", "```text",
                       "````yaml", "```dockerfile"]


def allow_hits(rp: str, line: str, terms, allow) -> list[str]:
    """Term ids on a line that no allow entry covers (same logic as check_removed_stack)."""
    remaining = set(term_hits(line, terms))
    for a in allow:
        if a["path"] == rp and a["line"].search(line) and a["terms"] & remaining:
            remaining -= a["terms"]
    return sorted(remaining)


def allow_self_test(terms) -> list[str]:
    allow = [{"path": "x/a.sh", "line": re.compile(r"^PY=cmake # ok$"), "terms": {"cmake"}, "why": "t", "used": 0}]
    out = []
    if allow_hits("x/a.sh", "PY=cmake # ok", terms, allow):
        out.append("allow: an allowlisted term on an allowlisted line must pass")
    if allow_hits("x/a.sh", "PY=cmake # ok Drogon", terms, allow) != ["cmake", "drogon"]:
        out.append("allow: an anchored entry must not cover a longer line carrying another term")
    allow[0]["line"] = re.compile(r"PY=cmake")
    if allow_hits("x/a.sh", "PY=cmake with Drogon", terms, allow) != ["drogon"]:
        out.append("allow: an extra term on an allowlisted line must still fail")
    if allow_hits("x/dir/a.sh", "PY=cmake", terms, allow) != ["cmake"]:
        out.append("allow: a non-allowlisted path must not be covered")
    if allow_hits("x/a.sh.bak", "PY=cmake", terms, allow) != ["cmake"]:
        out.append("allow: a path that only shares a prefix must not be covered")
    return out


def self_test() -> int:
    terms, _ = load_removed_stack()
    failures = []
    by_id = dict(terms)
    for tid, s in SELF_POSITIVE:
        if tid not in by_id:
            failures.append(f"term id {tid!r} missing from removed-stack.json")
        elif not by_id[tid].search(s):
            failures.append(f"[{tid}] should hit: {s!r}")
    for s in SELF_NEGATIVE:
        h = term_hits(s, terms)
        if h:
            failures.append(f"should not hit {s!r}, hit {h}")
    for s in SELF_FENCE_POSITIVE:
        i = fence_info(s)
        if i is None or i in FENCE_LANGS:
            failures.append(f"fence should be rejected: {s!r}")
    for s in SELF_FENCE_NEGATIVE:
        i = fence_info(s)
        if i is None or i not in FENCE_LANGS:
            failures.append(f"fence should be accepted: {s!r}")
    failures += allow_self_test(terms)
    for rp in SELF_PATH_POSITIVE:
        if not removed_path_reason(rp):
            failures.append(f"removed path should be flagged: {rp!r}")
    for rp in SELF_PATH_NEGATIVE:
        if removed_path_reason(rp):
            failures.append(f"removed path should not be flagged: {rp!r}")
    ex = json.dumps({"elements": [{"text": "Drogon\nplain", "originalText": "Drogon\nplain"}],
                     "appState": {"note": "Conan"}})
    got = [t for _, t in excalidraw_lines(ex)]
    if "Drogon" not in got or any("Conan" in t for t in got):
        failures.append("excalidraw: element text must be scanned and other JSON values ignored")
    for f in failures:
        print(f"self-test FAIL: {f}")
    print(f"validate_site self-test: {len(failures)} failure(s)", file=sys.stderr)
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allow-podman", action="store_true",
                    help="skip the check that fails on any 'podman' reference (on by default)")
    ap.add_argument("--fail-on-warn", action="store_true", help="treat warnings as errors")
    ap.add_argument("--report", action="store_true",
                    help="print removed-stack and fence-language hits without failing on them")
    ap.add_argument("--self-test", action="store_true", help="check the rule 10/11 matchers and exit")
    args = ap.parse_args()
    if args.self_test:
        return self_test()

    files: list[Path] = []
    for g in SITE_GLOBS:
        files += sorted(ROOT.glob(g))
    rep = Report()
    for f in files:
        check_file(f, rep)
    if not args.allow_podman:
        check_podman(rep, files)
    check_deck_markdown(rep)
    check_denylist(rep)
    check_removed_stack(rep, args.report)
    check_fence_languages(rep, args.report)
    check_removed_paths(rep)

    for line in rep.errors + rep.warnings + rep.notes:
        print(line)
    if rep.notes:
        print(f"validate_site: report mode, {len(rep.notes)} rule 10/11 hit(s) not counted as errors",
              file=sys.stderr)
    failed = bool(rep.errors) or (args.fail_on_warn and bool(rep.warnings))
    print(f"validate_site: {len(files)} files, {len(rep.errors)} error(s), "
          f"{len(rep.warnings)} warning(s)", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
