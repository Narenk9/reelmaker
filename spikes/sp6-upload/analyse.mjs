// usage: node analyse.mjs <log.jsonl>   Was any finished part sent again?
import fs from "node:fs";
const L = fs.readFileSync(process.argv[2], "utf8").trim().split("\n").map(JSON.parse), runs = {};
const done = new Set(), again = new Set(); let parts = 0, signs = 0;
for (const l of L) { const k = `${l.key}#${l.part}`; if (l.ev === "part") { done.add(k); parts++; } if (l.ev === "sign" && l.part) { signs++; if (done.has(k)) again.add(k); } const r = l.run && (runs[l.run] ??= { retries: 0, errors: 0 }); if (r) { if (l.ev === "start") { r.files = l.sizes.length; r.biggestMB = Math.round(Math.max(...l.sizes) / 1e6); } if (l.ev === "retry") r.retries++; if (l.ev === "error") r.errors++; if (l.ev === "finished") Object.assign(r, { good: l.good, bad: l.bad, steps: l.step }); } }
console.log(JSON.stringify({ runs, parts, partLinks: signs, finishedPartsSentAgain: again.size }, null, 1));
