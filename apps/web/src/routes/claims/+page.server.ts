import { dev } from '$app/environment';
import { env } from '$env/dynamic/private';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import type { PageServerLoad } from './$types';
import { api } from '$lib/api/server';
import type { ClaimNetworkData } from '$lib/claims';
import { titleCasePersonName } from '$lib/format';

export const load: PageServerLoad = async ({ fetch, getClientAddress, setHeaders }) => {
  const local = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(getClientAddress());
  const localReview = local && (env.CIVICWATCH_LOCAL_CLAIM_REVIEW === '1' ||
    dev && env.CIVICWATCH_LOCAL_CLAIM_REVIEW !== '0');
  if (localReview) {
    setHeaders({ 'cache-control': 'private, no-store' });
    const directories = env.CIVICWATCH_CLAIM_REVIEW_DIRECTORY
      ? [env.CIVICWATCH_CLAIM_REVIEW_DIRECTORY]
      : [process.cwd(), resolve(process.cwd(), '../..')].map((root) =>
          resolve(root, 'datasets/claims-corpus/refinement/local/pipeline')
        );
    for (const directory of directories) {
      try {
        const data: ClaimNetworkData = JSON.parse(await readFile(resolve(directory, 'claim-network.json'), 'utf8'));
        data.legislators = data.legislators.map((person) => ({
          ...person,
          name: person.name.startsWith('@') ? person.name : titleCasePersonName(person.name) ?? person.name
        }));
        return { claims: { data }, localReview, corpusNetwork: true };
      } catch (cause) {
        if ((cause as NodeJS.ErrnoException).code !== 'ENOENT') throw cause;
      }
    }
  }
  const claims = await api<{ data: ClaimNetworkData; meta: Record<string, unknown> }>(fetch, '/claims');
  return { claims, localReview, corpusNetwork: false };
};
