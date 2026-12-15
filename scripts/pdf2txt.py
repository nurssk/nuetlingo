import sys, pathlib
from pypdf import PdfReader
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for p in sorted(src.glob("*.pdf")):
    r = PdfReader(str(p))
    txt = "\n".join(f"--- page {i+1} ---\n" + (pg.extract_text() or "") for i, pg in enumerate(r.pages))
    (out / (p.stem.replace(":", "_") + ".txt")).write_text(txt)
    print(p.name, len(txt))
