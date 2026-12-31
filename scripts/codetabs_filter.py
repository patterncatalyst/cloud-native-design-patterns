#!/usr/bin/env python3
"""Keep one language in every `{% include codetabs.html langs="A|B|..." %}` group.

For each codetabs marker outside {% raw %} regions the script absorbs the next
N fenced blocks (N = number of `|`-separated langs, blank lines between them
skipped), keeps the block at the position of the kept label, deletes the
others, and rewrites the marker to `langs="<keep>"`. The block is chosen by
POSITION, not by its info string, so a slot whose fence says `lua` or `yaml`
is still kept when it sits under the kept label.

A standalone `{% raw %}` line right before a fence, or `{% endraw %}` right
after one, belongs to that block. Raw tags inline on fence lines stay with it.

With `--drop LANG` the opposite happens: the block at LANG's position is removed
together with its leading blank run and the standalone raw/endraw lines that wrap
it, and `langs` is rewritten without the label. Groups that lack the label are left
alone. `--keep` and `--drop` are mutually exclusive.

Usage:
  codetabs_filter.py --keep C++ [paths...]        rewrite in place
  codetabs_filter.py --drop C++ [paths...]        remove one language everywhere
  codetabs_filter.py --check ... [paths...]       exit 1 if anything would change
  codetabs_filter.py --verify-against <git-rev> ...
                                                  keep mode: each kept block must equal
                                                  the matching block in that revision;
                                                  drop mode: each group's remaining blocks
                                                  must equal the old group's minus the
                                                  dropped one, byte for byte

With no paths the default site globs are used (_docs, _example_pages, _parts,
index.html). The script is idempotent and reusable to drop a language from any
Jekyll site built on the codetabs include. Exit 2 on a group lacking the kept
label. Imports helpers from validate_site.py, so it needs PyYAML.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_site as vs  # noqa: E402

ROOT = vs.ROOT
RAW_OPEN_LINE = re.compile(r"^\s*\{%-?\s*raw\s*-?%\}\s*$")
RAW_CLOSE_LINE = re.compile(r"^\s*\{%-?\s*endraw\s*-?%\}\s*$")


class FilterError(Exception):
    pass


def find_groups(text: str, path: Path):
    """Return (orig_lines, groups). Each group: dict with marker line span,
    langs list, and blocks as (start, end) 0-based inclusive original-line ranges
    (extended over adjacent standalone raw/endraw lines) plus fence-only ranges."""
    rep = vs.Report()
    masked = vs.mask_raw(text, path, rep)
    if rep.errors:
        raise FilterError("; ".join(rep.errors))
    rendered = vs.strip_raw_tags(text)
    orig = text.split("\n")
    rl = rendered.split("\n")
    starts = {s: e for s, e in vs.fenced_regions(rl)}
    groups = []
    for m in vs.INCLUDE_RE.finditer(masked):
        if m.group(1) != "codetabs.html":
            continue
        attrs = dict(vs.ATTR_RE.findall(m.group(2)))
        langs = [x.strip() for x in attrs.get("langs", "").split("|") if x.strip()]
        first = vs.line_of(masked, m.start())
        last = vs.line_of(masked, m.end() - 1)
        i, blocks = last, []  # i: 0-based index of line after the tag
        while i < len(rl) and len(blocks) < len(langs):
            if not rl[i].strip():
                i += 1
            elif i in starts:
                s, e = i, starts[i]
                bs, be = s, e
                if s > 0 and RAW_OPEN_LINE.match(orig[s - 1]):
                    bs = s - 1
                if e + 1 < len(orig) and RAW_CLOSE_LINE.match(orig[e + 1]):
                    be = e + 1
                blocks.append({"fence": (s, e), "full": (bs, be)})
                i = be + 1
            else:
                break
        groups.append({"first": first - 1, "last": last - 1, "langs": langs,
                       "blocks": blocks, "line": first})
    return orig, groups


def filter_text(text: str, path: Path, keep: str) -> str:
    orig, groups = find_groups(text, path)
    lines = list(orig)
    for g in reversed(groups):
        langs = g["langs"]
        if keep not in langs:
            raise FilterError(f"{vs.rel(path)}:{g['line']}: group langs "
                              f"{'|'.join(langs)} lacks {keep!r}")
        if langs == [keep]:
            continue
        if len(g["blocks"]) != len(langs):
            raise FilterError(f"{vs.rel(path)}:{g['line']}: expected {len(langs)} "
                              f"blocks, found {len(g['blocks'])}")
        k = langs.index(keep)
        # delete dropped blocks (with their leading blank run), bottom to top
        for idx in reversed(range(len(langs))):
            if idx == k:
                continue
            bs, be = g["blocks"][idx]["full"]
            prev_end = g["blocks"][idx - 1]["full"][1] if idx > 0 else g["last"]
            del lines[prev_end + 1:be + 1]
        span = "\n".join(lines[g["first"]:g["last"] + 1])
        span = re.sub(r'langs\s*=\s*"[^"]*"', f'langs="{keep}"', span, count=1)
        lines[g["first"]:g["last"] + 1] = span.split("\n")
    return "\n".join(lines)


def drop_text(text: str, path: Path, drop: str) -> str:
    orig, groups = find_groups(text, path)
    lines = list(orig)
    for g in reversed(groups):
        langs = g["langs"]
        if drop not in langs:
            continue
        if langs == [drop]:
            raise FilterError(f"{vs.rel(path)}:{g['line']}: group holds only {drop!r}")
        if len(g["blocks"]) != len(langs):
            raise FilterError(f"{vs.rel(path)}:{g['line']}: expected {len(langs)} "
                              f"blocks, found {len(g['blocks'])}")
        idx = langs.index(drop)
        be = g["blocks"][idx]["full"][1]
        prev_end = g["blocks"][idx - 1]["full"][1] if idx > 0 else g["last"]
        del lines[prev_end + 1:be + 1]
        rest = "|".join(x for x in langs if x != drop)
        span = "\n".join(lines[g["first"]:g["last"] + 1])
        span = re.sub(r'langs\s*=\s*"[^"]*"', f'langs="{rest}"', span, count=1)
        lines[g["first"]:g["last"] + 1] = span.split("\n")
    return "\n".join(lines)


def group_blocks(text: str, path: Path) -> list[tuple[list[str], list[str]]]:
    """(langs, fence texts) for every group."""
    orig, groups = find_groups(text, path)
    return [(g["langs"], ["\n".join(orig[b["fence"][0]:b["fence"][1] + 1]) for b in g["blocks"]])
            for g in groups]


def drop_verify(old: str, new: str, path: Path, drop: str) -> list[str]:
    og, ng = group_blocks(old, path), group_blocks(new, path)
    if len(og) != len(ng):
        return [f"{vs.rel(path)}: group count {len(ng)} != {len(og)}"]
    errs = []
    for n, ((ol, ob), (nl, nb)) in enumerate(zip(og, ng, strict=True), 1):
        exp_l = [x for x in ol if x != drop]
        exp_b = [b for x, b in zip(ol, ob, strict=True) if x != drop]
        if nl != exp_l or nb != exp_b:
            errs.append(f"{vs.rel(path)}: group {n} differs from {drop!r}-less original")
    return errs


def default_paths() -> list[Path]:
    out: list[Path] = []
    for pat in vs.SITE_GLOBS:
        out.extend(sorted(ROOT.glob(pat)))
    return out


def kept_blocks(text: str, path: Path, keep: str) -> list[str]:
    orig, groups = find_groups(text, path)
    out = []
    for g in groups:
        if keep not in g["langs"]:
            raise FilterError(f"{vs.rel(path)}:{g['line']}: no {keep!r} in group")
        s, e = g["blocks"][g["langs"].index(keep)]["fence"]
        out.append("\n".join(orig[s:e + 1]))
    return out


def git_show(rev: str, path: Path) -> str | None:
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:{vs.rel(path)}"],
                       capture_output=True, text=True, check=False)
    return r.stdout if r.returncode == 0 else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--keep")
    ap.add_argument("--drop")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--verify-against", metavar="REV")
    a = ap.parse_args()
    if a.keep and a.drop:
        ap.error("--keep and --drop are mutually exclusive")
    if not a.keep and not a.drop:
        ap.error("one of --keep or --drop is required")
    paths = [p if p.is_absolute() else Path.cwd() / p for p in a.paths] or default_paths()
    bad = 0
    try:
        for p in paths:
            text = p.read_text(encoding="utf-8")
            if a.verify_against:
                old = git_show(a.verify_against, p)
                if old is None:
                    continue
                if a.drop:
                    errs = drop_verify(old, text, p, a.drop)
                    for e in errs:
                        print(e)
                    bad = 1 if errs else bad
                    continue
                if kept_blocks(old, p, a.keep) != kept_blocks(text, p, a.keep):
                    print(f"{vs.rel(p)}: kept blocks differ from {a.verify_against}")
                    bad = 1
                continue
            new = drop_text(text, p, a.drop) if a.drop else filter_text(text, p, a.keep)
            if new != text:
                if a.check:
                    print(f"{vs.rel(p)}: would change")
                    bad = 1
                else:
                    p.write_text(new, encoding="utf-8")
                    print(f"filtered {vs.rel(p)}")
    except FilterError as exc:
        print(exc, file=sys.stderr)
        return 2
    return bad


if __name__ == "__main__":
    sys.exit(main())
