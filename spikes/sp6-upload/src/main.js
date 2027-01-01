import Uppy from "@uppy/core"; import AwsS3 from "@uppy/aws-s3"; import { createMD5, md5 } from "hash-wasm";
const $ = i => document.getElementById(i), run = Math.random().toString(36).slice(2, 10).padEnd(8, "0"), CHUNK = 8 * 1024 * 1024;
const post = (p, o) => fetch(p, { method: "POST", body: JSON.stringify(o), keepalive: p === "log" });
const queue = []; let sending = false;
async function flush() { if (sending) return; sending = true; while (queue.length) { try { if (!(await post("log", queue[0])).ok) break; queue.shift(); } catch { break; } } sending = false; }
const log = (ev, o = {}) => { queue.push({ run, ev, t: Date.now(), ...o }); flush(); }; setInterval(flush, 3000);
log("open", { ua: navigator.userAgent });
let n = 0, good = 0, bad = 0, checked = 0, total = 0, done = false, lock;
const u = new Uppy({ autoProceed: false });
u.use(AwsS3, { limit: 3, shouldUseMultipart: f => f.size > CHUNK, getChunkSize: () => CHUNK, generateObjectKey: f => f.meta.key,
  signRequest: async q => { for (let i = 0; ; i++) { try { const r = await post("sign", q); if (r.ok) return r.json(); throw Error("sign " + r.status); } catch (e) { if (i > 7) throw e; await new Promise(s => setTimeout(s, 1000 * (i + 1))); } } } });
async function etag(b) {
  if (b.size <= CHUNK) return md5(new Uint8Array(await b.arrayBuffer()));
  const all = await createMD5(), h = await createMD5(); all.init(); let k = 0;
  for (let i = 0; i < b.size; i += CHUNK, k++) { h.init(); h.update(new Uint8Array(await b.slice(i, i + CHUNK).arrayBuffer())); all.update(h.digest("binary")); }
  return all.digest() + "-" + k;
}
const show = () => { const s = u.getState(); $("p").value = s.totalProgress / 100; $("s").textContent = `${good} of ${total} files safely stored` + (bad ? `, ${bad} damaged` : "") + ` (${s.totalProgress}%)`; };
u.on("progress", show); u.on("s3-multipart:part-uploaded", (f, p) => log("part", { key: f.meta.key, part: p.PartNumber }));
let chain = Promise.resolve();
u.on("upload-success", f => { chain = chain.then(async () => { for (;;) try { const r = await post("verify", { key: f.meta.key, size: f.size, etag: await etag(f.data) }); if (!r.ok) throw 0; (await r.json()).ok ? good++ : bad++; break; } catch { await new Promise(s => setTimeout(s, 3000)); } checked++; show(); if (checked === total) finish(); }); });
u.on("upload-error", (f, e) => { log("error", { key: f?.meta.key, msg: String(e?.message).slice(0, 120), hidden: document.hidden }); setTimeout(() => { if (!done && navigator.onLine && !document.hidden) { log("retry"); u.retryAll(); } }, 4000); });
const again = () => { if (total && !done && !document.hidden && u.getFiles().some(f => f.error)) { log("retry"); u.retryAll(); } };
const steps = [["Now open another app, such as Instagram, for 1 minute. Then come back here.", "hide"], ["Now lock your phone for 1 minute. Then unlock it and come back here.", "hide"], ["Now turn on airplane mode for 30 seconds, then turn it off again.", "net"]];
let step = -1, hid = Infinity, off = Infinity, live = false;
function nextStep() { step++; showStep(); }
function showStep() { if (done) return; live = true; hid = off = Infinity; $("task").textContent = step < steps.length ? `Step ${step + 1} of 3: ${steps[step][0]}` : "All 3 steps done. Keep this page open until the upload finishes."; log("step", { step }); }
document.addEventListener("visibilitychange", () => { log(document.hidden ? "hidden" : "visible", { pct: u.getState().totalProgress }); if (document.hidden) hid = Date.now(); else { again(); if (live && steps[step]?.[1] === "hide" && Date.now() - hid > 20000) nextStep(); } });
addEventListener("offline", () => { off = Date.now(); log("offline"); }); addEventListener("online", () => { log("online"); setTimeout(again, 2000); if (live && steps[step]?.[1] === "net" && Date.now() - off > 10000) nextStep(); });
addEventListener("pagehide", () => log("pagehide"));
function finish() { done = true; live = false; log("finished", { good, bad, step }); show(); $("task").textContent = `Finished: ${good} of ${total} files arrived complete.` + (step < 3 ? " It was too quick to try every step. Please choose another long video to continue." : " Tell Claude it's done."); if (step < 3) { $("pick").hidden = false; document.querySelector("label.b").textContent = "Choose another long video"; $("f").value = ""; } }
$("f").onchange = async ev => { const files = [...ev.target.files]; if (!files.length) return; total += files.length; done = false; $("pick").hidden = true; $("run").hidden = false;
  for (const f of files) { const id = u.addFile({ name: `${n}-${f.name}`, type: f.type, data: f, meta: { key: `sp6/${run}/${n++}` } }); void id; }
  log("start", { sizes: files.map(f => f.size), types: files.map(f => f.type) }); show(); setTimeout(step < 0 ? nextStep : showStep, 3000); u.upload().catch(() => {}); };
