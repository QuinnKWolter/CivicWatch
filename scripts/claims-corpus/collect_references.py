#!/usr/bin/env python3
"""Retrieve bounded linked review metadata; never crawl full sites or hydrate social posts."""
import collect, json, re, hashlib, concurrent.futures
from bs4 import BeautifulSoup
from urllib.parse import urlsplit,urlunsplit,urljoin
root=collect.ROOT; old=json.loads((root/'collection_manifest.json').read_text()); links=[]; narratives=[]
for source,file in [('avaaz','anti_protest.html'),('politifact_jan6','roundup.html'),('factcheck_blm','archive.html')]:
 soup=BeautifulSoup((collect.RAW/source/file).read_text(),'html.parser')
 if source=='avaaz':
  for table in soup.select('table')[:1]:
   for tr in table.select('tr'):
    cells=tr.find_all('td')
    if len(cells)<2:continue
    narrative=cells[0].get_text(' ',strip=True);narrative=re.sub(r'\[.*?\]','',narrative).strip()
    reviews=[a['href'] for a in cells[1].select('a[href]')]
    if narrative and reviews:narratives.append({'narrative':narrative,'review_urls':reviews,'source_url':'https://secure.avaaz.org/campaign/en/anti_protest_disinformation/'})
  anchors=soup.select('table td a[href]')
 elif source=='politifact_jan6':
  body=soup.select_one('.m-textblock') or soup.find('article')
  anchors=body.select('a[href]') if body else []
 else:
  body=soup.find('main') or soup
  anchors=body.select('h2 a[href], h3 a[href]')
 for a in anchors:
  u=urljoin('https://www.politifact.com' if source=='politifact_jan6' else 'https://www.factcheck.org',a['href']);q=urlsplit(u);u=urlunsplit((q.scheme,q.netloc,q.path,'',''))
  if any(x in u for x in ['/fact-check/','/factchecks/','factcheck.org/202','factcheck.afp.com','reuters.com/article','leadstories.com/hoax-alert']):links.append({'url':u,'discovered_from':source,'anchor':a.get_text(' ',strip=True)})
unique={x['url']:x for x in links};(root/'reference_links.json').write_text(json.dumps(list(unique.values()),indent=2));(root/'upstream/avaaz/narratives.json').write_text(json.dumps(narratives,indent=2))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(lambda x:collect.fetch('linked_reviews',hashlib.sha256(x['url'].encode()).hexdigest()[:20]+'.html',x['url'],'reference'),unique.values()))
(root/'collection_manifest.json').write_text(json.dumps(old+collect.MANIFEST,indent=2)+'\n')
print('Narratives',len(narratives),'review URLs',len(unique))
