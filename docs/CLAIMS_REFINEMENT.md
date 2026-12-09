# Claim refinement and retrieval readiness

The reference corpus and actual CivicWatch post text were audited to support the next team tasks. This is a lexical pilot over the complete raw posts table, not a completed semantic search for all reference claims.

## Read or share

- [Full refinement report](../datasets/claims-corpus/refinement/handoff/REFINEMENT_REPORT.md)
- [Refinement data dictionary](../datasets/claims-corpus/refinement/handoff/DATA_DICTIONARY.md)
- [Corrected claim corpus and handoff ZIP](../datasets/claims-corpus/artifacts/civicwatch-claims-corpus-v1.1.zip)
- [Quality examples](../datasets/claims-corpus/refinement/handoff/quality_examples.csv)
- [Family prominence and review workload](../datasets/claims-corpus/refinement/handoff/family_prominence.csv)
- [Seed-review queue](../datasets/claims-corpus/refinement/handoff/family_seed_review_queue.csv)
- [Applicability-review queue](../datasets/claims-corpus/refinement/handoff/applicability_review_queue.csv)
- [Local text-bearing post-review sample](../datasets/claims-corpus/refinement/local/tweet_review_sample_WITH_TEXT.csv)
- [Local text-bearing provisional teaching examples](../datasets/claims-corpus/refinement/local/provisional_teaching_cases_WITH_TEXT.csv)
- [Local residual/near-miss sample](../datasets/claims-corpus/refinement/local/residual_coverage_sample_WITH_TEXT.csv)

## Findings

- 35,531 source records received advisory triage; 24,807 exact-text groups received advisory language inference.
- ClaimsKG categorical ratings conflict with the publishers' verdicts in verified Full Fact examples. All 4,270 ClaimsKG assessments and language tags are quarantined, not silently reversed.
- A specific IDIR Fauci/microchip assertion links to a Mike Parson business-reopening review. That pair is quarantined.
- The corrected 1.1 reference corpus has 21,527 mechanically screened seed-candidate records, not independently accepted claims. It supersedes the original 1.0 screen.
- A read-only lexical pass considered all 22,177,134 stored rows. Across 21 pilot families it yielded 13,629 candidate post identities after numeric-ID/fallback deduplication. This is not a misinformation count or an estimate of semantic recall.
- 618 stratified cases, 400 residual/near-miss cases, 22 assistant-provisional teaching pairs and eight applicability examples support annotation. A 155-row reference queue and 103 unlabelled applicability pairs make the next review iteration manageable.

## Team handoff

Quinn K. Wolter should approve precise, scoped assertions from the source bank. Werhner Hager should verify that each fact-check applies to the exact assertion. Allen Liu should annotate presence and text spans; Fran Hsu should annotate author stance relative to that assertion, separately from quoted/retweeted voices. Truth assessment, applicability, presence, stance, checkworthiness and prominence remain different judgments.

Do not interpret policies, metaphors, questions, quotations, retweets or lexical matches as propagation by default. Examples include Dominion the utility, voting deadlines, pet microchipping, and counterfactual wishes that George Floyd were alive. Keep correctives and negation during retrieval so debunking activity can also be found.

The long-term high-recall sweep should combine approved aliases, sparse and semantic retrieval across unique text variants, preserve raw IDs and negation, audit residuals, and explicitly handle unavailable threads/media/truncated text. A full-table lexical scan cannot guarantee ALL semantic occurrences. A probability-based, human-adjudicated evaluation is still needed before claiming recall.

Full stored tweet text remains local. The corrected shareable archive contains claim data under its source-specific research terms and ID-only post-review materials. No database tables or app fixtures were modified by this refinement.
