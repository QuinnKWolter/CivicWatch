#!/usr/bin/env python3
"""Package only an explicitly curated release directory, never upstream or local data."""
import datetime,hashlib,json,os,pathlib,shutil,zipfile
BASE=pathlib.Path(__file__).resolve().parents[2];ROOT=pathlib.Path(os.environ.get('CIVICWATCH_CORPUS_ROOT',BASE/'datasets/claims-corpus'));OUT=ROOT/'release'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 report=json.loads((OUT/'validation.json').read_text())
 if not report['passed']:raise RuntimeError('Refusing to package failed validation')
 scripts=OUT/'scripts/claims-corpus';scripts.mkdir(parents=True,exist_ok=True)
 for p in (BASE/'scripts/claims-corpus').rglob('*'):
  if p.is_file() and p.suffix in ['.py','.md','.txt','.json'] and '__pycache__' not in p.parts:
   target=scripts/p.relative_to(BASE/'scripts/claims-corpus');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
 files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='CHECKSUMS.sha256')
 if any(p.is_symlink() for p in files):raise RuntimeError('Symlink in payload')
 if any(p.name.endswith('.part') or '__pycache__' in p.parts or 'local' in p.relative_to(OUT).parts or 'upstream' in p.relative_to(OUT).parts for p in files):raise RuntimeError('Unexpected raw/temp content')
 with (OUT/'CHECKSUMS.sha256').open('w') as f:
  for p in files:f.write(sha(p)+'  '+p.relative_to(OUT).as_posix()+'\n')
 artifacts=ROOT/'artifacts';artifacts.mkdir(exist_ok=True);path=artifacts/'civicwatch-claims-corpus-v1.1.zip';prefix='civicwatch-claims-corpus-v1.1'
 with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for p in sorted(OUT.rglob('*')):
   if p.is_file():z.write(p,prefix+'/'+p.relative_to(OUT).as_posix())
 with zipfile.ZipFile(path) as z:
  bad=z.testzip()
  if bad:raise RuntimeError('ZIP CRC failed: '+bad)
  entries=z.namelist()
 digest=sha(path);(artifacts/(path.name+'.sha256')).write_text(digest+'  '+path.name+'\n')
 summary=dict(archive=path.name,bytes=path.stat().st_size,sha256=digest,files=len(entries),zip_crc_check='passed',corpus=report['counts'])
 (artifacts/'ARCHIVE_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
