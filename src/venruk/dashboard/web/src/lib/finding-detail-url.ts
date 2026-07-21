/** P-05 K-13 — static-export friendly finding detail URLs (M019). */

export function buildFindingDetailUrl(findingId: string): string {
  const params = new URLSearchParams({ id: findingId });
  return `/findings/detail?${params.toString()}`;
}

export function parseFindingDetailId(searchParams: URLSearchParams): string | null {
  const id = searchParams.get("id")?.trim();
  return id || null;
}
