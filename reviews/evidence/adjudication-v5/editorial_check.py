"""Check recorded edits, archived copies, PDF text and the read-only boundary.

Run with system Python and PyYAML. PDF extraction uses the desktop document
runtime, whose pypdf is independent of both the P0 and the test environments.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import re
import subprocess
import sys
import unicodedata

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PDF_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
LEDGER = ROOT / "reviews/evidence/v5/wording-edits-before-after.md"
PDF_FILES = {
    "README.md": "project-overview",
    "docs/p0-inflow-intervention.md": "p0-inflow-intervention",
    "docs/simulation-roadmap.md": "simulation-roadmap",
    "docs/distributed-predictive-ao-architecture.md": "distributed-predictive-ao-architecture",
    "research/array-site-literature-index.md": "array-site-literature-index",
}
PDF_PROBES = {
    "README.md": ("relative to the in-pupil control. The near-edge stations", "That short-lead ordering reflects"),
    "docs/p0-inflow-intervention.md": ("Share of array gain” divides", "Ratio to main-to-visible gain"),
    "docs/simulation-roadmap.md": ("against that same control. This population Wiener estimator", "That short-lead ordering reflects"),
    "docs/distributed-predictive-ao-architecture.md": ("especially Eqs. 1–3, 7–8 and 14", "§2B, Eq. 14"),
    "research/array-site-literature-index.md": ("around an ELT for preview of a few milliseconds", "It presented them as an alternative route"),
}


def quoted(section):
    return "\n".join(line[1:].removeprefix(" ") for line in section.splitlines() if line.startswith(">"))


def simple(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def main():
    seen = {}
    evidence = {}
    for section in re.split(r"^## ", LEDGER.read_text(), flags=re.M)[1:]:
        heading, body = section.split("\n", 1)
        ident, tail = heading.split(". ", 1)
        path = tail.split(",")[0].split()[0]
        current = seen.setdefault(path, (ROOT / path).read_text())
        if "**After**" in body:
            left, right = body.split("**After**")
            before, after = quoted(left), quoted(right)
        else:
            before = ""
            after = body.split("```yaml\n")[1].split("\n```")[0] if ident == "E13" else quoted(body)
        assert current.count(after) == 1, ident
        evidence[ident] = {"path": path, "after_exact_matches": 1,
                           "line": current[:current.index(after)].count("\n") + 1}
        if before:
            hits = []
            for archive in ("v4-review-candidate.zip", "v4-reviewed-documents.zip"):
                with ZipFile(ROOT / "reviews/evidence" / archive) as z:
                    if path in z.namelist() and before in z.read(path).decode():
                        hits.append(archive)
            evidence[ident]["archived_markdown_exact_before"] = hits
    pdf_check = {}
    extractor = ("from pypdf import PdfReader; import sys; "
                 "print(' '.join(page.extract_text() for page in PdfReader(sys.argv[1]).pages))")
    for path, name in PDF_FILES.items():
        file = ROOT / "output/pdf" / (name + ".pdf")
        parsed = simple(subprocess.check_output([PDF_PYTHON, "-B", "-c", extractor, file], text=True))
        old, new = PDF_PROBES[path]
        pdf_check[name] = {"old_probe": old, "new_probe": new,
                           "old_present": simple(old) in parsed, "new_present": simple(new) in parsed}
    config = "configs/examples/multi-ring.yaml"
    with ZipFile(ROOT / "reviews/evidence/v4-review-candidate.zip") as archive:
        yaml_matches = yaml.safe_load(archive.read(config)) == yaml.safe_load(seen[config])
    original = json.loads((HERE / "input-hashes.json").read_text())
    current_hashes = {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
                      for p in ROOT.rglob("*") if p.is_file() and not p.is_relative_to(HERE)
                      and p != ROOT / "reviews/adjudication-v5.md"}
    drift = {k: {"start_sha256": original.get(k), "current_sha256": current_hashes.get(k)}
             for k in sorted(original.keys() | current_hashes.keys()) if original.get(k) != current_hashes.get(k)}
    registered = json.loads((ROOT / "experiments/p0_inflow_results.json").read_text())
    assert all(current_hashes[k] == digest for k, digest in registered["source_sha256"].items())
    result = {"source_sha256_verified_against_p0_manifest": len(registered["source_sha256"]), "edits": evidence, "pdf_probes": pdf_check, "yaml_semantic_match_v4": yaml_matches,
              "original_file_count": len(original),
              "changed_removed_or_added_outside_allowed_paths": drift,
              "system_python": sys.version.split()[0], "pyyaml": yaml.__version__,
              "pypdf": subprocess.check_output([PDF_PYTHON, "-B", "-c",
                                                 "import pypdf;print(pypdf.__version__)"], text=True).strip()}
    (HERE / "editorial_check.json").write_text(json.dumps(result, indent=2) + "\n")
    assert yaml_matches and all(p["old_present"] and not p["new_present"] for p in pdf_check.values())


if __name__ == "__main__":
    main()
