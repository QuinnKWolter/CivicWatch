<script lang="ts">
  import { untrack } from 'svelte';
  import { replaceState } from '$app/navigation';
  import { page } from '$app/state';
  import ClaimNetwork from '$lib/components/ClaimNetwork.svelte';
  import { integer } from '$lib/format';
  import { appPath } from '$lib/paths';
  import type { PageData } from './$types';

  let { data }: { data: PageData } = $props();

  let focused = $state(untrack(() => page.url.searchParams.get('view') === 'focused'));

  function selectView(next: boolean) {
    focused = next;
    const url = new URL(window.location.href);
    if (next) url.searchParams.set('view', 'focused');
    else url.searchParams.delete('view');
    replaceState(url, page.state);
  }

  function moveTab(event: KeyboardEvent) {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? false : event.key === 'End' ? true : !focused;
    selectView(next);
    document.getElementById(next ? 'claims-focused-tab' : 'claims-original-tab')?.focus();
  }

  const network = $derived(data.claims.data);
  const factCheckCount = $derived(network.clusters.reduce((sum, cluster) => sum + cluster.factChecks.length, 0));
  const syntheticLegislators = $derived(network.legislators.some((legislator) => legislator.synthetic));
  const syntheticPosts = $derived(network.posts.some((post) => post.synthetic));
</script>

<svelte:head>
  <title>Fact-checked claims — CivicWatch</title>
</svelte:head>

<section class="container band">
  <h1>Claim network</h1>
  {#if !focused}
  <p class="muted lede">
    Fact-checked claims and the accounts that posted about them. Pick a topic and a claim: the claim sits in the
    middle, linked to each legislator who posted about it. Thicker lines mean more posts. Select a legislator to see
    which other claims they posted about, or a line to read the posts.
  </p>
  {:else}
    <p class="muted lede">Choose a claim. Explore who posted about it, then select a connection to read the posts.</p>
  {/if}
  {#if syntheticLegislators || syntheticPosts}
    <p class="notice">
      <strong>Fact-checks are real; posts and legislators are synthetic.</strong>
      The fact-checks come from the Google Fact Check API. The posts, names and stances were made up to test this
      interface and say nothing about real legislators or parties.
    </p>
  {/if}
  {#if !focused}
  <div class="grid grid-4 stats">
    <div class="card"><span class="caption">Claims</span><strong class="number">{integer(network.clusters.length)}</strong></div>
    <div class="card"><span class="caption">Fact-checks</span><strong class="number">{integer(factCheckCount)}</strong></div>
    <div class="card">
      <span class="caption">{data.corpusNetwork ? 'Accounts' : 'Legislators'}{syntheticLegislators ? ' (synthetic)' : ''}</span>
      <strong class="number">{integer(network.legislators.length)}</strong>
    </div>
    <div class="card">
      <span class="caption">Posts{syntheticPosts ? ' (synthetic)' : ''}</span>
      <strong class="number">{integer(network.posts.length)}</strong>
    </div>
  </div>
  {:else}
    <details class="dataset-summary"><summary>Coverage · {network.clusters.length} claims · {integer(factCheckCount)} fact-checks</summary><p>{network.legislators.length} {syntheticLegislators ? 'synthetic ' : ''}{data.corpusNetwork ? 'accounts' : 'legislators'} and {network.posts.length} {syntheticPosts ? 'simulated ' : 'reviewed '}posts. The graph counts reflect your current filters.</p></details>
  {/if}
</section>

<section class="container band presentation">
  <div class="view-tabs" role="tablist" aria-label="Claims presentation">
    <button type="button" id="claims-original-tab" role="tab" aria-selected={!focused} aria-controls="claims-presentation" tabindex={focused ? -1 : 0} onclick={() => selectView(false)} onkeydown={moveTab}>Original</button>
    <button type="button" id="claims-focused-tab" role="tab" aria-selected={focused} aria-controls="claims-presentation" tabindex={focused ? 0 : -1} onclick={() => selectView(true)} onkeydown={moveTab}>Focused</button>
  </div>
  <div id="claims-presentation" role="tabpanel" aria-labelledby={focused ? 'claims-focused-tab' : 'claims-original-tab'}>
  <ClaimNetwork
    {focused}
    data={network}
    corpusNetwork={data.corpusNetwork}
    initialClaim={page.url.searchParams.get('claim')}
    initialLid={page.url.searchParams.get('lid')}
    initialPeriod={page.url.searchParams.get('period')}
  />
  </div>
</section>

<section class="container band notes">
  <h2>About this data</h2>
  {#if data.corpusNetwork}
    <p>Selected CivicWatch posts with matched publisher fact-checks. Counts describe this collection. Accounts with incomplete identity records appear by handle. Reposts appear in the mentions lane, with the original account listed in post details.</p>
  {:else}
  <p>
    <strong>Fact-checks.</strong> Google Fact Check Tools API, claims dated 2020 to 2021 or undated and rated false or
    misleading, grouped into clusters by keyword rules. Each claim lists every fact-check in its cluster.
  </p>
  {/if}
  {#if syntheticPosts}
    <p>
      <strong>Posts.</strong> Synthetic, 2020 to 2021. In the real version each line will come from legislators' posts
      matched to a claim, with stance labeled as spreading, debunking or neutral.
    </p>
  {/if}
  {#if data.localReview}<p><a href={appPath('/claims/review')}>Review queue</a></p>{/if}
</section>

<style>
  .view-tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--color-rule); margin-bottom: 20px; }
  .view-tabs button { width: auto; min-height: 44px; padding: 10px 22px; margin: 0; border: 0; border-bottom: 3px solid transparent; border-radius: 0; color: var(--color-mute); background: transparent; box-shadow: none; }
  .view-tabs button[aria-selected='true'] { color: var(--color-seal); border-bottom-color: var(--color-seal); font-weight: 700; }
  .view-tabs button:hover { transform: none; }
  .dataset-summary { margin-top: 16px; font-size: .8rem; color: var(--color-mute); }
  .dataset-summary p { margin-top: 8px; max-width: 75ch; }

  .lede {
    max-width: 78ch;
  }

  .notice {
    max-width: 92ch;
    margin-block: 16px 0;
  }

  .stats {
    margin-top: 20px;
  }

  .number {
    display: block;
    margin-top: 6px;
    font-family: var(--type-mono);
    font-size: 1.6rem;
  }

  .notes {
    color: var(--color-mute);
    font-size: 0.86rem;
  }

  .notes h2 {
    color: var(--color-ink);
    font-size: 1.1rem;
  }

  .notes p {
    max-width: 84ch;
    margin-bottom: 8px;
  }

  @media (max-width: 900px) {
    .stats {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
</style>
