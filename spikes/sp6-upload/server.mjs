// Throwaway: serves the test page and signs short-lived R2 links for one random address. Logs sizes and events, never file names.
import http from "node:http"; import fs from "node:fs"; import crypto from "node:crypto";
import { S3Client, PutObjectCommand, DeleteObjectCommand, CreateMultipartUploadCommand, CompleteMultipartUploadCommand, AbortMultipartUploadCommand, ListPartsCommand, UploadPartCommand, HeadObjectCommand } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";
const e = process.env, B = e.R2_BUCKET, T = crypto.randomBytes(16).toString("hex");
const s3 = new S3Client({ region: "auto", endpoint: e.S3_ENDPOINT || `https://${e.R2_ACCOUNT_ID}.r2.cloudflarestorage.com`, forcePathStyle: !!e.S3_ENDPOINT, credentials: { accessKeyId: e.R2_ACCESS_KEY_ID, secretAccessKey: e.R2_SECRET_ACCESS_KEY }, requestChecksumCalculation: "WHEN_REQUIRED" });
fs.writeFileSync(".url", "/" + T + "/");
const log = o => fs.appendFileSync("/out/log.jsonl", JSON.stringify({ at: new Date().toISOString(), ...o }) + "\n");
const KEY = /^sp6\/[a-z0-9]{8}\/\d{1,3}$/;
function command({ method, key: Key, uploadId: UploadId, partNumber: PartNumber, partNumberMarker, contentType: ContentType }) {
  const b = { Bucket: B, Key };
  if (method === "PUT") return PartNumber ? new UploadPartCommand({ ...b, UploadId, PartNumber }) : new PutObjectCommand({ ...b, ContentType });
  if (method === "POST") return UploadId ? new CompleteMultipartUploadCommand({ ...b, UploadId }) : new CreateMultipartUploadCommand(b);
  if (method === "GET" && UploadId) return new ListPartsCommand({ ...b, UploadId, PartNumberMarker: partNumberMarker });
  if (method === "DELETE") return UploadId ? new AbortMultipartUploadCommand({ ...b, UploadId }) : new DeleteObjectCommand(b);
}
http.createServer(async (q, r) => {
  const send = (c, b, t = "application/json") => { r.writeHead(c, { "content-type": t, "cache-control": "no-store", "referrer-policy": "no-referrer" }); r.end(b); };
  if (!q.url.startsWith(`/${T}/`)) return send(404, "{}");
  const p = q.url.slice(T.length + 2);
  try {
    if (q.method === "GET") return p === "" ? send(200, fs.readFileSync("src/index.html"), "text/html; charset=utf-8") : p === "app.js" ? send(200, fs.readFileSync("src/app.js"), "text/javascript") : send(404, "{}");
    let d = ""; for await (const c of q) { d += c; if (d.length > 2e5) return send(413, "{}"); } const j = JSON.parse(d);
    if (p === "log") { log(j); return send(200, "{}"); }
    if (!KEY.test(j.key)) return send(400, "{}");
    if (p === "sign") { const c = command(j); if (!c) return send(400, "{}"); log({ ev: "sign", key: j.key, m: j.method, part: j.partNumber, mp: !!j.uploadId }); return send(200, JSON.stringify({ url: await getSignedUrl(s3, c, { expiresIn: 900 }) })); }
    if (p === "verify") { const h = await s3.send(new HeadObjectCommand({ Bucket: B, Key: j.key })); const ok = h.ETag.replaceAll('"', "") === j.etag && h.ContentLength === j.size; log({ ev: "verify", key: j.key, size: j.size, ok }); return send(200, JSON.stringify({ ok })); }
    send(404, "{}");
  } catch (x) { log({ ev: "server-error", p, name: x.name }); send(500, "{}"); }
}).listen(8787, () => console.log("ready"));
