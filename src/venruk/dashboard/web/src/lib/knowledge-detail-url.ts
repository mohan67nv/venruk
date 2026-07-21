/** P-05 K-14 — static-export friendly knowledge drill-down URLs (M027, M028). */

export function buildBlueprintDetailUrl(blueprintId: string): string {
  const params = new URLSearchParams({ id: blueprintId });
  return `/knowledge/blueprint/detail?${params.toString()}`;
}

export function buildPassportUrl(): string {
  return "/knowledge/passport";
}

export function parseBlueprintDetailId(searchParams: URLSearchParams): string | null {
  const id = searchParams.get("id")?.trim();
  return id || null;
}
