import { allViews, addView } from "@/lib/views";

// GET: view counts for every book. POST {slug}: count one view and return the new total.
export async function GET() {
  return Response.json(await allViews(), { headers: { "cache-control": "public, max-age=30" } });
}

export async function POST(req: Request) {
  const { slug } = await req.json().catch(() => ({}));
  try {
    const views = await addView(String(slug ?? ""));
    if (views === null) return Response.json({ error: "unknown book" }, { status: 404 });
    return Response.json({ slug, views }, { headers: { "cache-control": "no-store" } });
  } catch (e) {
    console.error("view_count_failed", (e as Error).message);
    return Response.json({ error: "unavailable" }, { status: 503 });
  }
}
