#!/usr/bin/env python3
import unittest,re
from analyze_posts import matched
from text import normalize,signals
from scan_posts import ANCHOR
class RefinementTests(unittest.TestCase):
 def test_deadline_not_deceased(self):self.assertNotIn('dead_voters',matched('Request your absentee ballot before the deadline.'))
 def test_deceased_retrieved(self):self.assertIn('dead_voters',matched('The allegation is that dead people voted.'))
 def test_decodes_unicode_and_html(self):
  text,notes=normalize('vaccines don<U+2019>t cause autism &amp; this is a myth')
  self.assertIn('don’t',text);self.assertIn('html_entities_decoded',notes);self.assertIn('literal_unicode_tags_decoded',notes)
 def test_no_guessing_control_character(self):
  text,notes=normalize('don\x19t');self.assertIn('\x19',text);self.assertIn('legacy_control_character_requires_review',notes)
 def test_keep_correction_for_presence(self):self.assertIn('vaccine_fertility',matched('Myth: vaccines cause infertility. There is no evidence for that claim.'))
 def test_sharper_signals_are_not_truth(self):
  self.assertFalse(signals('vaccine_microchips','Vaccines are on the right track.'))
  self.assertTrue(signals('vaccine_microchips','Pets can get a vaccine and a microchip.'))
  self.assertFalse(signals('dominion','Dominion Power announced energy prices.'))
  self.assertFalse(signals('floyd_staged','George Floyd should still be alive.'))
 def test_prefilter_contains_families_examples(self):
  # Translate PostgreSQL ARE word boundaries for these simple test strings.
  rx=re.compile(ANCHOR.replace(r'\m',r'\b').replace(r'\M',r'\b'),re.I)
  for text in ['FBI organized the January 6 attack','A mask causes hypercapnia','Voting machines switched votes','Vaccines cause infertility','Paid protesters received bricks','DNA changed by an mRNA vaccine']:
   self.assertTrue(rx.search(text),text);self.assertTrue(matched(text),text)
if __name__=='__main__':unittest.main()
