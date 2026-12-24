// Fails when the JavaScript or CSS a first visit must download outgrows its
// budget. Raise a budget on purpose, in the commit that needs it.
import { readFileSync, readdirSync } from 'node:fs'
import { gzipSync } from 'node:zlib'

const KB = 1000
const BUDGETS = {
  'first-load JS': 150 * KB, // scripts index.html loads before any page chunk
  'first-load CSS': 16 * KB,
  'largest page chunk': 125 * KB,
}

const gzipped = (file) => gzipSync(readFileSync(new URL(`../dist/${file}`, import.meta.url))).length
const html = readFileSync(new URL('../dist/index.html', import.meta.url), 'utf8')
const linked = (ext) => [...html.matchAll(new RegExp(`(?:src|href)="/(assets/[^"]+\\.${ext})"`, 'g'))].map((m) => m[1])
const sum = (files) => files.reduce((total, file) => total + gzipped(file), 0)

const firstLoad = linked('js')
if (firstLoad.length === 0) throw new Error('No scripts found in dist/index.html')
const chunks = readdirSync(new URL('../dist/assets/', import.meta.url))
  .filter((f) => f.endsWith('.js') && !firstLoad.includes(`assets/${f}`))
  .map((f) => gzipped(`assets/${f}`))

const sizes = {
  'first-load JS': sum(firstLoad),
  'first-load CSS': sum(linked('css')),
  'largest page chunk': Math.max(...chunks),
}

let failed = false
for (const [name, size] of Object.entries(sizes)) {
  const over = size > BUDGETS[name]
  failed ||= over
  console.log(`${over ? 'OVER' : 'ok  '} ${name}: ${(size / KB).toFixed(1)} kB of ${BUDGETS[name] / KB} kB (gzip)`)
}
process.exit(failed ? 1 : 0)
