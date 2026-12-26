// Integration test using only player actions. Freeze animation time during
// precision walking so that the path is independent of browser/GPU throughput.
import assert from 'node:assert/strict'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { mkdir } from 'node:fs/promises'

const server = await preview({ preview: { host: '127.0.0.1', port: 4189, strictPort: false } })
const url = server.resolvedUrls.local[0]
const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'chrome' })
const errors = []
const dir = 'test-results'
await mkdir(dir, { recursive: true })
async function create(options) {
  const p = await browser.newPage(options)
  p.setDefaultTimeout(16000)
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text())
  })
  p.on('response', (res) => {
    if (res.status() >= 400) errors.push(res.url())
  })
  p.on('request', (r) => {
    if (!r.url().startsWith(url) && !r.url().startsWith('data:')) errors.push(r.url())
  })
  await p.addInitScript(() => {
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
  await p.goto(url)
  await p.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  await p.waitForSelector('#loading', { state: 'hidden' })
  return p
}
const snap = async (p, name) => {
  await p.waitForTimeout(420)
  await p.screenshot({ path: dir + '/' + name + '.jpg', quality: 90 })
  console.log(name, await p.locator('#title').innerText())
}
try {
  const page = await create({ viewport: { width: 1280, height: 800 } })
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
  await snap(page, 'gallery')
  await page.locator('#gallery-view').click()
  await snap(page, 'full-room')
  await press('t')
  await snap(page, 'cana')
  await press('t')
  await tick(1)
  await walk('w', 4)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'passage')
  await tick(16)
  await snap(page, 'crossing')
  await tick(15)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'valley')
  await snap(page, 'arrival')
  assert.equal(await page.locator('#title').innerText(), '画家视角')
  await press('e')
  await tick(38)
  await snap(page, 'terrace')
  await page.locator('#painter').click()
  await tick(2)
  assert.equal(await page.locator('#title').innerText(), '画家视角')
  await walk('w', 10)
  await walk('a', 1)
  await discover(1, '她在为谁而坐？')
  await walk('d', 2)
  await walk('w', 10)
  await snap(page, 'valley')
  await walk('w', 62)
  await walk('d', 34)
  await snap(page, 'bridge')
  await discover(2, '远山为何泛蓝？')
  await walk('d', 39)
  await walk('w', 30)
  await snap(page, 'grove')
  await discover(3, '寄往画外的信')
  await press('b')
  await tick(32)
  assert.equal(await page.locator('body').getAttribute('data-scene'), 'gallery')
  await page.reload()
  await page.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  assert.equal(await page.locator('#count').innerText(), '3 / 3')
  await press('j')
  assert.equal(await page.locator('button.entry:enabled').count(), 3)
  await snap(page, 'journal')
  await page.close()
  const mobile = await create({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })
  await snap(mobile, 'mobile')
  await mobile.locator('#enter').tap()
  await mobile.waitForSelector('body[data-scene=valley]', { state: 'attached' })
  await snap(mobile, 'mobile-valley')
  await mobile.locator('#explore').tap()
  await mobile.waitForSelector('#inspect', { state: 'visible' })
  await snap(mobile, 'mobile-terrace')
  await mobile.locator('#inspect').tap()
  assert.equal(await mobile.locator('#panel-title').innerText(), '她在为谁而坐？')
  await mobile.locator('#close-panel').tap()
  await mobile.locator('#exit').tap()
  await mobile.waitForSelector('body[data-scene=gallery]', { state: 'attached' })
  await mobile.locator('#help').tap()
  assert.equal(await mobile.locator('#panel-title').innerText(), '操作指南')
  await mobile.locator('#close-panel').tap()
  await mobile.close()
  assert.deepEqual(errors, [])
  console.log('PASS · three discoveries, return, persistence, touch, zero external or failed requests')
} finally {
  if (errors.length) console.error(errors)
  await browser.close()
  await server.close()
}
