// node render.mjs [scene ...]     redraws the README pictures. Needs Chrome, poppler (pdftoppm, pdftocairo) and libwebp (cwebp, img2webp).
// Drawings are printed to PDF and turned into SVG with the letters as outlines, so they look the same on every computer.
import {spawn, execFileSync as run} from 'node:child_process'
import {mkdtempSync, rmSync, writeFileSync, readFileSync, mkdirSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {dirname, join} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'

const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '../../..'), out = join(here, '..')
const tmp = mkdtempSync(join(tmpdir(), 'book-craft-')), only = process.argv.slice(2), want = s => !only.length || only.includes(s)
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const alt = JSON.parse(readFileSync(join(here, 'alt.json'), 'utf8'))
const books = {fa: 'fa-tea', en: 'en-tide'}, pages = join(tmp, 'pages')
mkdirSync(pages)
for (const [l, d] of Object.entries(books)) run('pdftoppm', ['-r', '150', '-png', join(root, 'examples', d, 'book.pdf'), join(pages, l)])

const p = spawn(chrome, ['--headless', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--remote-debugging-port=0', `--user-data-dir=${join(tmp, 'c')}`, 'about:blank'], {stdio: ['ignore', 'ignore', 'pipe']})
const ws = new WebSocket(await new Promise(r => { let b = ''; p.stderr.on('data', d => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]) }) }))
await new Promise(r => ws.onopen = r)
let id = 0; const wait = {}
ws.onmessage = e => { const m = JSON.parse(e.data); if (wait[m.id]) { m.error ? wait[m.id][1](new Error(m.error.message)) : wait[m.id][0](m.result); delete wait[m.id] } }
let session; const cdp = (method, params = {}) => new Promise((a, b) => { wait[++id] = [a, b]; ws.send(JSON.stringify({id, method, params, sessionId: session})) })
const {targetId} = await cdp('Target.createTarget', {url: 'about:blank'})
session = (await cdp('Target.attachToTarget', {targetId, flatten: true})).sessionId
const js = async x => { const r = await cdp('Runtime.evaluate', {expression: x, awaitPromise: true, returnByValue: true}); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value }

async function open(s, l, extra = {}) {
  const u = pathToFileURL(join(here, 'scenes.html')); u.search = new URLSearchParams({s, l, pages: pathToFileURL(pages).href, ...extra})
  session && await cdp('Emulation.setDeviceMetricsOverride', {width: 1200, height: 800, deviceScaleFactor: 1, mobile: false})
  await cdp('Page.navigate', {url: u.href})
  for (let i = 0; i < 200; i++) { const r = await js('window.ready||null'); if (r) return r; await new Promise(r => setTimeout(r, 25)) }
  throw new Error(`${s} ${l} did not load`)
}
const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;')
async function svg(name, s, l, extra) {
  const [w, h] = await open(s, l, extra), pdf = join(tmp, 'x.pdf'), f = join(tmp, 'x.svg')
  const wide = await js('document.documentElement.scrollWidth'); if (wide > w) console.log(`  ${s}: content is ${wide} wide, page ${w}`)
  await js(`document.head.insertAdjacentHTML('beforeend','<style>@page{size:${w}px ${h}px;margin:0}</style>')`)
  writeFileSync(pdf, Buffer.from((await cdp('Page.printToPDF', {preferCSSPageSize: true, printBackground: true})).data, 'base64'))
  run('pdftocairo', ['-svg', '-f', '1', '-l', '1', pdf, f])
  const file = name + (l === 'fa' ? '-fa' : ''), text = alt[name][l]
  let x = readFileSync(f, 'utf8').replace(/<\?xml[^>]*>\s*/, '').replace(/<svg ([^>]*?)width="[^"]*" height="[^"]*"/, `<svg $1width="${w}" height="${h}" role="img" aria-label="${esc(text).replace(/"/g, '&quot;')}"`)
  x = x.replace(/viewBox="[^"]*"/, `viewBox="0 0 ${w * .75} ${h * .75}"`).replace(/(<svg[^>]*>)/, `$1\n<title>${esc(text)}</title>`).replace(/(\d+\.\d{2})\d+/g, '$1')
  writeFileSync(join(out, file + '.svg'), x); console.log(file + '.svg', (x.length / 1024 | 0) + ' KB')
}
async function shot(file, w, h, scale) {
  await cdp('Emulation.setDefaultBackgroundColorOverride', {color: {r: 0, g: 0, b: 0, a: 0}})
  await cdp('Emulation.setDeviceMetricsOverride', {width: w, height: h, deviceScaleFactor: scale, mobile: false})
  writeFileSync(file, Buffer.from((await cdp('Page.captureScreenshot', {format: 'png', clip: {x: 0, y: 0, width: w, height: h, scale: 1}})).data, 'base64'))
}
const guard = l => { // the numbers and phrases in the picture come from the tool itself
  const d = join(root, 'examples', books[l]); let t
  try { t = run('python3', [join(root, 'skills/book-craft/scripts/book.py'), 'guard', join(d, 'raw.md'), join(d, 'edited.md'), '--lang', l === 'fa' ? 'fa' : 'en-GB', '--json'], {encoding: 'utf8'}) } catch (e) { t = e.stdout } // exit 1 = something is missing
  const g = JSON.parse(t), v = g.stats.voice, fa = l === 'fa', q = g.missing.find(x => x[0] === 'open question'), cut = g.reworded.slice(0, 3)
  return JSON.stringify({
    m: [[fa ? 'کلمه' : 'words', g.stats.words_before, g.stats.words_after], [fa ? 'کلمه در هر جمله' : 'words per sentence', v.before.words_per_sentence, v.after.words_per_sentence],
        [fa ? 'اول‌شخص در هزار' : 'first person per 1,000', v.before.first_person_per_1000, v.after.first_person_per_1000]],
    r: [[fa ? 'گم شد' : 'missing', q[1], 'red'], ...cut.map(c => [fa ? 'عوض شد' : 'reworded', `${c[1]} ← ${c[2] || (fa ? '(حذف)' : '(cut)')}`.replace('←', fa ? '←' : '→')]),
        [fa ? 'بند بی‌جفت' : 'lost paragraphs', String(g.paragraphs_missing.length).replace(/\d/g, x => fa ? '۰۱۲۳۴۵۶۷۸۹'[x] : x), 'blue']]})
}
const n = (l, i) => `${l}-${String(i).padStart(2, '0')}`
const shown = {fa: [5, 9, 11, 12, 13, 15], en: [3, 7, 9, 10, 11, 13]}, front = {fa: [11, 13], en: [9, 13]}

for (const l of ['fa', 'en']) {
  for (const s of ['marks', 'flow', 'learn', 'quotes', 'trims']) if (want(s)) await svg(s, s, l)
  if (want('guard')) await svg('guard', 'guard', l, {g: guard(l)})
  if (want('head')) for (let i = 1; i <= 7; i++) await svg('head-' + i, 'head', l, {n: i})
  if (want('pages')) {
    const [w, h] = await open('pages', l, {f: shown[l].map(i => n(l, i)).join()}), png = join(tmp, 'pages.png'); await shot(png, w, h, 1.6)
    run('cwebp', ['-quiet', '-q', '84', '-alpha_q', '100', png, '-o', join(out, `pages${l === 'fa' ? '-fa' : ''}.webp`)]); console.log('pages', l)
  }
  if (want('hero')) {
    run('cp', [join(pages, n(l, front[l][0]) + '.png'), join(pages, l + '-a.png')]); run('cp', [join(pages, n(l, front[l][1]) + '.png'), join(pages, l + '-b.png')])
    const [w, h] = await open('hero', l), args = [], fps = 14; let last, held = 0
    const len = await js('LEN'), push = ms => { if (last) args.push('-d', String(ms), last) }
    for (let i = 0; i <= len * fps; i++) {
      await js(`at(${i / fps})`); const f = join(tmp, `h${l}${i}.png`); await shot(f, w, h, 1.35)
      const same = last && readFileSync(f).equals(readFileSync(last))
      if (!same) { push(held); last = f; held = 0 }
      held += 1000 / fps | 0
    }
    push(held)
    run('img2webp', ['-loop', '0', '-lossy', '-q', '72', '-m', '4', ...args, '-o', join(out, `hero${l === 'fa' ? '-fa' : ''}.webp`)]); console.log('hero', l, args.length / 3 + ' frames')
  }
}
ws.close(); p.kill(); await new Promise(r => p.on('exit', r)); rmSync(tmp, {recursive: true, force: true, maxRetries: 5})
