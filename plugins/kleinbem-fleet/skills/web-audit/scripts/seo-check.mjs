#!/usr/bin/env node
// Check built static HTML pages for SEO and social sharing tags (adapted from
// ArjanCodes/agent-baseline seo-check.mjs, MIT).
//
// Usage:
//   seo-check.mjs [build-dir] [skip-prefix...]
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

if (process.argv.includes("-h") || process.argv.includes("--help")) {
  console.log("Usage: seo-check.mjs [build-dir] [skip-prefix...]");
  process.exit(0);
}

const [root = "dist", ...skips] = process.argv.slice(2);
const skip = (file) =>
  file === "404.html" || skips.some((start) => file.startsWith(start));

const pages = existsSync(root)
  ? readdirSync(root, { recursive: true })
      .map((entry) => String(entry))
      .filter((file) => file.endsWith(".html") && !skip(file))
      .sort()
  : [];

if (pages.length === 0) {
  console.log(`✗ no pages in ${root}/: build the site first`);
  process.exit(1);
}

const decode = (text) =>
  text
    .replaceAll("&quot;", '"')
    .replaceAll("&#39;", "'")
    .replaceAll("&apos;", "'")
    .replaceAll("&lt;", "<")
    .replaceAll("&gt;", ">")
    .replaceAll("&amp;", "&");

// Strip HTML comments and non-rendered raw text blocks so commented-out tags
// or inline script literals do not fool metadata or heading checks.
const stripNonElements = (html) =>
  html
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/<(script|style|template)\b[^>]*>[\s\S]*?<\/\1>/gi, "");

// Parse all start tags of `tagName` into lowercase attribute maps, handling
// double-quoted, single-quoted, and unquoted HTML attribute values.
const parseTags = (html, tagName) => {
  const tags = [];
  const tagRe = new RegExp(`<${tagName}\\b([^>]*)>`, "gi");
  const attrRe =
    /([a-zA-Z_:][-a-zA-Z0-9_:.]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g;
  for (const match of html.matchAll(tagRe)) {
    const attrs = new Map();
    for (const a of match[1].matchAll(attrRe)) {
      const key = a[1].toLowerCase();
      const rawVal = a[2] ?? a[3] ?? a[4] ?? "";
      attrs.set(key, decode(rawVal));
    }
    tags.push(attrs);
  }
  return tags;
};

const sitemapXml = readdirSync(root)
  .filter((file) => /^sitemap.*\.xml$/.test(file))
  .map((file) => readFileSync(join(root, file), "utf8"))
  .join("\n");

const sitemapUrls = new Set();
for (const m of sitemapXml.matchAll(/<loc>([^<]*)<\/loc>/gi)) {
  sitemapUrls.add(decode(m[1].trim()));
}

const seen = { title: new Map(), description: new Map() };
let problems = 0;

if (!sitemapXml) {
  console.log(`✗ no sitemap in ${root}/: sitemap checks skipped\n`);
  problems++;
}

for (const file of pages) {
  const rawHtml = readFileSync(join(root, file), "utf8");
  const html = stripNonElements(rawHtml);

  const metas = parseTags(html, "meta");
  const links = parseTags(html, "link");
  const htmlTags = parseTags(html, "html");
  const h1Tags = parseTags(html, "h1");

  const isRefresh = metas.some(
    (m) => (m.get("http-equiv") ?? "").toLowerCase() === "refresh",
  );
  if (isRefresh) continue;

  const title = decode(html.match(/<title\b[^>]*>([^<]*)<\/title>/i)?.[1] ?? "").trim();
  const description =
    metas.find((m) => (m.get("name") ?? "").toLowerCase() === "description")?.get("content") ?? "";
  const canonical =
    links.find((l) => (l.get("rel") ?? "").toLowerCase().split(/\s+/).includes("canonical"))?.get("href") ?? "";
  const robots =
    metas.find((m) => (m.get("name") ?? "").toLowerCase() === "robots")?.get("content") ?? "";
  const noindex = robots.toLowerCase().includes("noindex");
  const hasOgImage = metas.some(
    (m) => (m.get("property") ?? "").toLowerCase() === "og:image" && (m.get("content") ?? "").length > 0,
  );
  const hasOgTitle = metas.some(
    (m) => (m.get("property") ?? "").toLowerCase() === "og:title" && (m.get("content") ?? "").length > 0,
  );
  const hasLang = htmlTags.some((t) => (t.get("lang") ?? "").trim().length > 0);
  const issues = [];

  if (!title) issues.push("no <title>");
  if (description.length < 50 || description.length > 160) {
    issues.push(`description is ${description.length} characters (50–160)`);
  }
  if (!canonical) issues.push("no canonical URL");
  if (!hasOgImage) issues.push("no og:image");
  if (!hasOgTitle) issues.push("no og:title");
  if (h1Tags.length !== 1) issues.push(`${h1Tags.length} <h1> elements`);
  if (!hasLang) issues.push("no lang on <html>");
  if (sitemapXml && canonical) {
    const inSitemap = sitemapUrls.has(canonical);
    if (noindex === inSitemap) {
      issues.push(noindex ? "noindex but in sitemap" : "missing from sitemap");
    }
  }

  for (const [key, value] of [
    ["title", title],
    ["description", description],
  ]) {
    if (noindex || !value) continue;
    if (seen[key].has(value)) {
      issues.push(`same ${key} as ${seen[key].get(value)}`);
    } else {
      seen[key].set(value, file);
    }
  }

  problems += issues.length;
  console.log(`${issues.length ? "✗" : "✓"} ${file}  ${title}`);
  for (const issue of issues) console.log(`    ${issue}`);
}

console.log(problems ? `\n${problems} problem(s)` : "\nNo problems found");
process.exitCode = problems ? 1 : 0;
