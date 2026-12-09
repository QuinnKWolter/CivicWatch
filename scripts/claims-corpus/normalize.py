#!/usr/bin/env python3
"""Normalize source assertions without rewriting claims, guessing stance, or merging paraphrases."""
import collections,csv,datetime,hashlib,html,io,json,os,pathlib,re,unicodedata,zipfile
csv.field_size_limit(16*1024*1024)
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
from bs4 import BeautifulSoup
import openpyxl
from dateutil import parser as dateparser
ROOT=pathlib.Path(os.environ.get('CIVICWATCH_CORPUS_ROOT',pathlib.Path(__file__).resolve().parents[2]/'datasets/claims-corpus')); RAW=ROOT/'upstream';OUT=ROOT/'release';OUT.mkdir(exist_ok=True)
ISSUES_PATH=pathlib.Path(__file__).parent/'refinement/verified_issues.json'
VERIFIED_ISSUES=json.loads(ISSUES_PATH.read_text()).get('record_quarantine',[]) if ISSUES_PATH.exists() else []
NOW=json.loads((ROOT/'collection_manifest.json').read_text())[0]['retrieved_at']; RECORDS=[];EVIDENCE=[];REJECTED=[]
SOURCE_RULES={
 'datacommons':('CC-BY (collection; see publisher terms)','shareable'),
 'idir':('GPL-3.0 (repository declaration)','shareable'),
 'pubhealth':('MIT (repository declaration)','shareable'),
 'averitec':('CC-BY-NC-4.0 (author-hosted release card)','noncommercial'),
 'fakecovid':('CC0-1.0 (repository declaration)','shareable'),
 'electionrumors2022':('CC-BY-SA-4.0 (Zenodo record)','shareable'),
 'claimskg':('CC-BY-NC-SA-4.0; research purposes only','noncommercial'),
 'avaaz':('Publisher copyright; reference index only','reference_only'),
 'linked_reviews':('Publisher copyright; reference index only','reference_only'),
 'covidfact':('Unspecified dataset license','local_only'),
 'monant_restricted':('Research only; no redistribution outside access request','local_only')}
PATTERNS={
 'covid_vaccine_health':r'\b(?:covid(?:[- ]?19)?|coronavirus|sars[- ]?cov[- ]?2|vaccin\w*|immuniz\w*|immunis\w*|autism|mrna|pfizer|moderna|astrazeneca|vaers|ivermectin|hydroxychloroquine|measles|polio|pandemic|abortion|pregnan\w*|fertility|cancer|diabetes|public health|health care|healthcare|medicaid|medicare|obamacare|disease|virus|medical|medicine|cure|treatment|hospital\w*|fluoride|mask mandate|face masks?|hiv|aids)\b',
 'election_jan6':r'\b(?:election\w*|ballots?|voter\w*|voting|electoral|dominion|smartmatic|stop the steal|capitol (?:riot|attack|insurrection)|january (?:6|sixth)|jan\.? 6|insurrection|mail[- ]in|absentee|certif\w* (?:votes|results))\b',
 'blm_civil_rights':r'\b(?:black lives matter|\bblm\b|george floyd|breonna taylor|jacob blake|derek chauvin|ahmaud arbery|defund(?:ing)? the police|civil rights|voting rights|racial (?:justice|discrimination|profiling|inequal\w*|bias)|police (?:brutality|shootings?|violence)|systemic racism|critical race theory|jim crow|racial injustice|antifa|anti[- ]racism protests)\b'}
RX={k:re.compile(v,re.I) for k,v in PATTERNS.items()}
RATING_MAP={
 'true':'supported','supported':'supported','correct':'supported','correct attribution':'supported','accurate':'supported',
 'mostly true':'mostly_supported','mostly-true':'mostly_supported',
 'false':'refuted','refuted':'refuted','pants on fire':'refuted','pants-fire':'refuted','pants on fire!':'refuted','fake':'refuted','incorrect':'refuted','inaccurate':'refuted',
 'mostly false':'mostly_refuted','barely-true':'mostly_refuted','mostly-false':'mostly_refuted',
 'half true':'mixed','half-true':'mixed','mixture':'mixed','mixed':'mixed','partly true':'mixed','partially true':'mixed','partially false':'mixed','partly false':'mixed',
 'misleading':'misleading','missing context':'misleading','needs context':'misleading','conflicting evidence/cherrypicking':'mixed',
 'unproven':'unsubstantiated','unsubstantiated':'unsubstantiated','unfounded':'unsubstantiated','no evidence':'unsubstantiated','not enough evidence':'insufficient_evidence',
 'satire':'satire','legend':'unsubstantiated'}

def clean(x):
 if x is None:return None
 if isinstance(x,bool):return 'true' if x else 'false'
 if isinstance(x,(dict,list)):return json.dumps(x,ensure_ascii=False,sort_keys=True)
 s=unicodedata.normalize('NFC',html.unescape(str(x))).replace('\x00','').strip()
 return None if s.casefold() in ['nan','none','null'] else re.sub(r'\s+',' ',s) or None

def norm(s):
 s=unicodedata.normalize('NFKC',s).casefold().translate(str.maketrans({'“':'"','”':'"','‘':"'",'’':"'"}))
 return re.sub(r'\s+',' ',s).strip()
def ident(prefix,s):return prefix+'_'+hashlib.sha256(s.encode()).hexdigest()[:24]
def review_key(text,u,fallback):
 if not u:return ident('v',fallback)
 u=re.sub(r'^https?://web\.archive\.org/web/[^/]+/', '', u)
 parts=urlsplit(u)
 # Strip tracking only; keep substantive query parameters and path case.
 query=urlencode([(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ['fbclid','gclid']])
 normalized=urlunsplit(('',parts.netloc.lower().removeprefix('www.'),parts.path.rstrip('/'),query,''))
 return ident('v',norm(text)+'|'+normalized)

def asdict(x):return x if isinstance(x,dict) else {}
def name(x):
 if isinstance(x,list):return '; '.join(filter(None,(name(i) for i in x))) or None
 return clean(x.get('name')) if isinstance(x,dict) else clean(x)
def url(x):
 if isinstance(x,dict):return clean(x.get('url') or x.get('@id'))
 if isinstance(x,list):return next((url(i) for i in x if url(i)),None)
 return clean(x)
def date(x):
 s=clean(x)
 if not s:return None
 # Do not manufacture a day/month for year-only or year-month values.
 if not re.search(r'\b(?:19|20)\d{2}\b',s) or re.fullmatch(r'\d{4}([-/]\d{1,2})?',s) or re.fullmatch(r'[A-Za-z]+[ ,.-]+\d{4}',s):return None
 try:
  kwargs=dict(dayfirst=bool(re.match(r'^\d{1,2}-\d{1,2}-\d{4}',s)),fuzzy=False)
  v=dateparser.parse(s,default=datetime.datetime(1900,1,1),**kwargs)
  other=dateparser.parse(s,default=datetime.datetime(1900,1,2),**kwargs)
  if v.day!=other.day:return None
  if not 1990<=v.year<=2026 or v.date()>datetime.date(2026,11,10):return None
  return v.date().isoformat()
 except (ValueError,TypeError,OverflowError):return None

def add(source,locator,text,**kw):
 text=clean(text)
 if not text:REJECTED.append(dict(source=source,locator=locator,reason='missing_claim_text'));return None
 lic,tier=SOURCE_RULES[source];rating=clean(kw.pop('rating',None));assessment=RATING_MAP.get((rating or '').casefold(),'not_normalized')
 topics=[];hits={}
 context=kw.pop('context',{}) or {}
 if source=='claimskg':
  context['pre_quarantine_assessment']=assessment
  context['rating_audit_status']='quarantined: endpoint categorical ratings disagree with publisher verdicts in verified examples'
  assessment='not_normalized'
 souptext=text+' '+(clean(kw.get('review_title')) or '')
 for topic,rx in RX.items():
  terms=sorted(set(m.group().casefold() for m in rx.finditer(souptext)))
  if terms:topics.append(topic);hits[topic]=terms
 if source in ['idir','fakecovid','covidfact','monant_restricted'] and 'covid_vaccine_health' not in topics:
  topics.append('covid_vaccine_health');hits['covid_vaccine_health']=['dataset_scope']
 if source=='electionrumors2022' and 'election_jan6' not in topics:topics.append('election_jan6');hits['election_jan6']=['dataset_scope']
 forced=kw.pop('forced_topics',[])
 for t in forced:
  if t not in topics:topics.append(t);hits[t]=['curated_source_context']
 claimraw=clean(kw.pop('claim_date',None));reviewraw=clean(kw.pop('review_date',None))
 claimdate,reviewdate=date(claimraw),date(reviewraw)
 origin=kw.pop('origin','observed');text_kind=kw.pop('text_kind','assertion');review_url=clean(kw.pop('review_url',None))
 flags=list(kw.pop('flags',[]))
 if source=='claimskg':flags.extend(['upstream_rating_alignment_unverified','upstream_language_tag_unverified'])
 if not rating:flags.append('missing_rating')
 elif assessment=='not_normalized':flags.append('unmapped_rating')
 if not review_url:flags.append('missing_review_url')
 if claimraw and not claimdate:flags.append('unparsed_or_imprecise_claim_date')
 if reviewraw and not reviewdate:flags.append('unparsed_or_imprecise_review_date')
 if not claimdate:flags.append('missing_claim_date')
 if text.endswith('?'):flags.append('question_form')
 if len(text)<15:flags.append('very_short_text')
 if origin!='observed':flags.append('not_observed_assertion')
 if tier=='local_only':flags.append('not_for_redistribution')
 if re.search(r'[^\x00-\x7f]',text):pass
 r=dict(record_id=ident('r',source+'|'+locator),claim_id=ident('c',norm(text)),dataset=source,source_record_id=clean(kw.pop('source_id',None)),source_locator=locator,source_file=kw.pop('source_file',None),split=kw.pop('split',None),claim_text=text,text_kind=text_kind,claim_origin=origin,language=kw.pop('language',None),language_basis=kw.pop('language_basis',None),topics=sorted(topics),topic_matches=hits,claim_date=claimdate,claim_date_raw=claimraw,review_date=reviewdate,review_date_raw=reviewraw,claimant=clean(kw.pop('claimant',None)),publisher=clean(kw.pop('publisher',None)),review_title=clean(kw.pop('review_title',None)),review_url=review_url,original_claim_url=clean(kw.pop('original_claim_url',None)),rating_original=rating,assessment=assessment,rating_mapping='quarantined_claimskg_rating' if source=='claimskg' else 'exact_label_lookup_v1' if assessment!='not_normalized' else 'not_mapped',explanation=clean(kw.pop('explanation',None)),evidence_ids=[],context=context,quality_flags=sorted(set(flags)),license=lic,distribution_tier=tier,stance=None,claim_presence=None,needs_manual_review=True,seed_candidate=bool(topics and origin=='observed' and text_kind=='assertion' and assessment not in ['not_normalized','satire'] and review_url and len(text)>=15 and not text.endswith('?')),collected_at=NOW)
 if kw:raise ValueError('Unmapped adapter arguments: '+str(kw))
 if VERIFIED_ISSUES:
  for issue in VERIFIED_ISSUES:
   if issue['record_id']==r['record_id']:
    r['context']['verified_issue']=issue;r['assessment']='not_normalized';r['rating_mapping']='quarantined_verified_review_mismatch';r['seed_candidate']=False;r['quality_flags']=sorted(set(r['quality_flags']+['verified_review_url_mismatch']))
 r['review_group_id']=review_key(text,review_url,r['record_id'])
 RECORDS.append(r);return r

def evidence(record,text,kind='source_reference',source_url=None,question=None,**meta):
 if not record:return
 e=dict(evidence_id=ident('e',record['record_id']+'|'+str(len(record['evidence_ids']))),record_id=record['record_id'],kind=kind,text=clean(text),question=clean(question),source_url=clean(source_url),metadata=meta)
 EVIDENCE.append(e);record['evidence_ids'].append(e['evidence_id'])

def csvrows(p,delimiter=','):
 with p.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f,delimiter=delimiter)

def claimreview(source,locator,x,source_file,forced_topics=None):
 item=asdict(x.get('itemReviewed'));rt=asdict(x.get('reviewRating'));auth=x.get('author')
 return add(source,locator,x.get('claimReviewed'),source_file=source_file,source_id=x.get('@id'),claim_date=item.get('datePublished'),review_date=x.get('datePublished'),claimant=name(item.get('author')),publisher=name(auth),review_url=url(x.get('url')),rating=rt.get('alternateName'),explanation=rt.get('ratingExplanation'),original_claim_url=url(item.get('firstAppearance')),language=clean(x.get('inLanguage')),language_basis='source_metadata' if x.get('inLanguage') else None,forced_topics=forced_topics or [],context={'rating_value':rt.get('ratingValue'),'best_rating':rt.get('bestRating'),'worst_rating':rt.get('worstRating'),'appearance':item.get('name'),'publisher_url':url(auth),'source_type':x.get('@type')})

def load_datacommons():
 p=RAW/'datacommons/claimreview.json';d=json.load(p.open())
 for fi,f in enumerate(d.get('dataFeedElement',[])):
  its=f.get('item',[]);its=its if isinstance(its,list) else [its]
  for ii,x in enumerate(its):
   if not isinstance(x,dict):REJECTED.append(dict(source='datacommons',locator=f'{fi}/{ii}',reason='null_feed_item'));continue
   if x.get('@type')!='ClaimReview':REJECTED.append(dict(source='datacommons',locator=f'{fi}/{ii}',reason='not_claimreview'));continue
   claimreview('datacommons',f'dataFeedElement/{fi}/item/{ii}',x,str(p.relative_to(ROOT)))

def load_idir():
 for p in sorted((RAW/'idir/fact_dataset').rglob('*.xlsx')):
  # Questions and FAQs remain distinct supporting resources, not manufactured claims.
  if 'question_' in str(p):continue
  wb=openpyxl.load_workbook(p,read_only=True,data_only=True)
  for sheet in wb:
   rows=sheet.iter_rows(values_only=True);headers=[clean(x) for x in next(rows)]
   for n,vals in enumerate(rows,2):
    x=dict(zip(headers,vals));fact_only='fact_only' in str(p);text=x.get('Claim') or (x.get('Fact/Summary') if fact_only else None)
    r=add('idir',f'{p.name}/{sheet.title}/row/{n}',text,source_file=str(p.relative_to(ROOT)),source_id=f'{p.stem}:{sheet.title}:{n}',rating=x.get('Verdict'),explanation=x.get('Fact/Summary'),review_url=x.get('Source'),claimant=x.get('Claimer'),publisher=x.get('Outlet') or p.stem,language='en',language_basis='source_claim_text_english',text_kind='fact_statement' if fact_only else 'assertion',context={'taxonomy':clean(x.get('Taxonomy')),'retrieval_date_raw':clean(x.get('Retrieval Date')),'fact_checker':clean(x.get('Fact-Checker'))})
    detail=clean(x.get('Answer/Detail'))
    if detail:evidence(r,None if detail.startswith('http') else detail,source_url=detail if detail.startswith('http') else x.get('Source'),kind='upstream_summary_or_detail')
  wb.close()

def load_pubhealth():
 z=zipfile.ZipFile(RAW/'pubhealth/PUBHEALTH.zip')
 for file in z.namelist():
  if not file.endswith('.tsv'):continue
  split=pathlib.Path(file).stem
  rr=csv.reader(io.TextIOWrapper(z.open(file),encoding='utf-8'),delimiter='\t');headers=next(rr)
  for n,row in enumerate(rr,2):
   # test.tsv has an extra, explicitly headed dataframe index column.
   x=dict(zip(headers,row));r=add('pubhealth',f'{file}/row/{n}',x.get('claim'),source_file='upstream/pubhealth/PUBHEALTH.zip!'+file,source_id=x.get('claim_id'),split=split,rating=x.get('label'),review_date=x.get('date_published'),explanation=x.get('explanation'),language='en',language_basis='dataset_documentation',flags=['source_url_not_separately_identified'],context={'fact_checkers':x.get('fact_checkers'),'subjects':x.get('subjects'),'evidence_sources_raw':x.get('sources')})
   # The sources column is free text, often citations rather than the review's URL.
   refs=re.findall(r'https?://[^\s<>"\]]+',x.get('sources') or '')
   for u in dict.fromkeys(refs):evidence(r,None,source_url=u,kind='source_citation')

def load_averitec():
 for p in [RAW/'averitec/data/train.json',RAW/'averitec/data/dev.json']:
  for i,x in enumerate(json.load(p.open())):
   r=add('averitec',f'{p.name}/index/{i}',x['claim'],source_file=str(p.relative_to(ROOT)),source_id=str(i),split=p.stem,rating=x.get('label'),explanation=x.get('justification'),claim_date=x.get('claim_date'),claimant=x.get('speaker'),review_url=x.get('fact_checking_article'),original_claim_url=x.get('original_claim_url'),language='en',language_basis='dataset_documentation',context={k:x.get(k) for k in ['reporting_source','location_ISO_code','claim_types','fact_checking_strategies','cached_original_claim_url','required_reannotation']})
   for q in x.get('questions',[]):
    for a in q.get('answers',[]):evidence(r,a.get('answer'),kind='question_answer',source_url=a.get('source_url'),question=q.get('question'),**{k:v for k,v in a.items() if k not in ['answer','source_url']})

def load_fakecovid():
 p=RAW/'fakecovid/data/FakeCovid_July2020.csv'
 for n,x in enumerate(csvrows(p),2):
  # title is the collected claim; source_title is the fact-check article's headline.
  add('fakecovid',f'July2020/row/{n}',x.get('title'),source_file=str(p.relative_to(ROOT)),source_id=x.get('ID'),rating=x.get('class'),publisher=x.get('verifiedby'),review_title=x.get('source_title'),review_url=x.get('article_source') or x.get('ref_url'),review_date=x.get('published_date'),language=None,language_basis='not_declared_for_claim_text_article_language_in_context',context={'collection_url':x.get('ref_url'),'reference_category_title':x.get('ref_category_title'),'original_article_language':x.get('lang'),'countries':[x[k] for k in ['country','country1','country2','country3','country4'] if x.get(k)],'category':x.get('category')},flags=['claim_wording_requires_review'])

def load_elections():
 p=RAW/'electionrumors2022/rumors_table_to_release.csv'
 for n,x in enumerate(csvrows(p),2):
  r=add('electionrumors2022',f'rumors/row/{n}',x.get('title'),source_file=str(p.relative_to(ROOT)),source_id=x.get('rumor_id'),text_kind='rumor_narrative',review_url=None,language='en',language_basis='dataset_documentation',context={'states':x.get('states'),'related_coverage_raw':x.get('related_coverage'),'collection_period':'2022-09-05/2022-12-01'},flags=['narrative_not_individual_verdict'])
  for u in re.findall(r"https?://[^\s,;\]\)\"']+",x.get('related_coverage') or ''):
   evidence(r,None,source_url=u.rstrip('.,;'),kind='related_coverage')

def load_claimskg():
 p=RAW/'claimskg/topic_query.json'
 if not p.exists():return
 for i,x in enumerate(json.load(p.open())['results']['bindings']):
  val=lambda k:x.get(k,{}).get('value')
  add('claimskg',f'topic_query/binding/{i}',val('text'),source_file=str(p.relative_to(ROOT)),review_url=val('reviewurl'),rating=val('rating'),review_date=val('date'),language=None,language_basis='upstream_rdf_language_unverified',context={'upstream_language_tag':x.get('text',{}).get('xml:lang'),'query_file':'upstream/claimskg/query.rq','rating_provenance':'schema:alternateName as returned by endpoint'})

def load_references():
 p=RAW/'avaaz/narratives.json'
 if p.exists():
  for i,x in enumerate(json.load(p.open())[:12]):
   r=add('avaaz',f'narrative_table/row/{i+1}',x['narrative'],source_file=str(p.relative_to(ROOT)),text_kind='rumor_narrative',review_url=x['source_url'],context={'linked_fact_checks':x['review_urls'],'report_period':'2020-05-27/2020-06-09'},forced_topics=['blm_civil_rights'],flags=['report_narrative_not_individual_verdict'])
   for u in x['review_urls']:evidence(r,None,source_url=u,kind='linked_fact_check')
 links=json.loads((ROOT/'reference_links.json').read_text()) if (ROOT/'reference_links.json').exists() else []
 for x in links:
  p=RAW/'linked_reviews'/(hashlib.sha256(x['url'].encode()).hexdigest()[:20]+'.html')
  if not p.exists():continue
  soup=BeautifulSoup(p.read_text(),'html.parser');found=[]
  def walk(v):
   if isinstance(v,dict):
    typ=v.get('@type',[]);typ=[typ] if isinstance(typ,str) else typ
    if 'ClaimReview' in typ:found.append(v)
    for k,w in v.items():
     if k!='@context':walk(w)
   elif isinstance(v,list):
    for w in v:walk(w)
  for script in soup.select('script[type="application/ld+json"]'):
   try:walk(json.loads(script.string or script.get_text()))
   except (ValueError,TypeError):pass
  forced={'avaaz':['blm_civil_rights'],'factcheck_blm':['blm_civil_rights'],'politifact_jan6':['election_jan6']}.get(x['discovered_from'],[])
  for i,item in enumerate(found):
   if not item.get('url'):item['url']=x['url']
   claimreview('linked_reviews',f'{p.name}/ClaimReview/{i}',item,str(p.relative_to(ROOT)),forced)
  if not found:
   # Preserve useful references, without presenting a debunking headline as the underlying false claim.
   title=soup.find('meta',property='og:title');title=title.get('content') if title else soup.title.get_text() if soup.title else x['anchor']
   add('linked_reviews',p.name,title,source_file=str(p.relative_to(ROOT)),text_kind='review_headline',review_url=x['url'],review_title=title,publisher=urlsplit(x['url']).netloc,forced_topics=forced,context={'discovered_from':x['discovered_from']},flags=['no_structured_claimreview','headline_not_claim','copyright_reference_metadata_only'])

def load_local():
 p=RAW/'covidfact/COVIDFACT_dataset.jsonl'
 for n,line in enumerate(p.open(),1):
  x=json.loads(line);r=add('covidfact',f'line/{n}',x['claim'],source_file=str(p.relative_to(ROOT)),rating=x.get('label'),original_claim_url=x.get('gold_source'),origin='generated_counterclaim' if x.get('label')=='REFUTED' else 'observed',language='en',language_basis='dataset_documentation',context={'flair':x.get('flair')})
  for s in x.get('evidence',[]):evidence(r,s,kind='retrieved_sentence_unlinked')
 p=RAW/'monant_restricted/sample_data/claims.csv'
 for n,x in enumerate(csvrows(p),2):
  add('monant_restricted',f'claims/row/{n}',x.get('statement') or x.get('name'),source_file=str(p.relative_to(ROOT)),source_id=x.get('id'),rating=x.get('rating'),context={'queries':x.get('queries'),'category':x.get('category'),'created_at':x.get('created_at'),'updated_at':x.get('updated_at')})

def write_jsonl(p,rows):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',encoding='utf-8') as f:
  for r in rows:f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
def write_csv(p,rows,fields=None):
 fields=fields or (list(rows[0]) if rows else [])
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for row in rows:w.writerow({k:json.dumps(row.get(k),ensure_ascii=False,separators=(',',':')) if isinstance(row.get(k),(dict,list)) else str(row.get(k)).lower() if isinstance(row.get(k),bool) else row.get(k) for k in fields})

def main():
 for loader in [load_datacommons,load_idir,load_pubhealth,load_averitec,load_fakecovid,load_elections,load_claimskg,load_references,load_local]:
  before=len(RECORDS);loader();print(loader.__name__,len(RECORDS)-before,flush=True)
 ids=[r['record_id'] for r in RECORDS]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate record IDs')
 public=[r for r in RECORDS if r['distribution_tier']!='local_only' and r['topics']]
 local=[r for r in RECORDS if r['distribution_tier']=='local_only']
 kept={r['record_id'] for r in public};ev=[e for e in EVIDENCE if e['record_id'] in kept]
 write_jsonl(ROOT/'local/all_normalized_records.jsonl',RECORDS);write_jsonl(ROOT/'local/restricted_records_DO_NOT_SHARE.jsonl',local)
 write_jsonl(OUT/'records.jsonl',public);write_csv(OUT/'records.csv',public)
 write_jsonl(OUT/'evidence.jsonl',ev);write_csv(OUT/'evidence.csv',ev)
 groups=collections.defaultdict(list)
 for r in public:groups[r['claim_id']].append(r)
 claims=[]
 for cid,rs in groups.items():
  assessments=sorted({r['assessment'] for r in rs if r['assessment']!='not_normalized'})
  claims.append(dict(claim_id=cid,claim_text=rs[0]['claim_text'],topics=sorted({t for r in rs for t in r['topics']}),record_count=len(rs),review_count=len({r['review_group_id'] for r in rs}),record_ids=[r['record_id'] for r in rs],datasets=sorted({r['dataset'] for r in rs}),assessments=assessments,assessment_disagreement=len(assessments)>1,seed_candidate=any(r['seed_candidate'] for r in rs),needs_manual_review=True))
 claims.sort(key=lambda r:r['claim_id']);write_jsonl(OUT/'claims.jsonl',claims);write_csv(OUT/'claims.csv',claims)
 for t in PATTERNS:write_jsonl(OUT/'topics'/f'{t}.jsonl',[r for r in public if t in r['topics']])
 seeds=[r for r in public if r['seed_candidate']];write_csv(OUT/'seed_candidates.csv',seeds)
 focused_patterns={'covid_vaccines':r'covid|coronavirus|sars[- ]?cov|vaccin|autism|mrna|vaers|pfizer|moderna|astrazeneca', 'january_6':r'january (?:6|sixth)|jan\.? 6|capitol (?:riot|attack|insurrection)|stop the steal', 'blm_protests':r'black lives matter|\bblm\b|george floyd|breonna taylor|jacob blake|derek chauvin|defund(?:ing)? the police'}
 focus_counts={}
 for name,pattern in focused_patterns.items():
  subset=[r for r in public if re.search(pattern,r['claim_text']+' '+(r['review_title'] or ''),re.I)];write_jsonl(OUT/'views'/(name+'.jsonl'),subset);focus_counts[name]=len(subset)
 hist=[r for r in public if '2020-01-01'<=(r['claim_date'] or r['review_date'] or '')<='2021-12-31'];write_jsonl(OUT/'views/civicwatch_2020_2021.jsonl',hist)
 write_jsonl(OUT/'views/reference_only.jsonl',[r for r in public if r['distribution_tier']=='reference_only'])
 stats=dict(created_at=NOW,total_normalized=len(RECORDS),normalized_by_dataset=dict(collections.Counter(r['dataset'] for r in RECORDS)),distributed_records=len(public),unique_exact_claims=len(claims),seed_candidate_records=len(seeds),historical_view_records=len(hist),focused_views=focus_counts,evidence_rows=len(ev),local_only_records=len(local),by_dataset=dict(collections.Counter(r['dataset'] for r in public)),by_topic={t:sum(t in r['topics'] for r in public) for t in PATTERNS},by_assessment=dict(collections.Counter(r['assessment'] for r in public)),by_text_kind=dict(collections.Counter(r['text_kind'] for r in public)),missing={k:sum(r[k] is None for r in public) for k in ['language','claim_date','review_date','rating_original','publisher','review_url','original_claim_url']},rejections=dict(collections.Counter(x['reason'] for x in REJECTED)),per_dataset_missing={ds:{'rows':len(rs),**{k:sum(r[k] is None for r in rs) for k in ['claim_date','review_date','review_url','publisher','rating_original']}} for ds in sorted({r['dataset'] for r in public}) for rs in [[r for r in public if r['dataset']==ds]]})
 (OUT/'statistics.json').write_text(json.dumps(stats,indent=2)+'\n');(ROOT/'local/rejected_records.json').write_text(json.dumps(REJECTED,indent=2)+'\n');(OUT/'normalization_rules.json').write_text(json.dumps(dict(version='1.1',quarantined_sources=['claimskg'],verified_record_issues=VERIFIED_ISSUES,topic_regex=PATTERNS,rating_map=RATING_MAP,source_terms=SOURCE_RULES),indent=2)+'\n')
 print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
