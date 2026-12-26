// Tapsquatch votes: what players say about a layout after a game.
//
// POST /api/vote  sent only when the player presses a button saying so:
//   { profile, updated, app, install, vote: "good" | "bad" | "fix", fixes: { cross: "E", ... } }
//   install is a random id made on that PC (no name, no hardware details).
//   fixes: the keys the player set for buttons that were wrong.
// GET  /api/vote  totals per layout and version, read by the library robot.
//
// Stored in the same Workers KV as key checks: one vote per layout per PC,
// a new vote replaces the old one, deleted after ~13 months. No IP addresses.

const BUTTONS = ["cross", "circle", "square", "triangle", "l1", "r1", "l2", "r2", "l3", "r3", "create", "options",
  "touchpad", "dpad_up", "dpad_down", "dpad_left", "dpad_right"];
const VOTES = ["good", "bad", "fix"];

function json(body, status = 200, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "access-control-allow-origin": "*", ...extra },
  });
}

export async function onRequestPost({ request, env }) {
  if (!env.KEYCHECKS) return json({ ok: false, error: "storage not set up" }, 503);
  const text = await request.text();
  if (text.length > 3000) return json({ ok: false, error: "too big" }, 413);
  let d;
  try { d = JSON.parse(text); } catch { return json({ ok: false, error: "not JSON" }, 400); }
  const profile = String(d?.profile || ""), install = String(d?.install || ""), vote = String(d?.vote || "");
  if (!/^[a-z0-9_]{1,80}$/.test(profile) || !/^[a-f0-9]{32}$/.test(install) || !VOTES.includes(vote)) {
    return json({ ok: false, error: "bad vote" }, 400);
  }
  const fixes = {};
  if (vote === "fix") {
    for (const b of BUTTONS) {
      const k = d.fixes?.[b];
      if (typeof k === "string" && /^[A-Z0-9_]{1,16}$/.test(k)) fixes[b] = k;
    }
    if (!Object.keys(fixes).length) return json({ ok: false, error: "no fixes" }, 400);
  }
  const meta = { o: vote, x: fixes, u: String(d.updated || "").slice(0, 10), v: String(d.app || "").slice(0, 12) };
  await env.KEYCHECKS.put(`v:${profile}:${install}`, "1", { metadata: meta, expirationTtl: 60 * 60 * 24 * 400 });
  return json({ ok: true });
}

export async function onRequestGet({ env }) {
  if (!env.KEYCHECKS) return json({ ok: false, error: "storage not set up" }, 503);
  const totals = {};
  let cursor;
  do {
    const page = await env.KEYCHECKS.list({ prefix: "v:", cursor, limit: 1000 });
    for (const k of page.keys) {
      const [, profile] = k.name.split(":");
      const m = k.metadata || {};
      if (!VOTES.includes(m.o)) continue;
      const t = ((totals[profile] ||= {})[m.u || "?"] ||= { good: 0, bad: 0, fix: 0, fixes: {} });
      t[m.o]++;
      for (const [b, key] of Object.entries(m.x || {})) {
        const f = (t.fixes[b] ||= {});
        f[key] = (f[key] || 0) + 1;
      }
    }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return json({ ok: true, totals }, 200, { "cache-control": "public, max-age=300" });
}

export async function onRequestOptions() {
  return new Response(null, { headers: { "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, POST", "access-control-allow-headers": "content-type" } });
}
