#!/usr/bin/env python3
"""Bounded ClaimsKG live query, with source query and response provenance."""
import datetime,hashlib,json
import collect
TERMS='covid|vaccin|coronavirus|black lives matter|george floyd|breonna taylor|jacob blake|chauvin|civil rights|voting rights|racial|police brutality|police shooting|defund|antifa|election|ballot|voter|voting|capitol|january 6|insurrection|autism|mrna|pfizer|moderna|ivermectin|hydroxychloroquine|health|medical|cancer|diabet|abortion|pregnan|fertility|disease|virus|hospital|medic|fluoride|pandemic'
QUERY='PREFIX schema: <http://schema.org/> SELECT ?text ?reviewurl ?rating ?date WHERE { ?c a schema:CreativeWork; schema:text ?text. FILTER(regex(str(?text), "'+TERMS+'", "i")) ?r schema:itemReviewed ?c; schema:url ?reviewurl. OPTIONAL {?r schema:datePublished ?date} OPTIONAL {?r schema:reviewRating ?rt. ?rt schema:alternateName ?rating} } LIMIT 100000'
def main():
 dest=collect.RAW/'claimskg';dest.mkdir(parents=True,exist_ok=True)
 response=collect.SESSION.get('https://data.gesis.org/claimskg/sparql',params={'query':QUERY,'format':'application/sparql-results+json'},timeout=(20,90));response.raise_for_status();data=response.json()
 path=dest/'topic_query.json';path.write_bytes(response.content);(dest/'query.rq').write_text(QUERY)
 (dest/'query_manifest.json').write_text(json.dumps(dict(source='claimskg',file=str(path.relative_to(collect.ROOT)),url=response.url,status='downloaded',role='data',bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
 print('ClaimsKG query rows',len(data['results']['bindings']))
if __name__=='__main__':main()
