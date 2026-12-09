import { dev } from '$app/environment';
import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { createHash } from 'node:crypto';
import { readFile, stat } from 'node:fs/promises';
import { resolve } from 'node:path';
import trial from '$lib/server/claim-trial.json';
import type { PageServerLoad } from './$types';

type Family = { family_id: string; topic: string; label: string; scope_notes: string };
type Seed = {
  family_id: string; record_id: string; claim_text: string; review_url: string;
  publisher: string | null; rating_original: string | null; review_date: string | null; role: string;
};
type Registry = { families: Family[]; seeds: Seed[] };

type Post = {
  post_key: string; tweet_id: string | null; created_at: string | null; text: string;
  raw_row_ids: string[]; families: string[]; signal_families: string[];
  prototype_presence_families: string[]; lids: string[]; has_truncation_marker: boolean;
  variant_texts: Record<string, string> | null;
};

type Result = {
  post_key: string; family_id: string; record_id: string; presence: string; stance: string;
  direction: string; reason: string; span: { text: string; start: number; end: number } | null;
  context_needed: boolean; variant: string; reference_digest?: string; model?: string;
};

type CheckedReview = {
  review: { claim: string; review_url?: string | null; publisher?: string | null; rating_original?: string | null };
  relevance: string; polarity: string; reason: string;
};

type CheckedPost = {
  id: string;
  claims: {
    assertion: string; span: { text: string };
    author_judgment: { stance: string; reason: string };
    applicable_reviews: CheckedReview[];
    other_reviews: CheckedReview[];
  }[];
};

const dataCache = new Map<string, { version: string; rows: unknown[] }>();

async function readRows<T>(path: string): Promise<T[]> {
  const info = await stat(path);
  const version = [info.ino, info.mtimeMs, info.size].join(':');
  const cached = dataCache.get(path);
  if (cached?.version === version) return cached.rows as T[];
  const rows = (await readFile(path, 'utf8')).split('\n').filter((line) => line.trim()).map((line) => JSON.parse(line));
  dataCache.set(path, { version, rows });
  return rows;
}

async function optionalRows<T>(path: string): Promise<T[]> {
  try {
    return await readRows<T>(path);
  } catch (cause) {
    if ((cause as NodeJS.ErrnoException).code === 'ENOENT') return [];
    throw cause;
  }
}

async function defaultRoot() {
  for (const root of [process.cwd(), resolve(process.cwd(), '../..')]) {
    try {
      await stat(resolve(root, 'scripts/claim-pipeline/registry.json'));
      return root;
    } catch {
      // Try the other workspace location.
    }
  }
  return process.cwd();
}

export const load: PageServerLoad = async ({ url, getClientAddress, setHeaders }) => {
  const local = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(getClientAddress());
  if (!local || !(env.CIVICWATCH_LOCAL_CLAIM_REVIEW === '1' || dev && env.CIVICWATCH_LOCAL_CLAIM_REVIEW !== '0')) {
    error(404);
  }
  setHeaders({ 'cache-control': 'private, no-store' });
  const root = await defaultRoot();
  const directory = env.CIVICWATCH_CLAIM_REVIEW_DIRECTORY ||
    resolve(root, 'datasets/claims-corpus/refinement/local/pipeline');
  let registry: Registry;
  let candidates: Post[];
  try {
    [registry, candidates] = await Promise.all([
      readFile(env.CIVICWATCH_CLAIM_REGISTRY || resolve(root, 'scripts/claim-pipeline/registry.json'), 'utf8')
        .then((data) => JSON.parse(data) as Registry),
      readRows<Post>(resolve(directory, 'candidates.jsonl'))
    ]);
  } catch (cause) {
    if ((cause as NodeJS.ErrnoException).code === 'ENOENT') {
      return { ready: false as const };
    }
    throw cause;
  }

  const isTrial = url.searchParams.get('filter') === 'trial';
  if (isTrial) {
    const [decisions, relevance] = await Promise.all([
      optionalRows<Result>(resolve(directory, 'showcase-results.jsonl')),
      optionalRows<CheckedReview & { id: string }>(resolve(directory, 'showcase-relevance.jsonl'))
    ]);
    const posts = new Map(candidates.map((post) => [post.tweet_id, post]));
    const groups = trial.flatMap((group) => {
      const seed = registry.seeds.find((row) => row.family_id === group.family && row.role === 'primary');
      if (!seed) return [];
      const referenceDigest = createHash('sha256').update(seed.claim_text).digest('hex');
      const cases = group.cases.flatMap((entry) => {
        const post = posts.get(entry.id);
        if (!post) return [];
        const digest = createHash('sha256').update(post.text).digest('hex');
        const match = decisions.find((row) =>
          row.post_key === post.post_key && row.record_id === seed.record_id && row.variant === digest
          && row.reference_digest === referenceDigest
        );
        return [{ ...entry, text: post.text, date: post.created_at, truncated: post.has_truncation_marker, match }];
      });
      return [{ ...group, seed, cases, reviews: relevance.filter((row) => row.id === group.family) }];
    });
    return { ready: true as const, trial: true as const, groups };
  }

  const [results, checks] = await Promise.all([
    optionalRows<Result>(resolve(directory, 'results.jsonl')),
    optionalRows<CheckedPost>(resolve(directory, 'checks.jsonl'))
  ]);
  const checksByPost = new Map(checks.map((post) => [post.id, post.claims]));

  const topic = url.searchParams.get('topic') ?? '';
  const family = url.searchParams.get('family') ?? '';
  const filterParam = url.searchParams.get('filter');
  const filter = ['all', 'prototype', 'present', 'uncertain', 'unprocessed'].includes(filterParam ?? '')
    ? (filterParam ?? 'prototype') : 'prototype';
  const query = (url.searchParams.get('q') ?? '').trim().slice(0, 160);
  const topicFamilies = new Set(registry.families
    .filter((entry) => (!topic || entry.topic === topic) && (!family || entry.family_id === family))
    .map((entry) => entry.family_id));
  const referenceDigests = new Map(registry.seeds.map((seed) => [
    seed.record_id, createHash('sha256').update(seed.claim_text).digest('hex')
  ]));
  const byPost = new Map<string, Result[]>();
  for (const row of results) {
    if (!topicFamilies.has(row.family_id) || !referenceDigests.has(row.record_id)) continue;
    if (row.reference_digest && referenceDigests.get(row.record_id) !== row.reference_digest) continue;
    const rows = byPost.get(row.post_key) ?? [];
    rows.push(row);
    byPost.set(row.post_key, rows);
  }

  const filtered = candidates.filter((post) => {
    if (!post.families.some((entry) => topicFamilies.has(entry))) return false;
    if (query && ![post.text, post.tweet_id, post.post_key].some(
      (field) => field?.toLowerCase().includes(query.toLowerCase())
    )) return false;
    const matches = byPost.get(post.post_key) ?? [];
    if (filter === 'present' || filter === 'uncertain') return matches.some((row) => row.presence === filter);
    if (filter === 'unprocessed') return !matches.length;
    if (filter === 'prototype') return post.prototype_presence_families.some((entry) => topicFamilies.has(entry));
    return true;
  });
  const pageSize = 25;
  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const index = Math.max(1, Math.min(pageCount, Number.parseInt(url.searchParams.get('page') ?? '', 10) || 1));
  const items = filtered.slice((index - 1) * pageSize, index * pageSize).map((post) => {
    const { variant_texts, ...display } = post;
    const textByDigest = new Map([post.text, ...Object.values(variant_texts ?? {})].map(
      (text) => [createHash('sha256').update(text).digest('hex'), text]
    ));
    const matches = (byPost.get(post.post_key) ?? []).flatMap((match) => {
      const verifiedText = textByDigest.get(match.variant);
      if (!verifiedText) return [];
      return [{ ...match, alternateText: verifiedText === post.text ? null : verifiedText }];
    });
    return { ...display, matches, checks: checksByPost.get(post.post_key) ?? [] };
  });
  return {
    ready: true as const, trial: false as const, items, registry, query, family, topic, filter, index, pageCount,
    count: filtered.length, candidateCount: candidates.length, resultCount: results.length
  };
};
