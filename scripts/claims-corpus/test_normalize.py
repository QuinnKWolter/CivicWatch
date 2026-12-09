#!/usr/bin/env python3
import unittest
import normalize as n
class NormalizationTests(unittest.TestCase):
 def test_negation_not_collapsed(self):
  self.assertNotEqual(n.ident('c',n.norm('Vaccines cause autism.')),n.ident('c',n.norm('Vaccines do not cause autism.')))
 def test_typographic_equivalence_only(self):
  self.assertEqual(n.norm(' “A Claim”  '),n.norm('"a claim"'))
  self.assertNotEqual(n.norm('A vaccine is safe'),n.norm('Vaccines are safe'))
 def test_no_partial_or_future_dates(self):
  for raw in ['2020','2020-03','April 2020','2020/03','June 11','2923-01-01','2027-01-01','not a date']:
   self.assertIsNone(n.date(raw),raw)
  self.assertEqual(n.date('25-8-2020'),'2020-08-25')
  self.assertEqual(n.date('2020-11-03T10:20:00Z'),'2020-11-03')
 def test_rating_not_stance(self):
  r=n.add('datacommons','test/a','Vaccines do not cause autism.',rating='False',review_url='https://example.org/review')
  self.assertEqual(r['assessment'],'refuted');self.assertIsNone(r['stance']);self.assertIsNone(r['claim_presence'])
 def test_claimskg_rating_is_quarantined(self):
  r=n.add('claimskg','test/quarantine','Vaccines are poison.',rating='TRUE',review_url='https://fullfact.org/health/vaccines-arent-poisonous/')
  self.assertEqual(r['rating_original'],'TRUE');self.assertEqual(r['assessment'],'not_normalized');self.assertFalse(r['seed_candidate']);self.assertEqual(r['context']['pre_quarantine_assessment'],'supported')
 def test_unknown_rating_not_guessed(self):
  r=n.add('datacommons','test/b','An election claim.',rating='This is totally wrong',review_url='https://example.org/review')
  self.assertEqual(r['assessment'],'not_normalized');self.assertFalse(r['seed_candidate'])
 def test_headlines_and_questions_not_seeded(self):
  for k,t in [('review_headline','Fact check: vaccine claim is false'),('assertion','Are vaccines safe?')]:
   r=n.add('linked_reviews','test/'+k,t,text_kind=k,rating='False',review_url='https://example.org/review')
   self.assertFalse(r['seed_candidate'])
 def test_review_identity_tracking_and_archives(self):
  self.assertEqual(n.review_key('A claim','https://www.example.org/review/?utm_source=x','x'),n.review_key('A claim','http://example.org/review','y'))
  self.assertEqual(n.review_key('A claim','https://web.archive.org/web/20200101/https://example.org/review','x'),n.review_key('A claim','https://example.org/review','y'))
  self.assertNotEqual(n.review_key('A claim',None,'x'),n.review_key('A claim',None,'y'))
 def test_bools_and_nan(self):
  self.assertEqual(n.clean(False),'false');self.assertIsNone(n.clean('nan'))
 def test_multitopic(self):
  r=n.add('datacommons','test/c','A COVID vaccine ballot election claim about Black Lives Matter.',rating='Mixed')
  self.assertEqual(len(r['topics']),3)
if __name__=='__main__':unittest.main()
