#!/usr/bin/env python3
"""Record upstream schemas and deliberate omissions alongside the normalized dictionary."""
import csv,io,json,zipfile,collections
import openpyxl
from normalize import RAW,OUT

def main():
 items=[]
 for source in ['fakecovid','electionrumors2022','monant_restricted']:
  for p in sorted((RAW/source).rglob('*.csv')):
   with p.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.reader(f);head=next(reader);count=sum(1 for _ in reader)
   items.append(dict(dataset=source,file=str(p.relative_to(RAW)),format='csv',columns=head,rows=count,normalized_source_included=source!='monant_restricted'))
 for p in sorted((RAW/'idir/fact_dataset').rglob('*.xlsx')):
  w=openpyxl.load_workbook(p,read_only=True,data_only=True)
  for s in w:
   it=s.iter_rows(values_only=True);header=next(it);items.append(dict(dataset='idir',file=str(p.relative_to(RAW)),sheet=s.title,format='xlsx',columns=[str(x).strip() if x is not None else None for x in header],rows=sum(1 for _ in it),adapter='fact_only/claim_debunking exported; FAQ and question-only stay local'))
  w.close()
 with zipfile.ZipFile(RAW/'pubhealth/PUBHEALTH.zip') as z:
  for path in z.namelist():
   if path.endswith('.tsv'):
    r=csv.reader(io.TextIOWrapper(z.open(path),encoding='utf-8'),delimiter='\t');head=next(r);items.append(dict(dataset='pubhealth',file='PUBHEALTH.zip!'+path,format='tsv',columns=head,rows=sum(1 for _ in r)))
 for p in [RAW/'averitec/data/train.json',RAW/'averitec/data/dev.json']:
  data=json.load(p.open());items.append(dict(dataset='averitec',file=str(p.relative_to(RAW)),format='json',columns=sorted({k for x in data for k in x}),rows=len(data)))
 data=json.load((RAW/'datacommons/claimreview.json').open());counts=collections.Counter();keys=set()
 for f in data['dataFeedElement']:
  it=f.get('item',[]);it=it if isinstance(it,list) else [it]
  for x in it:
   if isinstance(x,dict):counts[x.get('@type','unknown')]+=1;keys.update(x)
 items.append(dict(dataset='datacommons',format='schema.org DataFeed',types=dict(counts),columns=sorted(keys)))
 report={'files':items,'deliberate_omissions':{'datacommons':['MediaReview objects (media-verification task, not claim assertions)','null/missing claim text','publisher images/logos and social/profile media'], 'pubhealth':['main_text (full article body)'], 'fakecovid':['content_text (full article and scraper cruft)','older overlapping June release'], 'idir':['Question-only and FAQ sheets not asserted as reviewed claims'], 'averitec':['model assets and knowledge stores'], 'monant_restricted':['ALL data and normalized derivatives excluded from archive'], 'covidfact':['ALL data and normalized derivatives excluded pending clear license'], 'electionrumors2022':['tweet, source and domain tables unnecessary for seed claims'], 'linked_reviews':['full HTML/article bodies; metadata only exported']}}
 (OUT/'source_schema_inventory.json').write_text(json.dumps(report,indent=2)+'\n');print('Source schemas',len(items))
if __name__=='__main__':main()
