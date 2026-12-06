// CodeCraft demo video: captions + voice-over, recorded headless with Playwright.
// Method from the Techjays demo-video guide (Playwright recordVideo + caption bar + edge-tts + ffmpeg mix).
// The terminal scene replays the REAL output of `factory.py all` (demo/run-timed.log), sped up and labelled as such.
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { spawnSync } from 'child_process';

const ROOT = path.resolve('../..');
const PY = process.env.PYTHON || 'python';
const OUT = 'codecraft-demo.webm';
const OUT_VOICE = 'codecraft-demo-narrated.webm';
const VOICE = 'en-US-AvaNeural', RATE = '+0%', PITCH = '+0Hz', VOLUME = '+10%';
const REPO_URL = 'https://github.com/mownika-cloud/codecraft-task-factory';

fs.mkdirSync('narration', { recursive: true });
const cues = [];
let t0 = Date.now();

function wavSeconds(f) {
  const b = fs.readFileSync(f); let i = 12;
  while (i < b.length - 8) {
    const id = b.toString('ascii', i, i + 4), sz = b.readUInt32LE(i + 4);
    if (id === 'data') return sz / b.readUInt32LE(28);
    i += 8 + sz;
  }
  return 0;
}
const soften = (t) => t.replace(/: /g, '. ').replace(/"/g, '');
function narration(text) {
  text = soften(text);
  const h = crypto.createHash('md5').update('cc1-ava|' + text).digest('hex').slice(0, 10);
  const wav = `narration/${h}.wav`;
  if (!fs.existsSync(wav)) {
    fs.writeFileSync(`narration/${h}.txt`, text, 'utf8');
    const mp3 = `narration/${h}.mp3`;
    const e = spawnSync(PY, ['-m', 'edge_tts', '--voice', VOICE, '--rate', RATE, '--pitch', PITCH, '--volume', VOLUME, '--file', `narration/${h}.txt`, '--write-media', mp3], { encoding: 'utf8' });
    const c = e.status === 0 && fs.existsSync(mp3) ? spawnSync('ffmpeg', ['-y', '-v', 'error', '-i', mp3, '-ar', '24000', '-ac', '1', wav], { encoding: 'utf8' }) : { status: 1 };
    if (c.status !== 0) throw new Error('neural voice failed: ' + (e.stderr || '').slice(0, 300));
  }
  return { wav, sec: wavSeconds(wav) };
}
const speak = (text) => { const n = narration(text); cues.push({ wav: n.wav, at: Date.now() - t0 }); return n.sec; };

async function caption(page, text, ms = 4500, say = text) {
  const sec = narration(say).sec;
  await page.evaluate((t) => {
    let b = document.getElementById('demo-caption');
    if (!b) {
      b = document.createElement('div'); b.id = 'demo-caption';
      b.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:2147483647;background:rgba(12,18,40,.94);color:#fff;font:600 28px/1.35 "Segoe UI",Arial,sans-serif;padding:20px 60px;text-align:center;';
      document.body.appendChild(b);
    }
    b.textContent = t;
  }, text);
  cues.push({ wav: narration(say).wav, at: Date.now() - t0 });
  await page.waitForTimeout(Math.max(ms, sec * 1000 + 700));
}
const clearCaption = (page) => page.evaluate(() => document.getElementById('demo-caption')?.remove());

async function card(page, html, ms = 0, say = '') {
  await page.evaluate((h) => {
    let c = document.getElementById('demo-card');
    if (!c) {
      c = document.createElement('div'); c.id = 'demo-card';
      c.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:#101a33;color:#fff;font-family:"Segoe UI",Arial,sans-serif;display:flex;flex-direction:column;justify-content:center;padding:0 110px 70px;';
      document.body.appendChild(c);
    }
    c.innerHTML = h;
  }, html);
  if (say) ms = Math.max(ms, speak(say) * 1000 + 800);
  if (ms) await page.waitForTimeout(ms);
}
const clearCard = (page) => page.evaluate(() => document.getElementById('demo-card')?.remove());

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const TAG = (t) => `<div style="font-size:20px;letter-spacing:3px;text-transform:uppercase;color:#8fa0ff;font-weight:600;margin-bottom:18px">${t}</div>`;

// ---------- real data ----------
const log = fs.readFileSync(path.join(ROOT, 'demo/run-timed.log'), 'utf8').split('\n').filter(Boolean)
  .map((l) => { const [t, ...r] = l.split('\t'); return { t: parseFloat(t), text: r.join('\t').trim() }; });
const exitLine = log.find((l) => l.text.startsWith('EXIT'));
const totalMin = Math.round(((exitLine?.t ?? log[log.length - 1].t) / 60) * 10) / 10;
const lines = log.filter((l) => !l.text.startsWith('EXIT') && l.text);
const harbor = JSON.parse(fs.readFileSync(path.join(ROOT, 'evidence/harbor-results.json'), 'utf8'));
const mut = JSON.parse(fs.readFileSync(path.join(ROOT, 'evidence/mutation-results.json'), 'utf8'));
const ids = [...new Set(Object.keys(harbor).map((k) => k.split(':')[0]))].sort();
const tomlText = fs.readFileSync(path.join(ROOT, 'tasks/click-echo-json/task.toml'), 'utf8').split('\n')
  .filter((l) => /^(name|description|repository|base_commit|repository_license|task_type|fail_to_pass_count|pass_to_pass_count|environment_mode)/.test(l.trim()) || l.startsWith('[')).slice(0, 14).join('\n');

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir: 'video-out', size: { width: 1440, height: 900 } } });
const page = await context.newPage();
t0 = Date.now();

await page.setContent(`<!DOCTYPE html><html><body style="margin:0;background:#0b1020;font-family:Consolas,monospace;color:#cfe0ff">
<div style="padding:18px 30px;background:#161e3a;font:600 22px 'Segoe UI',Arial;color:#9fb0ff">Terminal - python factory/factory.py all
 <span id="lab" style="float:right;font-size:18px;color:#ffd479">real run, shown sped up (full run: ${totalMin} min)</span></div>
<div id="term" style="padding:22px 30px 130px;font-size:21px;line-height:1.5;white-space:pre-wrap;overflow:hidden;height:760px"></div></body></html>`);

// ---------- scene 1: title ----------
await card(page, `${TAG('Innodata AI Hackathon - Track 1')}<div style="font:700 96px/1.05 'Segoe UI',Arial">CodeCraft</div>
<div style="font-size:38px;margin-top:22px;color:#fff">An automated Coding Task Factory for Harbor 0.25</div>
<div style="font-size:24px;margin-top:36px;color:#b9c5ea">Akbar Basha (leader) - Anishkumar Bojan - Mownika Subramaniam</div>`, 0,
  'This is CodeCraft, our entry for the Coding Task Factory challenge. It turns a real open source repository into validated, containerized coding tasks.');

// ---------- scene 2: idea ----------
await card(page, `${TAG('How it works')}<div style="font:700 52px/1.15 'Segoe UI',Arial;margin-bottom:30px">Prove every task by running it</div>
<div style="font-size:30px;line-height:1.7;color:#c9d3ee">
1  Pin a commit of pallets/click 8.5.1<br>2  Check every reference patch applies cleanly<br>3  Run click's own tests in Docker to derive pass and fail lists<br>
4  Package each task in Harbor format<br>5  Harbor checks: do nothing = 0.0, reference solution = 1.0<br>6  Mutation-test the reference solution</div>`, 0,
  'The pipeline takes a pinned commit of pallets click. For each feature spec it proves the task is valid by actually running it in Docker, then packages it in the standard Harbor format. Here is a real run.');
await clearCard(page);

// ---------- scene 3: real run replay ----------
const seen = new Set();
const triggers = [
  [/check ok/, 'Stage 1, check: the base commit is pinned and every reference patch applies cleanly.', 'Stage one, check. The base commit is pinned, and every reference patch applies cleanly.'],
  [/baseline:/, 'Stages 2 and 3: Docker builds click at that commit and runs its own 2,410 tests to derive the pass and fail lists.', 'Stages two and three. Docker builds click at that commit and runs its own twenty four hundred tests, so the pass and fail lists come from real runs, not from us typing them.'],
  [/packaged:/, 'Stage 4: each task is packaged in Harbor format.', 'Stage four. Each task is packaged in Harbor format.'],
  [/harbor run nop/, 'Stage 5: the no-op check changes nothing and must score 0.0.', 'Stage five. Harbor first runs the no-op check, which changes nothing and must score zero.'],
  [/harbor run oracle/, 'Then the oracle check applies the reference solution and must score 1.0.', 'Then the oracle check applies the reference solution, and must score one.'],
  [/mutation:/, 'Stage 6: mutation testing breaks the solution on purpose; the tests must notice.', 'Stage six. Mutation testing breaks the reference solution on purpose, and the feature tests must notice.'],
];
let prev = lines[0].t;
for (const l of lines) {
  const gap = Math.min(Math.max((l.t - prev) * 0.05, 0.18), 1.3) * 1000; prev = l.t;
  await page.waitForTimeout(gap);
  await page.evaluate(({ text }) => {
    const d = document.createElement('div');
    d.textContent = text.replace('[factory] ', '');
    if (/OK$/.test(text)) d.style.color = '#7ee787'; else if (/FAIL/.test(text)) d.style.color = '#ff7b72';
    const t = document.getElementById('term'); t.appendChild(d); t.scrollTop = t.scrollHeight;
  }, { text: l.text });
  for (const [re, cap, say] of triggers) {
    if (!seen.has(re.source) && re.test(l.text)) { seen.add(re.source); await caption(page, cap, 3500, say); }
  }
}
await caption(page, `Whole pipeline finished in ${totalMin} minutes on a laptop: 5 tasks, all checks as expected.`, 4000,
  `The whole pipeline finished in about ${Math.round(totalMin)} minutes on a laptop. Five tasks, every check as expected.`);
await clearCaption(page);

// ---------- scene 4: task package ----------
await card(page, `${TAG('Output: one Harbor task folder')}<div style="display:flex;gap:50px;align-items:flex-start">
<pre style="font:24px/1.6 Consolas,monospace;background:#0b1020;padding:28px 34px;border-radius:14px;color:#cfe0ff;margin:0">tasks/click-echo-json/
  instruction.md     <span style="color:#8fa0ff">(only file the AI sees)</span>
  solution/
    solve.sh, solution.patch
  tests/
    test_feature.py, run_tests.py, test.sh
    fail_to_pass.json  <span style="color:#8fa0ff">(9 tests)</span>
    pass_to_pass.json  <span style="color:#8fa0ff">(2,410 tests)</span>
  environment/Dockerfile
  task.toml</pre>
<pre style="font:19px/1.55 Consolas,monospace;background:#0b1020;padding:24px 28px;border-radius:14px;color:#cfe0ff;margin:0;flex:1">${esc(tomlText)}</pre></div>`, 0,
  'Each task folder has the instruction the AI sees, a reference solution, tests with fail to pass and pass to pass lists, a Dockerfile, and a task dot toml that records the full forty character base commit.');

// ---------- scene 5: evidence ----------
let rows = '';
for (const id of ids) {
  const n = harbor[`${id}:nop`], o = harbor[`${id}:oracle`], m = mut[id] || { killed: 0, mutants: 0 };
  rows += `<tr><td>${id}</td><td style="color:#7ee787">${n.reward}</td><td style="color:#7ee787">${o.reward}</td><td>${m.killed} / ${m.mutants}</td></tr>`;
}
const tk = Object.values(mut).reduce((a, m) => a + m.killed, 0), tm = Object.values(mut).reduce((a, m) => a + m.mutants, 0);
const allOk = Object.values(harbor).every((r) => r.ok);
await card(page, `${TAG('Validation evidence')}<div style="font:700 48px/1.15 'Segoe UI',Arial;margin-bottom:24px">Harbor checks: ${allOk ? '10 of 10 as expected' : 'see report'}</div>
<table style="border-collapse:collapse;font-size:27px;width:100%"><tr style="color:#8fa0ff;font-size:19px;text-transform:uppercase;letter-spacing:1px"><th align=left style="padding:10px">Task</th><th align=left>No-op (0.0)</th><th align=left>Oracle (1.0)</th><th align=left>Mutants caught</th></tr>
${rows.replace(/<td/g, '<td style="padding:11px 10px;border-bottom:1px solid #26335f"').replace(/style="padding:11px 10px;border-bottom:1px solid #26335f" style="/g, 'style="padding:11px 10px;border-bottom:1px solid #26335f;')}</table>
<div style="font-size:26px;margin-top:22px;color:#c9d3ee">Overall: ${tk} of ${tm} mutants caught. Survivors are listed openly in the report as test gaps.</div>`, 0,
  `Harbor's two checks. Doing nothing scores zero, and the reference solution scores one. ${allOk ? 'All ten checks passed.' : ''} Mutation testing caught ${tk} of ${tm} deliberate bugs, and the survivors are listed openly as test gaps.`);
await clearCard(page);

// ---------- scene 6: the public repository ----------
try {
  await page.goto(REPO_URL, { waitUntil: 'domcontentloaded', timeout: 20000 });
  await page.waitForTimeout(1500);
  await caption(page, 'Everything is public: pipeline, five tasks, evidence and docs.', 4500,
    'Everything is public on GitHub: the pipeline, the five tasks, the evidence, and the technical document.');
  await clearCaption(page);
} catch (e) { console.log('repo page skipped:', e.message); }

// ---------- scene 7: honest scope ----------
await page.goto('about:blank');
await card(page, `${TAG('Honest scope')}<div style="font:700 50px/1.15 'Segoe UI',Arial;margin-bottom:26px">What this is, and what it is not</div>
<div style="font-size:29px;line-height:1.6;color:#c9d3ee">
The five feature specs were written with Claude and fed to the pipeline.<br>
The pipeline validates, derives, packages and checks them. It makes no model calls and does not yet invent features.<br>
One repository, one commit. Evaluating AI agents on the tasks is future work.</div>
<div style="font-size:30px;margin-top:34px;color:#fff">github.com/mownika-cloud/codecraft-task-factory</div>`, 0,
  'To be clear about scope. The five feature specs were written with Claude and fed to the pipeline. The pipeline validates, derives, packages and checks them. It makes no model calls, and it does not yet invent features by itself. Code and evidence are all in the repository. Thank you.');

const video = page.video();
await context.close();
await browser.close();
fs.copyFileSync(await video.path(), OUT);

// ---------- mix narration ----------
const args = ['-y', '-v', 'error', '-i', OUT];
cues.forEach((c) => args.push('-i', c.wav));
const parts = cues.map((c, i) => `[${i + 1}:a]adelay=${Math.max(0, Math.round(c.at))}|${Math.max(0, Math.round(c.at))}[a${i}]`);
const mix = `${parts.join(';')};${cues.map((_, i) => `[a${i}]`).join('')}amix=inputs=${cues.length}:normalize=0[aout]`;
args.push('-filter_complex', mix, '-map', '0:v', '-map', '[aout]', '-c:v', 'copy', '-c:a', 'libopus', OUT_VOICE);
const r = spawnSync('ffmpeg', args, { encoding: 'utf8' });
if (r.status !== 0) { console.log('mix failed:', r.stderr); process.exit(1); }
console.log('done', OUT, OUT_VOICE, 'cues:', cues.length);
