"""Auditable text normalization for retrieval, preserving the original evidence string."""
import re,html
ESC=re.compile(r'<U\+([0-9A-Fa-f]{4,8})>')
def normalize(text):
 notes=[];out=html.unescape(text)
 if out!=text:notes.append('html_entities_decoded')
 def decode(m):
  try:
   n=int(m[1],16)
   if n<=0x10ffff and not 0xd800<=n<=0xdfff:return chr(n)
  except ValueError:pass
  return m[0]
 decoded=ESC.sub(decode,out)
 if decoded!=out:notes.append('literal_unicode_tags_decoded')
 out=decoded
 # Source uses an ASCII control character in some apostrophe positions. Preserve uncertainty.
 if '\x19' in out:notes.append('legacy_control_character_requires_review')
 out=re.sub(r'\s+',' ',out).strip()
 return out,notes

def signals(fid,text):
 rules={
 'vaccine_microchips':r'micro.?chip|nano.?chip|tracking chip|implant.{0,20}chip',
 'vaccine_fertility':r'infertil|sterili|miscarri|fertility',
 'vaccine_dna':r'alter|chang|modif|integrat|gene therap|contamin',
 'vaccine_autism':r'autis',
 'vaccine_deaths_vaers':r'vaers|kill|died|death toll|death report|deadly vaccin',
 'covid_ivermectin':r'covid|coronavirus|cure|treat|effic|prevent|trial|overdose',
 'covid_bleach':r'drink|inject|ingest|swallow',
 'mask_oxygen':r'oxygen|carbon dioxide|hypoxi|hypercapn',
 'dominion':r'vot|ballot|election|smartmatic|giuliani|powell',
 'dead_voters':r'dead (?:people|person|voter|relative|registered)|deceased.{0,45}(?:vot|ballot)|(?:vot|ballot).{0,45}deceased|vot.{0,30}\bdead\b|\bdead\b.{0,30}vot',
 'mail_ballot_fraud':r'fraud|rigg|stolen|illeg|fake|dump|harvest',
 'suitcase_ballots':r'georgia|fulton|state farm|suitcase.{0,40}ballot',
 'machines_flipping':r'flip|switch|rigg',
 'jan6_antifa':r'antifa|blm|black lives',
 'jan6_fbi':r'epps|false.?flag|inside job|orchestrat|set.?up|federal agent|fbi.{0,25}(?:incit|instigat)',
 'jan6_guard':r'pelosi|trump|request|block|refus|deploy',
 'blm_paid_protesters':r'paid protest|protestjobs|soros.{0,50}(?:pay|fund|financ)|(?:pay|fund|financ).{0,50}soros',
 'blm_bricks':r'pallet|stack|plant|stag|deliver|suppli|donat',
 'floyd_staged':r'floyd.{0,50}(?:is still alive|is alive|death was staged|death.*hoax|crisis actor)|(?:staged|faked|hoax).{0,50}floyd',
 'blm_funding':r'donat|actblue|million|billion|soros|foundation',
 'defund_police':r'biden|harris|democrat|budget|million|billion|voted|vote for'}
 hit=bool(re.search(rules[fid],text,re.I|re.S))
 return hit
