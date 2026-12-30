export interface GalleryBookSection {
  title: string;
  quote: string;
  quote_source: string;
  paragraphs: string[];
}

export interface GalleryHighlight {
  chapter: string;
  quote: string;
  thought: string;
}

export interface GalleryBook {
  id: string;
  external_book_id?: string;
  title: string;
  subtitle: string;
  author: string;
  translator: string;
  publisher: string;
  source_file: string;
  highlight_count: number;
  note_count: number;
  read_date: string;
  year?: string;
  year_month?: string;
  themes?: string[];
  research_markdown?: string;
  one_liner: string;
  related_comparison_id: string | null;
  summary_paras: string[];
  sections: GalleryBookSection[];
  highlights: GalleryHighlight[];
  ribbon_deep: string;
  ribbon_mid: string;
  ribbon_tint?: string;
  tint_hex: string;
  tint_rgb: string;
  accent: string;
  cover: string;
  cover_watermark?: string;
  douban_url: string;
  weread_url: string;
}

export interface GalleryPosition {
  label: string;
  stance: string;
  prose: string;
  quote: string;
  quote_source: string;
}

export interface GalleryClash {
  num: string;
  title: string;
  body: string;
}

export interface GalleryCoreClaim {
  title: string;
  body: string;
  cite_ids: number[];
}

export interface GalleryCitation {
  id?: number;
  book: string;
  chapter: string;
  text: string;
}

export interface GalleryLineageNode {
  era: string;
  stage: string;
  title: string;
  author: string;
  kind: "read" | "extended" | "classic";
  book_id: string | null;
  extended_title: string | null;
  relation?: string;
  parent?: string;
  branch?: string;
  summary: string;
}

export interface GalleryComparison {
  id: string;
  category?: string;
  tab_title: string;
  book_a_id: string;
  book_b_id: string;
  book_ids?: string[];
  themes?: string[];
  headline: string;
  lead: string;
  lineage?: GalleryLineageNode[];
  core_claims?: GalleryCoreClaim[];
  positions: GalleryPosition[];
  clashes: GalleryClash[];
  synthesis: string;
  supplements?: string[];
  user_notes?: string;
  citations: GalleryCitation[];
}

export interface GalleryExtendedBook {
  title: string;
  subtitle: string;
  author: string;
  publisher: string;
  against_books: string[];
  challenges: string;
  reason: string;
  contrast_prose?: string;
  ribbon_deep: string;
  ribbon_mid: string;
  ribbon_tint?: string;
  tint_hex: string;
  tint_rgb: string;
  accent: string;
  cover: string;
  cover_watermark?: string;
  douban_url: string;
  weread_url: string;
}

export interface GalleryThemeSummary {
  name: string;
  book_ids: string[];
  count: number;
  comparison_id: string | null;
}

export interface GalleryIgnoredEntry {
  book_id: string;
  external_id: string;
  title: string;
  author: string;
  source_mode: string;
  ignored_at: string;
}

export interface GalleryIgnoredBooks {
  external_ids: string[];
  titles: string[];
  entries: GalleryIgnoredEntry[];
}

export interface GalleryLegacyDir {
  kind: "legacy_nested_dir" | "previous_notes_dir" | string;
  path: string;
  note_files: string[];
  note_count: number;
  message: string;
}

export interface GalleryPayload {
  ok: boolean;
  demo_mode: boolean;
  source_mode: "vault" | "library";
  source_label: string;
  vault_dir: string;
  notes_dir?: string;
  legacy_dirs?: GalleryLegacyDir[];
  directory_warnings?: string[];
  books: GalleryBook[];
  themes?: GalleryThemeSummary[];
  comparisons: GalleryComparison[];
  extended_books: GalleryExtendedBook[];
  ignored_books?: GalleryIgnoredBooks;
  restored_count?: number;
  message?: string;
  removed?: {
    book_id: string;
    external_id: string;
    title: string;
    author: string;
    source_mode: string;
    deleted_from_db: boolean;
  };
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  const text = await resp.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  if (!resp.ok) {
    const detail =
      data && typeof data === "object" && "detail" in data && typeof data.detail === "string" && data.detail.trim()
        ? data.detail
        : resp.status === 403 ? "当前书库不允许此操作。" : `请求失败（状态码 ${resp.status}）`;
    throw new Error(detail);
  }
  return data as T;
}

export function getGallery(fetchCovers = false): Promise<GalleryPayload> {
  const query = fetchCovers ? "?fetch_covers=true" : "";
  return requestJson<GalleryPayload>(`/api/v1/gallery${query}`);
}

export function setGalleryFolder(vaultDir: string): Promise<GalleryPayload> {
  return requestJson<GalleryPayload>("/api/v1/gallery/folder", {
    method: "PUT",
    body: JSON.stringify({ vault_dir: vaultDir }),
  });
}

// 旧版服务使用同一移出地址直接删除记录，恢复时也可能重置示例书房。
async function requireSafeBookActions() {
  type Schema = { paths?: Record<string, { delete?: { parameters?: { name: string; in: string }[] } }> };
  const schema = await requestJson<Schema>("/openapi.json", { cache: "no-store" });
  const params = schema?.paths?.["/api/v1/books/{book_id}"]?.delete?.parameters;
  if (!Array.isArray(params) || !params.some((p) => p.name === "confirm" && p.in === "query")) {
    throw new Error("无法确认当前服务支持安全移出。请更新本地阅读服务后重试。");
  }
}

export async function permanentlyDeleteBook(bookId: string, confirm: true) {
  if (confirm !== true || !bookId.trim()) throw new Error("请确认要彻底删除的书目。");
  await requireSafeBookActions();
  return requestJson<{ ok: boolean; deleted_book_id: string; deleted_counts: Record<string, number>; message: string }>(
    `/api/v1/books/${encodeURIComponent(bookId)}?confirm=true`, { method: "DELETE" }
  );
}

export async function removeGalleryBook(params: {
  bookId: string;
  title?: string;
  externalId?: string;
}): Promise<GalleryPayload> {
  await requireSafeBookActions();
  const qs = new URLSearchParams();
  if (params.title) qs.set("title", params.title);
  if (params.externalId) qs.set("external_id", params.externalId);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<GalleryPayload>(
    `/api/v1/gallery/books/${encodeURIComponent(params.bookId)}${suffix}`,
    { method: "DELETE" }
  );
}

export async function restoreGalleryBook(params: {
  bookId?: string;
  title?: string;
  externalId?: string;
  all?: boolean;
}): Promise<GalleryPayload> {
  await requireSafeBookActions();
  return requestJson<GalleryPayload>("/api/v1/gallery/books/restore", {
    method: "POST",
    body: JSON.stringify({
      book_id: params.bookId ?? "",
      title: params.title ?? "",
      external_id: params.externalId ?? "",
      all: Boolean(params.all),
    }),
  });
}
