import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises'
import { extname } from 'node:path'
import assert from 'node:assert/strict'

const types = {
  '.bin': 'application/octet-stream',
  '.json': 'application/json',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
}
const files = {}
for (const name of await readdir('public', { recursive: true, withFileTypes: true })) {
  if (!name.isFile() || name.name === 'third-party-notices.txt') continue
  const path = name.parentPath + '/' + name.name
  const key = path.slice('public'.length)
  const type = types[extname(name.name)]
  assert.ok(type, 'Unknown asset ' + name.name)
  files[key] = 'data:' + type + ';base64,' + (await readFile(path)).toString('base64')
}
let html = await readFile('dist/index.html', 'utf8')
const js = html.match(/<script type="module"[^>]+src="([^"]+)"><\/script>/)
const css = html.match(/<link rel="stylesheet"[^>]+href="([^"]+)">/)
assert(js && css && !html.includes('modulepreload'), 'Expected one Vite JS and CSS entry')
const script = (await readFile('dist/' + js[1], 'utf8')).replace(/<\/script/gi, '<\\/script')
const styles = await readFile('dist/' + css[1], 'utf8')
html = html.replaceAll('./mark.svg', files['/mark.svg'])
html = html
  .replace(css[0], () => '<style>' + styles + '</style>')
  .replace(
    js[0],
    () =>
      '<script>globalThis.__PASSAGE_ASSETS__=' +
      JSON.stringify(files) +
      '</script>\n<script type="module">' +
      script +
      '</script>',
  )
const notices = await readFile('public/third-party-notices.txt', 'utf8')
html += '\n<!--\n' + notices + '\n-->\n'
const out = 'release/Passage-711.html'
await mkdir('release', { recursive: true })
await writeFile(out, html)
console.log(out, (Buffer.byteLength(html) / 1024 / 1024).toFixed(1) + ' MiB')
