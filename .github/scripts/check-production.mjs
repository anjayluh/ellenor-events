const origin = 'https://ellenor-events.vercel.app';

async function request(url) {
  const response = await fetch(url, { signal: AbortSignal.timeout(30000) });
  if (!response.ok) throw new Error(`${url.pathname}: HTTP ${response.status}`);
  return response;
}

for (const path of ['/', '/login']) {
  const response = await request(new URL(path, origin));
  const html = await response.text();
  if (!html.includes('Ellenor Events')) throw new Error(`${path}: unexpected page content`);
  const assets = [...new Set([...html.matchAll(/(?:src|href)="(\/_next\/static\/[^"?]+(?:\?[^" ]*)?)"/g)].map(match => match[1].replaceAll('&amp;', '&')))];
  if (!assets.some(asset => asset.includes('.js'))) throw new Error(`${path}: no browser scripts found`);
  await Promise.all(assets.map(async asset => {
    const assetResponse = await request(new URL(asset, origin));
    if (assetResponse.headers.get('content-type')?.includes('text/html')) throw new Error(`${asset}: received HTML instead of an asset`);
    await assetResponse.body?.cancel();
  }));
  console.log(`${path}: page and ${assets.length} assets available`);
}

const health = await (await request(new URL('/health', origin))).json();
if (health.status !== 'ok') throw new Error('API health did not report ok');
console.log('/health: API healthy');
