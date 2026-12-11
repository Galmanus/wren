import { put } from "@vercel/blob";
import { clean } from "./check.js";

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).end();
  if (Number(req.headers["content-length"] || 0) > 8000) return res.status(413).end();
  const r = clean(req.body);
  if (!r) return res.status(400).end();
  try {
    await put(`${r.step}/${r.id}.json`, JSON.stringify({ ...r, at: new Date().toISOString().slice(0, 16) }), { access: "private", addRandomSuffix: false, allowOverwrite: false, contentType: "application/json" });
  } catch (e) {
    console.error("not stored:", e?.name);
    return res.status(503).end();
  }
  res.status(204).end();
}
