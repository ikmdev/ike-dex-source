---
name: review-board
description: Put conversion problems and OCR value checks for a batch of devices on a Claude artifact review board, with the PDF page and highlights beside the converted text, so the user can open each question's evidence from a link. Use only when the user chose the review board (ingest-document asks), or asks to set up, update or use a review board.
argument-hint: <batch name, or the board url when one exists>
---

A review board is one Claude artifact per batch of devices. The page is a fixed template (`template/index.html`); the items live in the artifact's database and the pictures are uploaded assets, so every ingest session of the batch can add its own items without republishing the page. The user opens an item from a link in the question and sees the PDF page with numbered highlight boxes on the left. On the right, the converted AsciiDoc rendered by Asciidoctor is on top and the AsciiDoc source lines are below, both flagged with the same numbers as the boxes (a table row or block in the rendered view, a line in the source). Clicking a rendered block or row scrolls the source to its lines. The user answers in the session. The board only shows evidence; every decision is still asked with `AskUserQuestion`.

**Only on the user's choice.** `ingest-document` asks the user whether to use a board. Do not set one up or write items otherwise. If the artifact tools (`publish_files`, `declare_capabilities`, `upload_asset`, `db_write`) are not available in this session, say so and ask the questions in the session as usual, naming the PDF page and converted lines.

**Orchestrator, once per batch.**
1. `publish_files` with `template/index.html` as `index.html`, title `Conversion review board <batch>`, icon `review`. Publish first, then `declare_capabilities` with `{"db":{}, "assets":{}}` (the base_version is the publish result's version).
2. `db_write` the document `meta/batch` with `{title, subtitle}`.
3. Give every session the artifact slug and url. Never edit the template per batch; fix the template here, then republish it to existing boards with `edit_version` if the change matters.

**Session, for every converter issue or OCR value it will ask about.**
1. Make the pictures with the converter's Python, from the repo root, writing to scratch outside the repo:
   `../ike-dex-docs/utilities/.venv/bin/python .claude/skills/review-board/scripts/review_item.py <pdf> <page> <out.png> --box "<text on the line>|<n>|bad" [--rect "x0,y0,x1,y1|<n>|kind"] [--crop x0,y0,x1,y1 --crop-out crop.png]`.
   It renders the page and prints the highlight boxes in percent of the page. Use `--rect` (PDF points, origin top left) for scans or when no text line matches. Use a crop for small text and for every OCR value.
2. Render the same part of the converted topic: `python3 -I .claude/skills/review-board/scripts/render_adoc.py <topic.adoc> --lines <first>-<last> > rendered.json` (needs Asciidoctor, `brew install asciidoctor`; safe mode, reads the file only). Use the same range as `evidence.converted.lines`, widened to whole blocks (the output says how far, `l0`/`l1`). It prints `{caption, html, l0, l1, blocks, truncated}`; put it in `evidence.rendered`. Images show as a "[picture: …]" placeholder. Tables are marked by row when they have no nested tables.
3. `upload_asset` the PNGs to the board; keep each `opaque_id`.
4. `db_write` one document `items/<id>`. Ids are ASCII letters, digits and hyphens: `<device-short>-<doc>-<nn>` (for example `bd-sum-01`). Fields:
   - `id`, `order`, `status` ("open"), `kind` (converter, ocr, gudid, other), `severity` (low, med, high), `batch`
   - `deviceDI`, `deviceName`, `docKey` (gudid, summary, decision, ifu), `docLabel`, `page` (PDF page, from 1), `title` (what is wrong, one line)
   - `question`: the exact text you will ask; `options`: `[{label, confidence (percent), basis, recommended}]`, mirroring the question's options
   - `evidence.pdf`: `{id: <asset opaque_id>, caption, boxes: [{x,y,w,h in percent, n, kind: bad|ok|note}]}`; optional `evidence.crop`: `{id, caption}`
   - `evidence.converted`: `{caption, file, lines: [{n, t, flag: bad|ok|note, k: marker}]}`, at most about 45 lines, each cut to 150 characters, `n` the line number in the converted file; the board shows it as the AsciiDoc source pane
   - `evidence.rendered`: the output of `render_adoc.py` (step 2); the board marks the blocks or table rows that contain the `flag`ged lines of `evidence.converted.lines`, with their `k` markers. Without it the rendered pane says no preview was attached
   - optional `evidence.candidates`: `[{source, text, mark, confidence}]`: the readings of an OCR value (text layer, each engine, the reading from the page image)
   - `notes`: `[{n, kind, t}]`, numbered like the boxes and markers
   Write items before you ask, up to 50 per `db_write`, one write at a time, 2 seconds apart.
5. Put the link in the question: `Open item <id> at <board url>#<id>`, then say which boxes or markers to compare. Keep the plain `#<id>` form (letters, digits, hyphens only); the page opens that item.
6. After the user answers, `db_write` a merge with `status: "answered"` and `answer: {choice, note}` (needs the document's `ifVersion`). Answered items drop out of the sidebar unless the user turns on Show resolved.

**Rules.**
- Items hold only content that is in the PDF and the converter output. The rendered HTML is shown in a sandboxed shadow root after DOMPurify; links, images and styles in it are removed. No names, paths, e-mail addresses or project details of the people doing the work.
- Confidence percentages follow the ingest rules: nothing you did not read in the document, the file metadata or the tracker is above 80%.
- A board is private to its owner. Sharing is the user's choice from the artifact page; say so if a colleague needs it.
- Do not put scans in the topics because they are on the board. The board's images are review evidence only.
