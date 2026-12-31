/**
 * Optional Vercel Serverless Function: injects dynamic Open Graph meta tags
 * for link-preview crawlers visiting /share/:token or /b/:slug.
 * Zero extra build dependencies; gracefully falls back on timeout.
 */
export default async function handler(req, res) {
  const apiBase = (process.env.VITE_API_URL || process.env.VITE_API_BASE_URL || "https://sankalp-api-ytsr.onrender.com").replace(/\/+$/, "");
  const reqPath = String(req.query.path || req.url || "/");

  let meta = {
    title: "Sankalp — Calm Life Goals, Rituals & Focus OS",
    description: "Plan life goals with calm clarity, daily Sadhana rituals, Dhyana focus sprints, and private Swadhyaya journaling.",
    ogImage: `${apiBase}/api/og/share/default.png`,
  };

  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 3500);
    const resp = await fetch(`${apiBase}/api/seo/meta?path=${encodeURIComponent(reqPath)}`, {
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (resp.ok) {
      const data = await resp.json();
      meta = {
        title: data.title || meta.title,
        description: data.description || meta.description,
        ogImage: data.ogImage?.startsWith("http") ? data.ogImage : `${apiBase}${data.ogImage || ""}`,
      };
    }
  } catch {
    // Gracefully fall back to generic heritage metadata
  }

  const esc = (s) =>
    String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/"/g, "&quot;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

  res.setHeader("Content-Type", "text/html; charset=utf-8");
  res.setHeader("Cache-Control", "public, s-maxage=300, stale-while-revalidate=600");
  res.status(200).send(`<!doctype html>
<html lang="en"><head>
<meta charset="utf-8" />
<title>${esc(meta.title)}</title>
<meta name="description" content="${esc(meta.description)}" />
<meta property="og:type" content="website" />
<meta property="og:title" content="${esc(meta.title)}" />
<meta property="og:description" content="${esc(meta.description)}" />
<meta property="og:image" content="${esc(meta.ogImage)}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="${esc(meta.title)}" />
<meta name="twitter:description" content="${esc(meta.description)}" />
<meta name="twitter:image" content="${esc(meta.ogImage)}" />
<meta http-equiv="refresh" content="0;url=${esc(reqPath)}" />
</head><body><a href="${esc(reqPath)}">${esc(meta.title)}</a></body></html>`);
}
