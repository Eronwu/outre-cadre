// Integration test using only player actions. Freeze animation time during
// precision walking so that the path is independent of browser/GPU throughput.
import assert from 'node:assert/strict'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { mkdir, readFile, stat } from 'node:fs/promises'

const remote = process.env.PASSAGE_URL
const server = remote ? null : await preview({ preview: { host: '127.0.0.1', port: 4189 } })
const url = remote || server.resolvedUrls.local[0]
const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'chrome' })
const errors = []
const dir = remote ? 'test-results/online' : 'test-results'
await mkdir(dir, { recursive: true })
async function create(options) {
  const p = await browser.newPage(options)
  const requests = []
  p.requestList = requests
  p.setDefaultTimeout(remote ? 240000 : 24000)
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text())
  })
  p.on('response', (res) => {
    if (res.status() >= 400) errors.push(res.url())
  })
  p.on('request', (r) => {
    requests.push(r.url())
    if (!r.url().startsWith(url) && !r.url().startsWith('data:')) errors.push(r.url())
  })
  await p.addInitScript(() => {
    // Check the actual Web Audio sources, including reuse of decoded tracks.
    const start = AudioBufferSourceNode.prototype.start
    window.scoreLoops = []
    window.offsets = []
    AudioBufferSourceNode.prototype.start = function (...args) {
      const result = start.apply(this, args)
      window.scoreLoops.push(this.loop && Math.round(1000 * (this.loopEnd - this.loopStart)))
      window.offsets.push(args[1] - this.loopStart)
      return result
    }
    const raf = window.requestAnimationFrame.bind(window)
    let clock = 0,
      manual = false,
      queue = []
    window.requestAnimationFrame = (callback) =>
      raf((t) => {
        if (!manual) {
          clock = t
          callback(t)
        } else queue.push(callback)
      })
    // Tick only the renderer. UI timers and WebGL work still use real time.
    window.walkTicks = async (n) => {
      manual = true
      for (let i = 0; i < n; i++) {
        while (!queue.length) await new Promise((r) => raf(r))
        clock += 80
        const batch = queue
        queue = []
        batch.forEach((cb) => cb(clock))
      }
    }
  })
  await p.goto(url, { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  await p.waitForSelector('#loading', { state: 'hidden' })
  if (!remote) {
    const { size } = await stat('dist/world/joconde-3d.glb')
    assert.equal(Number(await p.locator('#sculpture-file').getAttribute('data-bytes')), size)
    assert(size < 5_000_000)
  }
  assert(await p.locator('#model-progress').isHidden())
  assert(!requests.some((u) => /\/(world|music)\//.test(u)), 'Hall requested a deferred asset')
  return p
}
const snap = async (p, name) => {
  await p.waitForTimeout(420)
  await p.screenshot({ path: dir + '/' + name + '.jpg', quality: 90 })
  console.log(name, await p.locator('#title').innerText())
}
// Compare the palette and placement of the sculpt with the panel from
// the same vantage point. The portrait is independently lit geometry, so
// also check that the eyes and hands remain legible against the shadows.
async function checkPortrait(page) {
  const png = await page.screenshot({ scale: 'css' })
  const errors = await page.evaluate(
    async (screen) => {
      const canvas = document.createElement('canvas')
      canvas.width = innerWidth
      canvas.height = innerHeight
      const ctx = canvas.getContext('2d', { willReadFrequently: true })
      const scale = Math.min(innerWidth / 960, innerHeight / 1431)
      const left = (innerWidth - 960 * scale) / 2
      const top = (innerHeight - 1431 * scale) / 2
      const sample = async (src, bounds) => {
        const img = new Image()
        img.src = src
        await img.decode()
        ctx.drawImage(img, ...bounds)
        return ctx.getImageData(0, 0, innerWidth, innerHeight).data
      }
      const view = await sample(screen, [0, 0])
      const art = await sample('./art/lisa.webp', [left, top, 960 * scale, 1431 * scale])
      function difference(x, y, w, h) {
        let total = 0,
          count = 0
        for (let i = Math.ceil(left + x * scale); i < left + (x + w) * scale; i++) {
          for (let j = Math.ceil(top + y * scale); j < top + (y + h) * scale; j++) {
            const at = (j * innerWidth + i) * 4
            for (let c = 0; c < 3; c++) total += Math.abs(view[at + c] - art[at + c])
            count += 3
          }
        }
        return total / count
      }
      function value(x, y, r) {
        let count = 0,
          sum = 0
        for (let i = Math.ceil(left + (x - r) * scale); i <= left + (x + r) * scale; i++) {
          for (let j = Math.ceil(top + (y - r) * scale); j <= top + (y + r) * scale; j++) {
            const at = (j * innerWidth + i) * 4
            sum += view[at] * 0.299 + view[at + 1] * 0.587 + view[at + 2] * 0.114
            count++
          }
        }
        return sum / count
      }
      const cheeks = (value(383, 385, 11) + value(477, 383, 11)) * 0.5
      const eyes = (value(388, 332, 6) + value(484, 331, 6)) * 0.5
      return {
        face: difference(355, 260, 172, 185),
        eyelids: difference(352, 308, 179, 49),
        smile: difference(387, 428, 94, 42),
        jaw: difference(373, 446, 149, 77),
        forehead: difference(380, 219, 126, 86),
        hands: difference(265, 1095, 206, 146),
        lowerFingers: difference(222, 1184, 148, 119),
        bodice: difference(263, 783, 255, 216),
        mantle: difference(508, 688, 272, 241),
        eyeContrast: cheeks - eyes,
        hairContrast: cheeks - value(611, 322, 12),
        handContrast: value(346, 1129, 21) - value(442, 1011, 21),
      }
    },
    'data:image/png;base64,' + png.toString('base64'),
  )
  console.log('Sculpt on screen', errors)
  assert(
    errors.face < 14 &&
      errors.eyelids < 17 &&
      errors.smile < 16 &&
      errors.jaw < 17 &&
      errors.forehead < 16 &&
      errors.hands < 22 &&
      errors.lowerFingers < 25 &&
      errors.bodice < 23 &&
      errors.mantle < 29 &&
      errors.eyeContrast > 80 &&
      errors.hairContrast > 98 &&
      errors.handContrast > 85,
    'Portrait colour differences and contrast on a 0–255 scale ' + JSON.stringify(errors),
  )
}
// The back of the head must occlude the bright gallery. Test a region
// wholly inside the hair, independent of the screen aspect and language.
async function checkReverse(page) {
  const { width, height } = page.viewportSize()
  const radius = Math.round(Math.min(width, height) * 0.087)
  const png = await page.screenshot({
    scale: 'css',
    clip: {
      x: Math.floor(width / 2) - radius,
      y: Math.floor(height / 2) - radius,
      width: radius * 2,
      height: radius * 2,
    },
  })
  const coverage = await page.evaluate(
    async (src) => {
      const img = new Image()
      img.src = src
      await img.decode()
      const canvas = document.createElement('canvas')
      canvas.width = img.width
      canvas.height = img.height
      const ctx = canvas.getContext('2d')
      ctx.drawImage(img, 0, 0)
      const { data } = ctx.getImageData(0, 0, img.width, img.height)
      let hair = 0
      for (let j = 0; j < data.length; j += 4) {
        const value = 0.299 * data[j] + 0.587 * data[j + 1] + 0.114 * data[j + 2]
        if (value > 6 && value < 81 && data[j] > data[j + 1]) hair++
      }
      return hair / (data.length / 4)
    },
    'data:image/png;base64,' + png.toString('base64'),
  )
  console.log('Rear coverage', coverage)
  assert(coverage > 0.975, 'Gap or unexpected surface in the hair at the back of the head')
}

try {
  const page = await create({ viewport: { width: 1280, height: 800 } })
  const models = (p) =>
    p.requestList
      .map((u) => new URL(u).pathname)
      .filter((u) => u.endsWith('.glb'))
      .map((u) => u.split('/').pop())
  const press = (key) => page.keyboard.press(key)
  const tick = (n) => page.evaluate((n) => window.walkTicks(n), n)
  async function walk(key, n) {
    await page.keyboard.down(key)
    await tick(n)
    await page.keyboard.up(key)
  }
  async function discover(n, expected) {
    assert.equal(await page.locator('#inspect').isVisible(), true, 'Missing interaction at ' + expected)
    await press('e')
    const title = await page.locator('#panel-title').innerText()
    assert.equal(title, expected)
    assert.equal(await page.locator('#count').textContent(), n + ' / 3')
    await snap(page, 'story-' + n)
    await press('Escape')
    assert.equal(await page.locator('dialog').isVisible(), false)
  }
  assert.equal(await page.locator('html').getAttribute('lang'), 'en')
  assert.equal(await page.locator('#title').innerText(), 'Mona Lisa')
  const scores = () =>
    page.requestList.filter((u) => u.includes('/music/')).map((u) => u.split('/').pop())
  const playing = () =>
    page.waitForSelector('#music[aria-pressed=true]:not([aria-busy])', { state: 'attached' })
  assert.equal(await page.locator('#music').getAttribute('aria-pressed'), 'false')
  await snap(page, 'gallery')
  await press('m')
  await playing()
  assert.deepEqual(scores(), ['room-711.mp3'])
  await page.locator('#gallery-view').click()
  await snap(page, 'full-room')
  await press('t')
  await playing()
  assert.deepEqual(scores(), ['room-711.mp3', 'feast.mp3'])
  await snap(page, 'cana')
  await press('t')
  await playing()
  assert(await page.evaluate(() => window.offsets[2] > 0.2), 'The gallery cue restarted at its opening')
  await tick(1)
  await walk('w', 4)
  // The first entry is asynchronous. The renderer clock remains frozen.
  await page.waitForSelector('body[data-scene=passage]', { state: 'attached' })
  await playing()
  assert.deepEqual(scores(), ['room-711.mp3', 'feast.mp3', 'terrace.mp3'])
  assert.equal(await page.locator('#model-progress').textContent(), 'Sculpture · 100%')
  await tick(16)
  await snap(page, 'crossing')
  await tick(15)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'valley')
  await snap(page, 'arrival')
  await checkPortrait(page)
  assert.equal(await page.locator('#version').count(), 0)
  const original = await page.locator('#subtitle').innerText()
  assert.match(original, /La Gioconda/)
  assert.equal(await page.locator('#title').innerText(), 'Painter’s view')
  await press('e')
  await tick(38)
  await snap(page, 'terrace')
  await page.locator('#painter').click()
  await tick(2)
  assert.equal(await page.locator('#title').innerText(), 'Painter’s view')
  assert.equal(await page.locator('#subtitle').innerText(), original)
  await snap(page, 'back-at-easel')
  await checkPortrait(page)
  await page.locator('#orbit').click()
  await tick(2)
  assert.equal(await page.locator('#title').innerText(), 'View in 3D')
  assert(await page.locator('#painter').isVisible())
  await snap(page, 'orbit')
  await page.locator('#closer').click()
  await page.mouse.move(700, 385)
  await page.mouse.wheel(0, -135)
  await tick(3)
  await snap(page, 'detail')
  const dragView = async (dx) => {
    await page.mouse.move(875, 385)
    await page.mouse.down()
    await page.mouse.move(875 - dx, 385, { steps: 7 })
    await page.mouse.up()
    await tick(2)
  }
  await dragView(201)
  await snap(page, 'profile')
  await dragView(315)
  await snap(page, 'reverse')
  await checkReverse(page)
  await page.locator('#farther').click()
  await walk('ArrowRight', 7)
  await press('Escape')
  await tick(2)
  assert.equal(await page.locator('#title').innerText(), 'Painter’s view')
  assert(await page.locator('#lens').isHidden())
  await press('o')
  await tick(1)
  assert(await page.locator('#lens').isVisible())
  await page.locator('#painter').click()
  await tick(2)
  await checkPortrait(page)
  await walk('w', 10)
  await walk('a', 1)
  await discover(1, 'Who sat for Leonardo?')
  await walk('d', 2)
  await walk('w', 10)
  await snap(page, 'valley')
  await walk('w', 62)
  await walk('d', 34)
  await snap(page, 'bridge')
  await playing()
  assert.deepEqual(scores(), ['room-711.mp3', 'feast.mp3', 'terrace.mp3', 'river.mp3'])
  await discover(2, 'Why do the mountains turn blue?')
  await page.locator('#language').selectOption('fr')
  assert.equal(await page.locator('#title').innerText(), 'Le pont de pierre')
  await press('e')
  assert.equal(await page.locator('#panel-title').innerText(), 'Pourquoi ce bleu au loin ?')
  assert.equal(await page.locator('#count').innerText(), '2 / 3')
  await snap(page, 'fr-bridge')
  await press('Escape')
  await page.locator('#language').selectOption('en')
  await walk('d', 39)
  await walk('w', 30)
  await snap(page, 'grove')
  await discover(3, 'A letter beyond the frame')
  await press('b')
  await tick(32)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'gallery')
  await playing()
  assert.equal(scores().length, 4)
  const played = await page.evaluate(() => window.scoreLoops)
  assert.deepEqual(played, [78000, 72000, 78000, 108000, 114000, 78000])
  assert(await page.evaluate(() => window.offsets.at(-1) > window.offsets[2]))
  await page.locator('#music').click()
  assert.equal(await page.locator('#music').getAttribute('aria-pressed'), 'false')
  await page.locator('#language').selectOption('zh')
  assert.deepEqual(models(page), ['joconde-3d.glb'])
  page.requestList.length = 0
  await page.reload()
  await page.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  assert.equal(await page.locator('#count').innerText(), '3 / 3')
  await press('j')
  assert.equal(await page.locator('button.entry:enabled').count(), 3)
  assert.equal(await page.locator('#panel-title').innerText(), '探索手记')
  await snap(page, 'journal')
  await page.locator('[data-stop="2"]').click()
  assert.equal(await page.locator('#panel-title').innerText(), '寄往画外的信')
  await press('Escape')
  await page.locator('#language').selectOption('en')
  // Enter by tapping the artwork itself. Turn around and walk back through
  // the gold frame to test the physical exit independently of the B shortcut.
  await page.mouse.click(640, 380)
  await page.waitForSelector('body[data-scene=passage]', { state: 'attached' })
  await tick(32)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'valley')
  for (let i = 0; i < 2; i++) {
    await page.mouse.move(200, 400)
    await page.mouse.down()
    await page.mouse.move(840, 400, { steps: 5 })
    await page.mouse.up()
  }
  await tick(1)
  await snap(page, 'return-frame')
  assert.equal(await page.locator('#explore span').innerText(), 'Step back through')
  await walk('w', 2)
  await tick(32)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'gallery')
  assert.deepEqual(models(page), ['joconde-3d.glb'])
  await page.close()
  const mobile = await create({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })
  await snap(mobile, 'mobile')
  await mobile.locator('#enter').tap()
  await mobile.waitForSelector('body[data-scene=valley]', { state: 'attached' })
  await snap(mobile, 'mobile-valley')
  await checkPortrait(mobile)
  assert(!mobile.requestList.some((u) => u.includes('/music/')))
  await mobile.locator('#language').selectOption('fr')
  assert.equal(await mobile.locator('#title').textContent(), 'Vue du peintre')
  assert.deepEqual(models(mobile), ['joconde-3d.glb'])
  const touch = await mobile.context().newCDPSession(mobile)
  const gesture = (type, touchPoints) => touch.send('Input.dispatchTouchEvent', { type, touchPoints })
  await mobile.locator('#orbit').tap()
  await mobile.waitForSelector('body.orbiting', { state: 'attached' })
  assert.equal(await mobile.locator('#title').textContent(), 'Vue à 360°')
  assert(await mobile.locator('#joystick').isHidden())
  const pair = (distance) => [
    { id: 1, x: 195 - distance, y: 377 },
    { id: 2, x: 195 + distance, y: 377 },
  ]
  await gesture('touchStart', pair(69))
  await gesture('touchMove', pair(88))
  await gesture('touchMove', pair(105))
  await gesture('touchEnd', [])
  await snap(mobile, 'orbit-phone')
  await gesture('touchStart', [{ x: 257, y: 379 }])
  await gesture('touchMove', [{ x: 51, y: 379 }])
  await gesture('touchEnd', [])
  await mobile.locator('#language').selectOption('zh')
  assert.equal(await mobile.locator('#title').textContent(), '环绕查看')
  assert.equal(await mobile.locator('#closer').getAttribute('aria-label'), '拉近')
  await snap(mobile, 'reverse-phone')
  await checkReverse(mobile)
  await mobile.locator('#painter').tap()
  await mobile.waitForSelector('body.orbiting', { state: 'detached' })
  await mobile.locator('#language').selectOption('fr')
  await checkPortrait(mobile)
  assert.equal(await mobile.locator('#version').count(), 0)
  await mobile.locator('#help').tap()
  assert.equal(await mobile.locator('#panel-title').innerText(), 'Guide de visite')
  assert.equal(await mobile.locator('#motion').inputValue(), 'auto')
  assert.equal(
    await mobile
      .locator('#motion')
      .locator('..')
      .evaluate((el) => el.firstChild.textContent),
    'Mouvements de la Joconde',
  )
  await mobile.locator('#motion').selectOption('off')
  assert.equal(await mobile.locator('#scenery').inputValue(), 'auto')
  await mobile.locator('#scenery').selectOption('off')
  assert(await mobile.locator('#water-hint').isHidden())
  await mobile.locator('#scenery').selectOption('on')
  assert.equal(await mobile.locator('#motion').inputValue(), 'off')
  assert(await mobile.locator('#water-hint').isVisible())
  await mobile.locator('#close-panel').tap()
  await mobile.locator('#language').selectOption('en')
  await mobile.locator('#explore').tap()
  await mobile.waitForSelector('#inspect', { state: 'visible' })
  await snap(mobile, 'mobile-terrace')
  await mobile.locator('#inspect').tap()
  assert.equal(await mobile.locator('#panel-title').innerText(), 'Who sat for Leonardo?')
  await mobile.locator('#close-panel').tap()
  const stick = await mobile.locator('#joystick').boundingBox()
  const center = { x: stick.x + stick.width / 2, y: stick.y + stick.height / 2 }
  await gesture('touchStart', [center])
  await gesture('touchMove', [{ ...center, y: center.y - 30 }])
  await mobile.locator('#title').filter({ hasText: 'River valley' }).waitFor({ timeout: 10000 })
  await gesture('touchEnd', [])
  await touch.detach()
  await snap(mobile, 'mobile-path')
  await mobile.locator('#exit').tap()
  await mobile.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  await mobile.locator('#help').tap()
  assert.equal(await mobile.locator('#panel-title').innerText(), 'Visitor guide')
  const [file] = await Promise.all([
    mobile.waitForEvent('download'),
    mobile.locator('#panel a[download]').tap(),
  ])
  assert.equal(file.suggestedFilename(), 'Passage-711.html')
  const path = dir + '/Passage-711.html'
  await file.saveAs(path)
  const copy = await readFile(path, 'utf8')
  assert(copy.includes('globalThis.__PASSAGE_ASSETS__='))
  assert(!copy.includes('data-download='))
  assert(!copy.includes('rel="preload"'))
  assert(copy.includes('/world/joconde-3d.glb'))
  for (const song of ['room-711', 'feast', 'terrace', 'river'])
    assert(copy.includes('/music/' + song + '.mp3'))
  assert(!copy.includes('/world/reverse.webp'))
  assert(!/caterina/i.test(copy))
  if (!remote) assert(copy === (await readFile('release/Passage-711.html', 'utf8')))
  await mobile.locator('#close-panel').tap()
  await mobile.close()
  const direct = await browser.newPage({ viewport: { width: 1180, height: 820 }, hasTouch: true })
  direct.on('pageerror', (e) => errors.push(e.message))
  direct.setDefaultTimeout(remote ? 240000 : 24000)
  for (const view of ['orbit', 'portrait']) {
    const link = new URL(url)
    link.searchParams.set('view', view)
    link.searchParams.set('lang', 'zh')
    await direct.goto(link.href)
    await direct.waitForSelector('body[data-scene=valley]', { state: 'attached' })
    await direct.waitForSelector('#loading', { state: 'hidden' })
    assert.equal(await direct.locator('#title').innerText(), view === 'orbit' ? '环绕查看' : '画家视角')
    if (view === 'orbit') {
      await snap(direct, 'direct-zh')
      // The face fills this crop. Keep the scenery still throughout,
      // including when the visitor explicitly enables just the sitter.
      const face = () => direct.screenshot({ clip: { x: 397, y: 288, width: 304, height: 226 } })
      await direct.emulateMedia({ reducedMotion: 'reduce' })
      await direct.waitForTimeout(150)
      const rest = await face()
      await direct.waitForTimeout(1090)
      assert((await face()).equals(rest), 'System reduced motion did not hold the painted pose')
      await direct.locator('#help').click()
      await direct.locator('#motion').selectOption('on')
      assert.equal(await direct.locator('#scenery').inputValue(), 'auto')
      await direct.locator('#close-panel').click()
      await direct.waitForTimeout(3320)
      assert(!(await face()).equals(rest), 'The sitter did not move')
      await direct.locator('#help').click()
      await direct.locator('#motion').selectOption('off')
      await direct.locator('#close-panel').click()
      await direct.emulateMedia({ reducedMotion: 'no-preference' })
      await direct.waitForTimeout(1230)
      assert((await face()).equals(rest), 'Turning off motion did not restore the portrait')
      await direct.locator('#painter').click()
      await direct.waitForSelector('body.orbiting', { state: 'detached' })
    } else {
      await direct.locator('#help').click()
      assert.equal(await direct.locator('#motion').inputValue(), 'off')
      await direct.locator('#motion').selectOption('auto')
      await direct.locator('#close-panel').click()
    }
    await checkPortrait(direct)
    await direct.locator('#exit').click()
    await direct.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  }
  // The study links start on foot. Freeze the scene with the operating
  // system setting, then override it and check the rendered pixels.
  await direct.emulateMedia({ reducedMotion: 'reduce' })
  for (const [view, label] of [
    ['easel', '画架'],
    ['bridge', '石桥'],
    ['grove', '柏树林'],
  ]) {
    const link = new URL(url)
    link.searchParams.set('lang', 'zh')
    link.searchParams.set('view', view)
    await direct.goto(link.href)
    await direct.waitForSelector('body[data-scene=valley]', { state: 'attached' })
    await direct.waitForSelector('#loading', { state: 'hidden' })
    assert((await direct.locator('#inspect span').innerText()).includes(label))
    if (view === 'bridge') {
      const shot = () => direct.screenshot({ clip: { x: 440, y: 344, width: 316, height: 170 } })
      const still = await shot()
      await direct.waitForTimeout(220)
      assert((await shot()).equals(still), 'Reduced motion did not still the water')
      await direct.locator('#help').click()
      assert(await direct.locator('#water-hint').isHidden())
      await direct.emulateMedia({ reducedMotion: 'no-preference' })
      await direct.locator('#water-hint').waitFor({ state: 'visible' })
      await direct.emulateMedia({ reducedMotion: 'reduce' })
      await direct.locator('#water-hint').waitFor({ state: 'hidden' })
      await direct.locator('#scenery').selectOption('on')
      await direct.locator('#close-panel').click()
      await direct.mouse.click(570, 424)
      assert(await direct.locator('#panel').isHidden(), 'Water tap opened the journal')
      await direct.waitForTimeout(360)
      assert(!(await shot()).equals(still), 'Water did not resume')
      await direct.mouse.click(776, 617)
      assert(await direct.locator('#panel').isVisible())
      assert.equal(await direct.locator('#panel-title').innerText(), '远山为何泛蓝？')
      await direct.locator('#close-panel').click()
      // On a wide touchscreen the compass sits below the note. The tap
      // that opens it must not also close it via the backdrop.
      await direct.setViewportSize({ width: 1280, height: 800 })
      await direct.touchscreen.tap(555, 422)
      assert(await direct.locator('#panel').isHidden())
      await direct.touchscreen.tap(825, 663)
      await direct.locator('#panel-title').filter({ hasText: '远山为何泛蓝？' }).waitFor()
      await direct.touchscreen.tap(1210, 337)
      assert(await direct.locator('#panel').isHidden())
      await direct.setViewportSize({ width: 1180, height: 820 })
    }
    if (view === 'grove') {
      await direct.locator('#help').click()
      assert.equal(await direct.locator('#scenery').inputValue(), 'on')
      await direct.locator('#close-panel').click()
    }
    await snap(direct, 'study-' + view)
    await direct.locator('#painter').click()
    await direct.locator('#title').filter({ hasText: '画家视角' }).waitFor()
  }
  await direct.close()
  assert.deepEqual(errors, [])
  console.log('PASS · three discoveries, both portals, persistence, touch, download, no failed requests')
  if (!remote) {
    // A blocked script must not leave visitors on an endless progress bar.
    const blocked = await browser.newPage()
    await blocked.clock.install()
    await blocked.route('**/*.js', (route) => route.abort())
    await blocked.goto(url)
    await blocked.clock.fastForward(16000)
    assert(await blocked.locator('#download').isVisible())
    assert(await blocked.locator('#retry').isVisible())
    await blocked.close()
    const noModel = await browser.newPage()
    await noModel.route(/\.glb(\?|$)/, (route) => route.abort())
    await noModel.goto(url)
    await noModel.locator('#enter').click()
    await noModel.locator('#toast.visible').waitFor()
    assert.match(await noModel.locator('#toast').innerText(), /retry/)
    assert.equal(await noModel.locator('body').getAttribute('data-scene'), 'gallery')
    await noModel.unrouteAll()
    await noModel.locator('#enter').click()
    await noModel.waitForSelector('body[data-scene=valley]', { state: 'attached' })
    await noModel.route(/\.glb(\?|$)/, (route) => route.abort())
    await noModel.goto(url + '?view=orbit')
    await noModel.locator('#recovery').waitFor({ timeout: 10000 })
    assert(await noModel.locator('#model-progress').isHidden())
    assert(await noModel.locator('#download').isVisible())
    await noModel.close()
    // Defer the GLB until the user cancels, then re-enter with the same request.
    const pending = await browser.newPage()
    let release,
      count = 0
    const hold = new Promise((resolve) => {
      release = resolve
    })
    await pending.route(/\.glb(\?|$)/, async (route) => {
      count++
      await hold
      await route.continue()
    })
    await pending.goto(url)
    const request = pending.waitForRequest(/\.glb(\?|$)/)
    await pending.locator('#enter').click()
    await request
    await pending.locator('#language').selectOption('zh')
    assert.match(await pending.locator('#enter').innerText(), /正在打开画中世界/)
    await pending.locator('#enter[data-opening]').click()
    assert.equal(await pending.locator('#enter').getAttribute('data-opening'), null)
    const fetched = pending.waitForResponse(/\.glb(\?|$)/)
    release()
    await (await fetched).finished()
    await pending.waitForTimeout(900)
    assert.equal(await pending.locator('body').getAttribute('data-scene'), 'gallery')
    await pending.locator('#enter').click()
    await pending.waitForSelector('body[data-scene=valley]', { state: 'attached' })
    assert.equal(count, 1)
    await pending.close()
    // A missing texture should show the recovery controls straight away.
    const missing = await browser.newPage()
    await missing.route('**/lisa.webp', (route) => route.abort())
    await missing.goto(url)
    await missing.locator('#recovery').waitFor({ timeout: 10000 })
    assert.match(await missing.locator('#loading span').textContent(), /files/)
    assert(await missing.locator('#download').isVisible())
    await missing.unrouteAll()
    await missing.locator('#retry').click()
    await missing.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
    await missing.close()
    console.log('PASS · blocked JavaScript, missing sculpture, missing painting and retry')
  }
} finally {
  if (errors.length) console.error(errors)
  await browser.close()
  await server?.close()
}
