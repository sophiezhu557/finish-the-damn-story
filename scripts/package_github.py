"""Allowlist-only shareable repository archive; never include user data."""
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]
FILES=['README.md','PUBLISH.md','.gitignore','index.html','server.py','launch.py','test_app.py','启动写完助手.command']
FILES += [str(p.relative_to(ROOT)) for directory in ['docs','web','scripts','.github/workflows'] for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc',)]
OUT=ROOT/'release'/'write-finish-github.zip'
OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED) as z:
    for name in sorted(set(FILES)): z.write(ROOT/name,'write-finish/'+name)
print(OUT)
