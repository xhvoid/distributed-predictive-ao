"""Regenerate the five project PDFs in output/pdf from their Markdown sources.

The original PDFs were written with ReportLab by a script that is not in the project.
This renderer reproduces their layout (A4, Arial, running header and footer, teal links,
relative ``file:`` link targets) with a different toolchain:

  1. Markdown -> HTML with mistune 3 (this interpreter);
  2. HTML -> PDF with headless Google Chrome and CSS paged media;
  3. link targets and metadata rewritten with pypdf, run in a second interpreter.

Usage (from anywhere):
  python3 -B render_pdfs.py <project_root> <out_dir> --pypdf-python <python with pypdf>
                            [--chrome <path>] [--date "13 November 2026"]

Writes <out_dir>/<name>.pdf for each document, plus <out_dir>/html/ with the intermediate
HTML. It never writes into the project unless <out_dir> points there.
"""
import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

DOCS = [
    ("README.md", "project-overview", "Project overview"),
    ("docs/distributed-predictive-ao-architecture.md", "distributed-predictive-ao-architecture",
     "Development specification"),
    ("docs/simulation-roadmap.md", "simulation-roadmap", "Simulation roadmap"),
    ("docs/p0-inflow-intervention.md", "p0-inflow-intervention", "P0 incoming-signal experiment"),
    ("research/array-site-literature-index.md", "array-site-literature-index", "Literature index"),
]
# Markdown sources that have a PDF counterpart in output/pdf; links to them point at the PDF.
PDF_COUNTERPART = {src: name for src, name, _ in DOCS}
PDF_COUNTERPART.update({
    "research/distributed-sensing-weather-ocean.md": "distributed-sensing-weather-ocean",
    "reviews/independent-v3-review.md": "independent-v3-review",
    "reviews/independent-v4-review.md": "independent-v4-review",
})
SITE = "DISTRIBUTED UPWIND WAVEFRONT SENSING"
PLACEHOLDER_PDF = "https://dpao.invalid/pdf/"    # -> file:<name>.pdf (sibling in output/pdf)
PLACEHOLDER_ROOT = "https://dpao.invalid/root/"  # -> file:../../<project path>

CSS = r"""
@page {
  size: A4;
  margin: 17mm 16mm 16mm 16mm;
  @top-left { content: "%(site)s"; font: 7.5pt Arial, sans-serif; letter-spacing: 0.02em; color: #2b6670;
              vertical-align: bottom; padding-bottom: 2.2mm; border-bottom: 0.6pt solid #c5cfd3; }
  @top-center { content: ""; vertical-align: bottom; padding-bottom: 2.2mm; border-bottom: 0.6pt solid #c5cfd3; }
  @top-right { content: "%(short)s"; font: 7.5pt Arial, sans-serif; color: #2b6670;
               vertical-align: bottom; padding-bottom: 2.2mm; border-bottom: 0.6pt solid #c5cfd3; }
  @bottom-left { content: "%(date)s"; font: 7.5pt Arial, sans-serif; color: #5b6a70;
                 vertical-align: top; padding-top: 2.2mm; border-top: 0.6pt solid #c5cfd3; }
  @bottom-center { content: ""; vertical-align: top; padding-top: 2.2mm; border-top: 0.6pt solid #c5cfd3; }
  @bottom-right { content: counter(page); font: 7.5pt Arial, sans-serif; color: #5b6a70;
                  vertical-align: top; padding-top: 2.2mm; border-top: 0.6pt solid #c5cfd3; }
}
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Arial, "Arial Unicode MS", "Helvetica Neue", sans-serif; font-size: 9.6pt;
       line-height: 1.42; color: #1f2427; margin: 0 1mm; }
h1, h2, h3, h4 { color: #1d2e35; font-weight: bold; break-after: avoid; line-height: 1.2; }
h1 { font-size: 21pt; margin: 2mm 0 4mm; }
h2 { font-size: 14pt; margin: 7mm 0 2.5mm; }
h3 { font-size: 11.5pt; margin: 5mm 0 2mm; }
h4 { font-size: 10pt; margin: 4mm 0 1.5mm; }
p { margin: 0 0 2.6mm; orphans: 3; widows: 3; }
a { color: #0d6b75; text-decoration: none; }
strong { color: #1a2226; }
ul, ol { margin: 0 0 2.6mm; padding-left: 6mm; }
li { margin: 0 0 1mm; }
li > p { margin-bottom: 1mm; }
code { font-family: "Courier New", monospace; font-size: 0.92em; }
pre { font-family: "Courier New", monospace; font-size: 8pt; line-height: 1.3; background: #f3f6f7;
      border: 0.5pt solid #dbe3e6; padding: 2.2mm 2.6mm; white-space: pre-wrap; overflow-wrap: anywhere;
      break-inside: avoid; margin: 0 0 2.6mm; }
pre code { font-size: inherit; }
table { width: 100%%; border-collapse: collapse; font-size: 8.4pt; line-height: 1.32; margin: 1mm 0 3.2mm; }
thead { display: table-header-group; }
th { background: #dce7eb; color: #1d2e35; text-align: left; font-weight: bold; }
th, td { padding: 1.6mm 1.8mm; vertical-align: top; overflow-wrap: break-word; }
td a { overflow-wrap: anywhere; }
th:first-child, td:first-child { min-width: 13mm; }
tbody tr:nth-child(even) td { background: #f3f6f7; }
tr { break-inside: avoid; }
img { max-width: 100%%; display: block; margin: 1mm auto 3mm; break-inside: avoid; }
p:has(> img:only-child) { break-inside: avoid; }
blockquote { margin: 0 0 2.6mm; padding-left: 3mm; border-left: 1.5pt solid #c5cfd3; color: #3a464b; }
hr { border: none; border-top: 0.6pt solid #c5cfd3; margin: 4mm 0; }
"""


def rewrite_target(url, doc_dir, root):
    """Map a link or image target in a source document to its PDF form."""
    raw = html.unescape(url)
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw) or raw.startswith("#"):
        return url, None
    path, _, frag = raw.partition("#")
    if not path:
        return url, None
    target = (doc_dir / path).resolve()
    try:
        rel = PurePosixPath(target.relative_to(root.resolve()).as_posix())
    except ValueError:
        return url, None
    if str(rel) in PDF_COUNTERPART:
        return html.escape(PLACEHOLDER_PDF + PDF_COUNTERPART[str(rel)] + ".pdf", quote=True), target
    suffix = ("#" + frag) if frag else ""
    return html.escape(PLACEHOLDER_ROOT + str(rel) + suffix, quote=True), target


def to_html(src_path, root, short, date):
    import mistune  # only the rendering interpreter needs it

    text = src_path.read_text()
    md = mistune.create_markdown(escape=True, plugins=["table", "strikethrough", "url"])
    body = md(text)
    doc_dir = src_path.parent
    missing = []

    def fix_href(m):
        new, target = rewrite_target(m.group(1), doc_dir, root)
        if target is not None and not target.exists():
            missing.append(str(target))
        return f'href="{new}"'

    def fix_src(m):
        raw = html.unescape(m.group(1))
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
            return m.group(0)
        target = (doc_dir / raw).resolve()
        if not target.exists():
            missing.append(str(target))
        return f'src="{html.escape(target.as_uri(), quote=True)}"'

    body = re.sub(r'href="([^"]*)"', fix_href, body)
    body = re.sub(r'src="([^"]*)"', fix_src, body)
    title = f"{short} | Distributed Upwind Wavefront Sensing"
    css = CSS % {"site": SITE, "short": short, "date": date}
    page = (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(title)}</title><style>{css}</style></head><body>{body}</body></html>")
    return page, title, missing


def fix_pdf(pdf_in, pdf_out, title, source):
    """Run inside the pypdf interpreter: rewrite placeholder link targets, set metadata."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, TextStringObject

    writer = PdfWriter(clone_from=PdfReader(pdf_in))
    counts = {"pdf": 0, "root": 0, "external": 0}
    for page in writer.pages:
        for ref in page.get("/Annots", []) or []:
            annot = ref.get_object()
            action = annot.get("/A")
            if annot.get("/Subtype") != "/Link" or action is None:
                continue
            action = action.get_object()
            uri = action.get("/URI")
            if uri is None:
                continue
            uri = str(uri)
            if uri.startswith(PLACEHOLDER_PDF):
                new, key = "file:" + uri[len(PLACEHOLDER_PDF):], "pdf"
            elif uri.startswith(PLACEHOLDER_ROOT):
                new, key = "file:../../" + uri[len(PLACEHOLDER_ROOT):], "root"
            else:
                counts["external"] += 1
                continue
            action[NameObject("/URI")] = TextStringObject(new)
            counts[key] += 1
    writer.add_metadata({"/Title": title, "/Subject": f"Rendered from {source}"})
    with open(pdf_out, "wb") as fh:
        writer.write(fh)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("out_dir")
    ap.add_argument("--pypdf-python", required=True)
    ap.add_argument("--chrome", default="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    ap.add_argument("--date", default="13 November 2026")
    ap.add_argument("--fix", nargs=4, metavar=("IN", "OUT", "TITLE", "SOURCE"), help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.fix:
        print(json.dumps(fix_pdf(*args.fix)))
        return

    root = Path(args.root).resolve()
    out = Path(args.out_dir).resolve()
    (out / "html").mkdir(parents=True, exist_ok=True)
    report = {}
    with tempfile.TemporaryDirectory() as profile:
        for src, name, short in DOCS:
            page, title, missing = to_html(root / src, root, short, args.date)
            if missing:
                sys.exit(f"{src}: missing link or image targets: {missing}")
            html_path = out / "html" / f"{name}.html"
            html_path.write_text(page)
            raw_pdf = out / "html" / f"{name}.chrome.pdf"
            subprocess.run([args.chrome, "--headless", "--disable-gpu", "--no-first-run",
                            "--no-default-browser-check", f"--user-data-dir={profile}",
                            "--allow-file-access-from-files", "--no-pdf-header-footer",
                            "--virtual-time-budget=15000", f"--print-to-pdf={raw_pdf}",
                            html_path.as_uri()], check=True, capture_output=True)
            res = subprocess.run([args.pypdf_python, "-B", "-I", str(Path(__file__).resolve()), ".", ".",
                                  "--pypdf-python", "-", "--fix", str(raw_pdf), str(out / f"{name}.pdf"),
                                  title, src], check=True, capture_output=True, text=True)
            report[name] = {"source": src, "title": title, "links": json.loads(res.stdout)}
            raw_pdf.unlink()
            print(name, report[name]["links"])
    (out / "html" / "render_report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
