// Tapsquatch key checks (anonymous, opt-in).
//
// POST /api/keycheck  from the app, when someone who said "yes" plays a game:
//   { profile, updated, app, install, found, results: { cross: "game", ... } }
//   install is a random id made on that PC (no name, no hardware details).
//   results says, per button, whether the layout's action was found in the
//   game's own key settings ("game"), not found ("default"/"missing"), or the
//   player chose their own key ("yours", ignored).
// GET  /api/keycheck  totals per layout, read by the library robot.
//
// Stored in Workers KV (binding KEYCHECKS): one entry per layout per PC,
// overwritten each time, deleted after ~13 months. IP addresses aren't stored.

const OK = ["game", "default", "missing", "yours"];

function json(body, status = 200, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "access-control-allow-origin": "*", ...extra },
  });
}

export async function onRequestPost({ request, env }) {
  if (!env.KEYCHECKS) return json({ ok: false, error: "storage not set up" }, 503);
  const text = await request.text();
  if (text.length > 4000) return json({ ok: false, error: "too big" }, 413);
  let d;
  try { d = JSON.parse(text); } catch { return json({ ok: false, error: "not JSON" }, 400); }
  const profile = String(d.profile || "");
  const install = String(d.install || "");
  if (!/^[a-z0-9_]{1,80}$/.test(profile) || !/^[a-f0-9]{32}$/.test(install)) {
    return json({ ok: false, error: "bad id" }, 400);
  }
  const results = {};
  for (const [k, v] of Object.entries(d.results || {}).slice(0, 48)) {
    if (/^[a-z0-9_+]{1,32}$/.test(k) && OK.includes(v)) results[k] = v;
  }
  const n = { game: 0, default: 0, missing: 0, yours: 0 };
  for (const v of Object.values(results)) n[v]++;
  const meta = {
    g: n.game, d: n.default, m: n.missing,
    f: Math.max(0, Math.min(9999, parseInt(d.found, 10) || 0)),     // key settings found in the game's files
    u: String(d.updated || "").slice(0, 10),                         // layout version
    v: String(d.app || "").slice(0, 12),
    t: Math.floor(Date.now() / 1000),
  };
  await env.KEYCHECKS.put(`r:${profile}:${install}`, JSON.stringify(results),
                          { metadata: meta, expirationTtl: 60 * 60 * 24 * 400 });
  return json({ ok: true });
}

export async function onRequestGet({ env }) {
  if (!env.KEYCHECKS) return json({ ok: false, error: "storage not set up" }, 503);
  const totals = {};
  let cursor;
  do {
    const page = await env.KEYCHECKS.list({ prefix: "r:", cursor, limit: 1000 });
    for (const k of page.keys) {
      const [, profile] = k.name.split(":");
      const m = k.metadata || {};
      const t = (totals[profile] ||= { pcs: 0, confirmed: 0, mismatched: 0, no_settings: 0, versions: {} });
      t.pcs++;
      t.versions[m.u || "?"] = (t.versions[m.u || "?"] || 0) + 1;
      if (!m.f) t.no_settings++;                       // game keeps its keys where we can't read them
      else if (m.g > 0 && !m.d && !m.m) t.confirmed++;
      else if ((m.d || 0) + (m.m || 0) > 0) t.mismatched++;
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return json({ ok: true, totals }, 200, { "cache-control": "public, max-age=300" });
}

export async function onRequestOptions() {
  return new Response(null, { headers: { "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, POST", "access-control-allow-headers": "content-type" } });
}
