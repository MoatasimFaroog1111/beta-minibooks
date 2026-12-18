import { getCloudflareContext } from "@opennextjs/cloudflare";
import { bookExists } from "./books";

// View counts live in Cloudflare D1 (binding VIEWS_DB): one row per book, all languages together.
type D1Stmt = { bind(...v: unknown[]): D1Stmt; first<T = unknown>(): Promise<T | null>; all<T = unknown>(): Promise<{ results: T[] }> };
type D1 = { prepare(sql: string): D1Stmt; batch(s: D1Stmt[]): Promise<unknown[]> };

const CREATE = "CREATE TABLE IF NOT EXISTS book_views (slug TEXT PRIMARY KEY, views INTEGER NOT NULL DEFAULT 0)";

async function db(): Promise<D1 | null> {
  try {
    const { env } = await getCloudflareContext({ async: true });
    return ((env as unknown as Record<string, unknown>).VIEWS_DB as D1) ?? null;
  } catch {
    return null; // plain `next dev` has no Cloudflare bindings
  }
}

export async function allViews(): Promise<Record<string, number>> {
  const d = await db();
  if (!d) return {};
  try {
    const { results } = await d.prepare("SELECT slug, views FROM book_views").all<{ slug: string; views: number }>();
    return Object.fromEntries(results.map((r) => [r.slug, r.views]));
  } catch {
    return {}; // table not created yet: nothing has been viewed
  }
}

export async function addView(slug: string): Promise<number | null> {
  if (!bookExists(slug)) return null;
  const d = await db();
  if (!d) return null;
  const [, , row] = (await d.batch([
    d.prepare(CREATE),
    d.prepare("INSERT INTO book_views (slug, views) VALUES (?1, 1) ON CONFLICT(slug) DO UPDATE SET views = views + 1").bind(slug),
    d.prepare("SELECT views FROM book_views WHERE slug = ?1").bind(slug),
  ])) as [unknown, unknown, { results: { views: number }[] }];
  return row.results[0]?.views ?? null;
}
