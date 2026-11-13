"""Check exact edit matches, YAML semantics, regenerated PDF probes and input drift."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import re
import subprocess
import unicodedata
import yaml

here = Path(__file__).resolve().parent
root = here.parents[2]
ledger = (here.parent/'v5/wording-edits-before-after.md').read_text()
body = {m[1]:m[2] for m in re.finditer(r'^## ([ER]\d+)\b([^\n]*\n[\s\S]*?)(?=^## [RE]\d+|^# Round 2|\Z)',ledger,re.M)}
paths = ['README.md']*3+['docs/p0-inflow-intervention.md']*5+['docs/simulation-roadmap.md',
        'docs/distributed-predictive-ao-architecture.md']+['research/array-site-literature-index.md']*2+[
            'configs/examples/multi-ring.yaml','README.md']
checks={}
for i, file in enumerate(paths, 1):
    key=('E' if i in (5,10) else 'R')+str(i)
    text=body[key].split('**After**', 1)[1]
    if i==13:
        after=text.split('```yaml\n',1)[1].split('\n```',1)[0]
    else:
        after='\n'.join(v[1:].removeprefix(' ') for v in text.splitlines() if v.startswith('>'))
    if key=='R3':  # R14 superseded only the link label in the R3 passage.
        after=after.replace('[Printable experiment report (predates this wording)]','[Printable experiment report]')
    current=(root/file).read_text()
    checks[key]={'path':file,'count':current.count(after),'line':current[:current.index(after)].count('\n')+1 if after in current else None}
    assert after and checks[key]['count']==1, (key,after)
cfg=paths[-2]
with ZipFile(here.parent/'v4-review-candidate.zip') as archive:
    same=yaml.safe_load((root/cfg).read_text()) == yaml.safe_load(archive.read(cfg))
assert same
manifest = json.loads((here.parent/'v5/superseded-pdfs/manifest.json').read_text())
pdf_python=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'
probes={'project-overview':'spatial scoring rule','simulation-roadmap':'spatial scoring rule',
        'p0-inflow-intervention':'oracle instrument','distributed-predictive-ao-architecture':'§2B, Eq. 14',
        'array-site-literature-index':'no performance simulation'}
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
pdfs={}
for name, probe in probes.items():
    file=root/'output/pdf'/(name+'.pdf')
    old=here.parent/'v5/superseded-pdfs'/file.name
    parsed=subprocess.check_output([pdf_python,'-B','-c','from pypdf import PdfReader;import sys;print(" ".join(p.extract_text() for p in PdfReader(sys.argv[1]).pages))',file],text=True)
    norm=' '.join(unicodedata.normalize('NFKC',parsed).split())
    k=str(file.relative_to(root))
    pdfs[name]={'old_hash_matches':digest(old)==manifest['files'][k]['sha256'],
                'new_hash_matches':digest(file)==manifest['replaced_by'][k]['sha256'],
                'new_text_probe':probe,'found':probe.lower() in norm.lower()}
inputs=json.loads((here/'inputs.sha256.json').read_text())
current={str(p.relative_to(root)):digest(p) for p in root.rglob('*') if p.is_file() and not p.is_relative_to(here)
         and p!=root/'reviews/adjudication-v5-r2.md'}
out={'edits':checks,'yaml_semantic_equal_to_v4':same,'pdfs':pdfs,'inputs_at_start':len(inputs),'inputs_at_close':len(current),
     'outside_review_differences':{k:{'initial':inputs.get(k),'closing':current.get(k)}
         for k in sorted(current.keys() | inputs.keys()) if inputs.get(k)!=current.get(k)},
     'review_source_identity':{k:v for k,v in current.items() if k.startswith('reviews/independent-v5') or k=='reviews/adjudication-prompt-v5.md'}}
(here/'documents.json').write_text(json.dumps(out,indent=2)+'\n')
