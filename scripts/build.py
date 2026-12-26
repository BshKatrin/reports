#!/usr/bin/env python3
"""Build a dependency-free report directory and verify every copied PDF."""
import hashlib
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def main():
    reports = json.loads((ROOT / "reports.json").read_text())
    seen = set()
    groups = {}
    for report in reports:
        relative = report["path"]
        if relative in seen or ".." in Path(relative).parts or Path(relative).is_absolute():
            raise ValueError(f"Invalid or repeated report path: {relative}")
        seen.add(relative)
        data = (DOCS / relative).read_bytes()
        if not data.startswith(b"%PDF-"):
            raise ValueError(f"Not a PDF: {relative}")
        if len(data) != report["bytes"] or hashlib.sha256(data).hexdigest() != report["sha256"]:
            raise ValueError(f"PDF differs from its recorded source copy: {relative}")
        groups.setdefault(report["year"], {}).setdefault(report["title"], []).append(report)

    sections = []
    for year in sorted(groups, reverse=True):
        rows = []
        for title, documents in groups[year].items():
            first = documents[0]
            links = []
            for document in documents:
                kind = document["kind"].lower()
                label = "Slides" if "slides" in kind or "presentation" in kind else "Report"
                detail = f'{document["pages"]} pages, {document["bytes"] / 1_000_000:.2f} MB'
                links.append(
                    f'<a href="{escape(document["path"])}" title="PDF, {detail}" '
                    f'aria-label="Read {escape(title)} {label.lower()} (PDF, {detail})">'
                    f'<svg aria-hidden="true"><use href="#file"/></svg>{label}</a>'
                )
            repository = first["source_repository"]
            source_label = "Source (private repository)" if first.get("source_private", first["id"] == "wine") else "Source repository"
            rows.append(f'''          <article>
            <details>
              <summary><span>{escape(title)}</span></summary>
              <div class="extra">
                <p>{escape(first["description"])}</p>
                <p>{escape(first["authors"])}</p>
                <a href="https://github.com/{escape(repository)}">{source_label}</a>
              </div>
            </details>
            <div class="documents">{"".join(links)}</div>
          </article>''')
        heading = escape(year) or "Earlier"
        sections.append(
            f'      <section aria-label="{heading}">\n        <h2>{heading}</h2>\n'
            '        <div class="projects">\n' + "\n".join(rows) + '\n        </div>\n      </section>'
        )

    html = '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Reports | Kat</title>
  <meta name="description" content="Research reports and presentations by Ekaterina Bogush and collaborators, covering machine learning, NLP and data science.">
  <link rel="canonical" href="https://reports.ekat.world/">
  <link rel="stylesheet" href="assets/style.css">
</head>
<body>
  <a class="skip" href="#reports">Skip to reports</a>
  <svg aria-hidden="true" width="0" height="0" style="position:absolute">
    <symbol id="file" viewBox="0 0 18 20">
      <path d="M3 1.5h7l5 5v12H3zM10 1.5v5h5M6 10h6M6 13h5" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linejoin="round"/>
    </symbol>
  </svg>
  <div class="page">
    <header><a class="brand" href="https://ekat.world/">ekat<span>.world</span></a><a href="https://github.com/BshKatrin">GitHub</a></header>
    <main id="reports">
      <div class="intro"><h1>Reports &amp; presentations</h1><p>Research by Ekaterina Bogush and collaborators.</p></div>
SECTIONS
    </main>
  </div>
</body>
</html>
'''.replace("SECTIONS", "\n".join(sections))
    (DOCS / "index.html").write_text(html)
    print(f"Verified {len(reports)} exact PDF copies and built docs/index.html.")


if __name__ == "__main__":
    main()
