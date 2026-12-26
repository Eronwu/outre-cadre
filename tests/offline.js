import { chromium } from 'playwright'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'chrome' })
try {
  const page = await browser.newPage({ offline: true, viewport: { width: 1120, height: 680 } })
  const errors = []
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
  await page.goto(pathToFileURL(process.env.PASSAGE_HTML || 'release/Passage-711.html').href)
  const scene = (id) =>
    page.waitForSelector('body[data-scene=' + id + ']', { state: 'attached', timeout: 15000 })
  await scene('gallery')
  await page.locator('#enter').click()
  await scene('valley')
  await page.locator('#exit').click()
  await scene('gallery')
  assert.deepEqual(errors, [])
  console.log('PASS · offline file:// entry, transition and return')
} finally {
  await browser.close()
}
