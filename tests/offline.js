import { chromium } from 'playwright'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'chrome' })
try {
  const page = await browser.newPage({ offline: true, viewport: { width: 1120, height: 680 } })
  const errors = []
  await page.addInitScript(() => {
    const start = AudioBufferSourceNode.prototype.start
    AudioBufferSourceNode.prototype.start = function (...args) {
      const result = start.apply(this, args)
      window.loopSeconds = Math.round(this.loopEnd - this.loopStart)
      return result
    }
  })
  page.on('pageerror', (e) => {
    console.error(e.message)
    errors.push(e.message)
  })
  page.on('console', (m) => {
    if (m.type() === 'error') {
      console.error(m.text().slice(0, 120))
      errors.push(m.text().slice(0, 120))
    }
  })
  page.on('request', (r) => {
    if (/^https?:/.test(r.url())) errors.push(r.url())
  })
  const file = pathToFileURL(process.env.PASSAGE_HTML || 'release/Passage-711.html').href
  await page.goto(file)
  const scene = (id) =>
    page.waitForSelector('body[data-scene=' + id + ']', { state: 'attached', timeout: 15000 })
  await scene('gallery')
  const playing = () =>
    page.waitForSelector('#music[aria-pressed=true]:not([aria-busy])', {
      state: 'attached',
      timeout: 6000,
    })
  await page.locator('#music').click()
  await playing()
  await page.keyboard.press('t')
  await page.keyboard.press('t')
  await playing()
  await page.keyboard.press('t')
  await page.locator('#enter').click()
  await scene('valley')
  await playing()
  assert.equal(await page.locator('#title').innerText(), 'Painter’s view')
  await page.locator('#language').selectOption('zh')
  assert.equal(await page.locator('#title').innerText(), '画家视角')
  assert.equal(await page.locator('#version').count(), 0)
  await page.locator('#orbit').click()
  await page.locator('#title').filter({ hasText: '环绕查看' }).waitFor()
  await page.locator('#closer').click()
  await page.locator('#language').selectOption('fr')
  assert.equal(await page.locator('#title').innerText(), 'Vue à 360°')
  await page.keyboard.press('o')
  await page.waitForSelector('body.orbiting', { state: 'detached' })
  assert.equal(await page.locator('#title').innerText(), 'Vue du peintre')
  await page.locator('#explore').click()
  await page.locator('#inspect').waitFor({ state: 'visible' })
  await page.keyboard.down('ArrowUp')
  await page.waitForFunction(() => window.loopSeconds === 114, null, { timeout: 12000 })
  await page.keyboard.up('ArrowUp')
  await page.locator('#painter').click()
  await page.waitForFunction(() => window.loopSeconds === 108, null, { timeout: 6000 })
  await page.locator('#title').filter({ hasText: 'Vue du peintre' }).waitFor()
  await page.locator('#exit').click()
  await scene('gallery')
  await playing()
  await page.keyboard.press('m')
  assert.equal(await page.locator('#music').getAttribute('aria-pressed'), 'false')
  await page.goto(file + '?lang=zh&view=bridge')
  await scene('valley')
  await page.waitForSelector('#loading', { state: 'hidden' })
  await page.locator('#help').click()
  await page.locator('#scenery').selectOption('on')
  await page.locator('#close-panel').click()
  await page.mouse.click(500, 355)
  assert(await page.locator('#panel').isHidden())
  await page.locator('#inspect').click()
  assert(await page.locator('#panel').isVisible())
  assert.equal(await page.locator('#panel-title').innerText(), '远山为何泛蓝？')
  assert.deepEqual(errors, [])
  console.log('PASS · offline file:// entry, transition, return, bridge, water and notes')
} finally {
  await browser.close()
}
