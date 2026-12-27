import { readFile, writeFile, mkdir, readdir, stat, rm } from 'node:fs/promises'
import { extname } from 'node:path'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'

const types = {
  '.glb': 'model/gltf-binary',
  '.bin': 'application/octet-stream',
  '.json': 'application/json',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg',
}
const files = {}
for (const name of await readdir('public', { recursive: true, withFileTypes: true })) {
  if (!name.isFile() || name.name === 'third-party-notices.txt') continue
  const path = name.parentPath + '/' + name.name
  const key = path.slice('public'.length).replace('/world/ridges.bin', '/world/ridges-v1.bin')
  // Finder can leave directory metadata next to the reference painting.
  if (name.name === '.DS_Store') {
    await rm('dist' + key, { force: true })
    continue
  }
  const type = types[extname(name.name)]
  assert.ok(type, 'Unknown asset ' + name.name)
  // Read the post-build assets so Pages and the offline copy share one mesh.
  files[key] = 'data:' + type + ';base64,' + (await readFile('dist' + key)).toString('base64')
}
let html = await readFile('dist/index.html', 'utf8')
// Only a direct link into the painting activates the preload. Ordinary
// gallery visits leave the sculpture on the server until entry.
const mesh = '/world/joconde-3d.glb'
const revision = createHash('sha256').update(files[mesh]).digest('hex').slice(0, 12)
const { size } = await stat('dist' + mesh)
const preload = `<link id="sculpture-file" as="fetch" href=".${mesh}?v=${revision}" data-bytes="${size}" crossorigin />`
const web = html
  .replace('<body>', '<body data-download="./Passage-711.html">')
  .replace('</head>', '  ' + preload + '\n  </head>')
assert(web.includes('data-download=') && web.includes(preload), 'Missing web download or preload')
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
await Promise.all([
  writeFile(out, html),
  writeFile('dist/Passage-711.html', html),
  writeFile('dist/index.html', web),
])
console.log(out, (Buffer.byteLength(html) / 1024 / 1024).toFixed(1) + ' MiB')
