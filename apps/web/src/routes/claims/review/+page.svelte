<script lang="ts">
  import { onMount } from 'svelte';
  import { appPath } from '$lib/paths';
  import type { PageData } from './$types';

  let { data }: { data: PageData } = $props();
  let selected = $state<string[]>([]);
  const storageKey = 'civicwatch-claim-review-post-keys-v1';

  const topics = [
    ['covid_vaccine_health', 'COVID-19 and vaccines'],
    ['election_jan6', 'Elections and January 6'],
    ['blm_civil_rights', 'Black Lives Matter and civil rights']
  ];

  const labels: Record<string, string> = {
    supports_reference: 'Supports the reference',
    refutes_reference: 'Refutes the reference',
    neutral: 'Mentions the reference',
    uncertain: 'Uncertain',
    not_applicable: 'No applicable stance',
    affirms_reference: 'Span affirms the reference',
    negates_reference: 'Span negates the reference',
    unclear: 'Span direction unclear'
  };

  onMount(() => {
    try {
      const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? '[]');
      if (Array.isArray(saved)) selected = saved.filter((value) => typeof value === 'string');
    } catch {
      selected = [];
    }
  });

  function select(key: string, checked: boolean) {
    selected = checked ? [...new Set([...selected, key])] : selected.filter((id) => id !== key);
    localStorage.setItem(storageKey, JSON.stringify(selected));
  }

  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(selected, null, 2) + '\n'], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'civicwatch-post-selection.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function pageLink(page: number) {
    if (!data.ready || data.trial) return '?';
    return '?' + new URLSearchParams({
      topic: data.topic, family: data.family, filter: data.filter, q: data.query, page: String(page)
    });
  }
</script>

<svelte:head><title>Review claim matches — CivicWatch</title></svelte:head>

<section class="container band">
  <a href={appPath('/claims')}>Back to claim network</a>
  <h1>{data.ready && data.trial ? 'Three-claim review' : 'Review claim matches'}</h1>
  {#if !data.ready}
    <p>Prepare the local review data with <code>python3 scripts/claim-pipeline/prepare.py</code> from the repository root.</p>
  {:else if data.trial}
    <p>Three fact-checked claims, each traced through three posts from the local corpus. The review labels describe the author’s stance toward each specific claim.</p>
    <nav aria-label="Featured claims" class="trial-nav">
      {#each data.groups as group}
        <a href={'#' + group.family}>{group.topic}</a>
      {/each}
      <a href="?filter=prototype">Browse the review queue</a>
    </nav>
    {#each data.groups as group}
      <section class="trial-group" id={group.family}>
        <p class="muted topic-label">{group.topic}</p>
        <h2>{group.title}</h2>
        <p><strong>Publisher rating</strong> {group.seed.rating_original ?? 'Unavailable'} ·
          <a href={group.seed.review_url} rel="noreferrer">{group.seed.publisher ?? 'Source review'}</a>
          {group.seed.review_date ? ' · ' + group.seed.review_date : ''}
        </p>
        {#if group.reviews.length}
          <details class="trial-reviews">
            <summary>Fact-check relevance test</summary>
            {#each group.reviews as review}
              <p><strong>{review.relevance}</strong> · {review.review.claim}. {review.reason}</p>
            {/each}
          </details>
        {/if}
        <div class="trial-cards">
          {#each group.cases as entry}
            <article>
              <header>
                <strong>{entry.label}</strong>
                <small>{entry.date ?? 'Date unavailable'}{entry.truncated ? ' · Possibly truncated' : ''}</small>
              </header>
              <blockquote class="post">{entry.text}</blockquote>
              <p>{entry.reason}</p>
              {#if entry.match}
                <details>
                  <summary>{entry.match.model ?? 'Ollama'} · {entry.match.presence === entry.presence && entry.match.stance === entry.stance ? 'agrees with review' : 'differs from review'}</summary>
                  <p>{entry.match.presence} · {labels[entry.match.stance] ?? entry.match.stance}</p>
                  {#if entry.match.span}
                    <blockquote>{entry.match.span.text}</blockquote>
                    <p class="muted">{labels[entry.match.direction] ?? entry.match.direction}</p>
                  {/if}
                  <p>{entry.match.reason}</p>
                </details>
              {/if}
              <footer><a href={'https://x.com/i/web/status/' + entry.id} rel="noreferrer">Original post</a></footer>
            </article>
          {/each}
        </div>
      </section>
    {/each}
  {:else}
    <p><a href="?filter=trial">See the three-claim trial</a></p>
    <p>Browse {data.candidateCount.toLocaleString()} candidate posts across the three research topics. Select posts to export their IDs for a follow-up run.</p>
    <form method="GET">
      <div class="filters">
        <label>Topic
          <select name="topic" value={data.topic}>
            <option value="">All topics</option>
            {#each topics as [id, label]}<option value={id}>{label}</option>{/each}
          </select>
        </label>
        <label>Claim family
          <select name="family" value={data.family}>
            <option value="">All families</option>
            {#each data.registry.families as family}
              <option value={family.family_id}>{family.label}</option>
            {/each}
          </select>
        </label>
        <label>Review status
          <select name="filter" value={data.filter}>
            <option value="prototype">Presence prototype matches</option>
            <option value="present">Ollama matches</option>
            <option value="uncertain">Ollama uncertain</option>
            <option value="unprocessed">No Ollama decisions</option>
            <option value="all">All candidates</option>
          </select>
        </label>
        <label>Search text or post ID
          <input name="q" value={data.query} maxlength="160" />
        </label>
      </div>
      <button>Apply filters</button>
    </form>
    <div class="actions">
      <strong>{data.count.toLocaleString()} posts</strong>
      <button type="button" class="outline" disabled={!selected.length} onclick={download}>Download {selected.length} selected IDs</button>
    </div>
    {#if !data.resultCount}
      <p class="muted">The Ollama review queue is empty. Presence prototype matches come from the smaller sample Allen evaluated.</p>
    {/if}
    {#if !data.items.length}<p>No posts match these filters.</p>{/if}
    {#each data.items as post (post.post_key)}
      <article>
        <label class="select">
          <input type="checkbox" checked={selected.includes(post.post_key)}
            onchange={(event) => select(post.post_key, event.currentTarget.checked)} />
          Select post {post.tweet_id ?? post.post_key}
        </label>
        <small>{post.created_at ?? 'Date unavailable'}{post.has_truncation_marker ? ' · Possibly truncated' : ''}</small>
        <p class="post">{post.text}</p>
        <p class="muted">
          {data.registry.families.filter((family) => post.families.includes(family.family_id)).map((family) => family.label).join(' · ')}
        </p>
        {#if post.prototype_presence_families.length}
          <p class="muted">Presence prototype match in {data.registry.families.filter((family) => post.prototype_presence_families.includes(family.family_id)).map((family) => family.label).join(' · ')}</p>
        {/if}
        {#each post.matches as match}
          {@const reference = data.registry.seeds.find((seed) => seed.record_id === match.record_id)}
          <details>
            <summary>{match.presence} · {labels[match.stance] ?? match.stance}</summary>
            {#if reference}
              <p><strong>Reference claim</strong> {reference.claim_text}</p>
              {#if /^https?:\/\//i.test(reference.review_url)}
                <p><strong>Publisher rating</strong> <a href={reference.review_url} rel="noreferrer">{reference.rating_original ?? 'Unrated'} · {reference.publisher ?? 'Source review'}</a></p>
              {/if}
            {/if}
            {#if match.alternateText}<p class="post"><strong>Matched text variant</strong> {match.alternateText}</p>{/if}
            {#if match.span}<blockquote>{match.span.text}</blockquote>{/if}
            {#if match.model}<small>Model {match.model}</small>{/if}
            <p>{labels[match.direction] ?? match.direction}. {match.reason}</p>
            {#if match.context_needed}<p>Thread, media or fuller post text may be needed.</p>{/if}
          </details>
        {/each}
        {#each post.checks as check}
          <details>
            <summary>Fact-check relevance · {check.assertion}</summary>
            <blockquote>{check.span.text}</blockquote>
            <p>{labels[check.author_judgment.stance] ?? check.author_judgment.stance}. {check.author_judgment.reason}</p>
            {#each check.applicable_reviews as match}
              <p><strong>{match.polarity === 'inverse' ? 'Inverse assertion' : 'Same assertion'}</strong> {match.review.claim}</p>
              {#if match.review.review_url && /^https?:\/\//i.test(match.review.review_url)}
                <p><a href={match.review.review_url} rel="noreferrer">{match.review.publisher ?? 'Source review'}</a>
                  · Rating for publisher wording {match.review.rating_original ?? 'unavailable'}</p>
              {/if}
              <p>{match.reason}</p>
            {:else}
              <p>No applicable reviews in this search.</p>
            {/each}
            {#if check.other_reviews.length}
              <details>
                <summary>Other reviewed candidates ({check.other_reviews.length})</summary>
                <ul>
                  {#each check.other_reviews as match}
                    <li><strong>{match.relevance}</strong> · {match.review.claim}. {match.reason}</li>
                  {/each}
                </ul>
              </details>
            {/if}
          </details>
        {/each}
      </article>
    {/each}
    {#if data.pageCount > 1}
      <nav class="actions" aria-label="Review pages">
        {#if data.index > 1}<a href={pageLink(data.index - 1)}>Previous</a>{/if}
        <span>Page {data.index} of {data.pageCount}</span>
        {#if data.index < data.pageCount}<a href={pageLink(data.index + 1)}>Next</a>{/if}
      </nav>
    {/if}
  {/if}
</section>

<style>
  .trial-nav { display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem; margin-block: 1.25rem 2rem; }
  .trial-group { margin-block: 2rem 3rem; scroll-margin-top: 5rem; }
  .topic-label { margin-bottom: 0.25rem; font-size: 0.87rem; }
  .trial-group h2 { margin-bottom: 0.4rem; }
  .trial-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); gap: 1rem; }
  .trial-cards article { margin: 0; min-width: 0; }
  .trial-cards small { display: block; margin-top: 0.25rem; }
  .trial-cards blockquote { white-space: pre-wrap; overflow-wrap: anywhere; }
  .trial-reviews { margin-block: 0.75rem 1rem; }
  .filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 1rem; }
  .actions { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-block: 1rem; }
  .actions button { margin: 0; }
  article { margin-block: 0.75rem; }
  .post { white-space: pre-wrap; overflow-wrap: anywhere; margin-block: 0.75rem; }
  .select { font-weight: 600; overflow-wrap: anywhere; }
</style>
