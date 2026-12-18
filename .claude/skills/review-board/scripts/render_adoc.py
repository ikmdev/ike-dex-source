#!/usr/bin/env python3
"""Render a line range of a converted AsciiDoc file to the HTML the review board shows in its "Rendered" pane.

  python3 -I .claude/skills/review-board/scripts/render_adoc.py <topic.adoc> --lines 120-165 [--caption "text"] [--max-chars 60000]

Prints one JSON object, ready to be the item's `evidence.rendered`: {caption, html, l0, l1, blocks, truncated}.
Whole blocks are rendered (a table is never cut), so the range may widen to block boundaries (l0, l1 say how far).
Each block is wrapped in <div class="blk" data-l0 data-l1> so the board can mark the blocks that hold flagged lines.
Needs Asciidoctor (Homebrew: brew install asciidoctor); reads the file only, safe mode secure. The result goes into the
artifact database, never into the repository.
"""
import argparse, json, os, re, shutil, subprocess, sys

def ruby_and_gems():
    exe = shutil.which("asciidoctor")
    if not exe:
        sys.exit("asciidoctor is not installed (brew install asciidoctor)")
    wrapper = open(exe, encoding="utf-8", errors="replace").read(600)
    m = re.search(r'GEM_HOME="([^"]+)"', wrapper)
    env = dict(os.environ)
    if m:
        env["GEM_HOME"] = m.group(1)
    ruby = shutil.which("ruby", path="/opt/homebrew/opt/ruby/bin:" + os.environ.get("PATH", "")) or "ruby"
    return ruby, env

def main():
    a = argparse.ArgumentParser()
    a.add_argument("adoc"); a.add_argument("--lines", required=True, help="first-last, 1-based, in the converted file")
    a.add_argument("--caption", default="Rendered from the converted file"); a.add_argument("--max-chars", type=int, default=60000)
    o = a.parse_args()
    lo, hi = [int(v) for v in o.lines.split("-")]
    ruby, env = ruby_and_gems()
    here = os.path.dirname(os.path.abspath(__file__))
    p = subprocess.run([ruby, os.path.join(here, "render_adoc.rb"), o.adoc, str(lo), str(hi), str(o.max_chars)],
                       capture_output=True, text=True, env=env)
    if p.returncode != 0:
        sys.exit("render failed: " + p.stderr.strip()[-400:])
    d = json.loads(p.stdout.strip().splitlines()[-1])
    d["caption"] = o.caption
    print(json.dumps(d, ensure_ascii=False))

if __name__ == "__main__":
    main()
