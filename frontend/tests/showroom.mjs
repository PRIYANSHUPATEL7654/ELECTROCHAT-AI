// Local integration test, isolated SQLite database, no cloud requests.
import { chromium } from 'playwright-core'
import { spawn } from 'node:child_process'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createServer } from 'vite'
import assert from 'node:assert/strict'
import { once } from 'node:events'
import { randomUUID } from 'node:crypto'
import { mkdir } from 'node:fs/promises'

const dir = await mkdtemp(join(tmpdir(), 'electrochat-test-'))
const python =
  process.env.PYTHON || (process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python')
const previewMode = process.argv.includes('--preview')
const port = previewMode ? 5188 : 5187
const apiPort = previewMode ? 8198 : 8197
const origin = 'http://127.0.0.1:' + port
const api = 'http://127.0.0.1:' + apiPort
const adminKey = randomUUID()
const backend = spawn(
  python,
  [
    '-m',
    'uvicorn',
    'app.main:app',
    '--host',
    '127.0.0.1',
    '--port',
    String(apiPort),
    '--log-level',
    'warning',
  ],
  {
    cwd: '../backend',
    stdio: 'inherit',
    windowsHide: true,
    env: {
      ...process.env,
      DATABASE_URL: 'sqlite:///' + join(dir, 'catalog.db').replaceAll('\\', '/'),
      ENVIRONMENT: 'test',
      ADMIN_API_KEY: adminKey,
      AUTH_SECRET: randomUUID(),
      CORS_ALLOWED_ORIGINS: origin,
      GEMINI_API_KEY: '',
      AUTOMATION_ENABLED: 'false',
    },
  },
)
const closed = once(backend, 'close')
process.env.VITE_API_URL = api
let server, browser
try {
  server = await createServer({ server: { host: '127.0.0.1', port, strictPort: true } })
  await server.listen()
  for (let i = 0; i < 100; i++) {
    if (backend.exitCode !== null) throw Error('Local server stopped')
    if (
      await fetch(api + '/health')
        .then((r) => r.ok)
        .catch(() => false)
    )
      break
    await new Promise((resolve) => setTimeout(resolve, 200))
  }
  const products = await fetch(api + '/products').then((r) => r.json())
  assert.equal(products.length, 82)
  if (previewMode) {
    console.log('Isolated preview ready', origin, products.length, 'products')
    await Promise.race([closed, once(process, 'SIGINT'), once(process, 'SIGTERM')])
  } else await checkShowroom(products)
} finally {
  backend.kill()
  await closed
  await browser?.close()
  await server?.close()
  await rm(dir, { recursive: true, force: true })
}

async function checkShowroom(products) {
  await mkdir('dist', { recursive: true })
  browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-swiftshader'] })
  const page = await browser.newPage({ viewport: { width: 1440, height: 820 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (msg) => {
    if (msg.type() === 'error') console.log(msg.text().slice(0, 160))
  })
  page.setDefaultTimeout(12000)
  await page.route('**/*', (r) =>
    [origin, api].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort(),
  )
  await page.goto(origin)
  await page.getByText('Live', { exact: true }).waitFor()
  const liveTarget = products[0]
  const liveStock = liveTarget.stock + 1
  const liveUpdate = await fetch(`${api}/products/${liveTarget.id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json', 'X-Admin-Key': adminKey },
    body: JSON.stringify({ stock: liveStock }),
  })
  assert.equal(liveUpdate.status, 200)
  const liveCard = page.locator('.sku').filter({ hasText: liveTarget.name }).first()
  await liveCard.getByText(`${liveStock} in stock`, { exact: true }).waitFor()
  console.log('PASS: open storefront receives a committed catalog update without reload')
  const button = (name) => page.getByRole('button', { name, exact: true })
  const catalog = page.locator('.inventory')
  const preview = async (name) => page.screenshot({ path: 'dist/' + name + '.png' })
  await page.getByText('82', { exact: true }).waitFor()
  const emerald = await page.locator('.hero').evaluate((el) => getComputedStyle(el).backgroundImage)
  assert.match(emerald, /rgb\(8, 127, 112\)/i)
  const initialFeature = await page.locator('.hero h1').innerText()
  await page.locator('.spotlight canvas:visible').waitFor()
  await page.evaluate(() => (window.__featuredCanvas = document.querySelector('.spotlight canvas')))
  await page.waitForFunction(
    (previousFeature) => document.querySelector('.hero h1')?.innerText !== previousFeature,
    initialFeature,
    { timeout: 3800 },
  )
  assert.equal(
    await page.evaluate(() => window.__featuredCanvas === document.querySelector('.spotlight canvas')),
    true,
    'featured product changes should reuse the mounted 3D canvas',
  )
  console.log('PASS: featured product changes reuse the existing 3D viewer')
  console.log('PASS: featured product rotates automatically every three seconds')
  assert.equal(await page.getByLabel('Color theme').count(),0)
  const sendButton=page.getByRole('button',{name:'Send'})
  const sendColor=()=>sendButton.evaluate(el=>getComputedStyle(el).backgroundColor)
  assert.equal(await sendColor(),'rgb(6, 78, 72)')
  await sendButton.hover()
  assert.notEqual(await sendColor(),'rgb(234, 73, 25)')
  await page.mouse.move(0,0)
  await page.screenshot({path:'dist/theme-emerald.png'})
  console.log('PASS: emerald theme and single-color selector removal')
  await page.locator('.spotlight canvas:visible').waitFor()
  await page.locator('.orb canvas:visible').waitFor()
  await preview('desktop')
  assert.equal(await catalog.locator('.sku').count(), 82)
  for (const [width, height] of [
    [1920, 880],
    [1280, 720],
    [1024, 600],
    [768, 960],
    [390, 844],
    [320, 568],
  ]) {
    await page.setViewportSize({ width, height })
    if ([1280, 390].includes(width)) await preview('width' + width)
    const sizes = await page.evaluate(() => [
      document.documentElement.scrollWidth,
      document.documentElement.scrollHeight,
    ])
    assert.deepEqual(sizes, [width, height])
    console.log('Viewport fits', width, height)
  }
  await page.setViewportSize({ width: 390, height: 844 })
  await button('AI assistant').click()
  await page.getByLabel('Ask ElectroChat AI a product question').fill('show me cheapest tablets')
  await button('Send').click()
  await page.locator('.messages').getByText('Luma Tab Mini').waitFor()
  await button('Store').click()
  await page.setViewportSize({ width: 1440, height: 820 })
  await button('Feature Nova X1 Pro').click()
  await page.locator('h1').getByText('Nova X1 Pro').waitFor()
  await button('View product').click()
  await button('Zoom in').click()
  await page.locator('.inspect canvas').press('ArrowRight')
  await preview('inspect')
  await page.keyboard.press('Escape')
  await page.getByLabel('Category', { exact: true }).selectOption('Tablets')
  await page.getByLabel('Sort products').selectOption('low')
  assert.equal(await catalog.locator('.sku').count(), 4)
  assert.equal(await catalog.locator('h3').first().innerText(), 'Luma Tab Mini')
  await catalog.getByLabel('Save Luma Tab Mini').click()
  await button('Saved products').click()
  assert.equal(await catalog.locator('.sku').count(), 1)
  await button('Clear filters').click()
  await page.getByLabel('Search products').fill('Ray ')
  await catalog.getByText('Compare', { exact: true }).first().click()
  await catalog.getByText('Compare', { exact: true }).first().click()
  await button('Compare selected').click()
  await page.getByText('Side-by-side catalog facts').waitFor()
  await page.getByRole('dialog').getByText('×').click()
  await button('Clear comparison').click()
  await catalog.getByText('Sign in to order').first().click()
  await page.getByText('Sign in to ElectroChat AI').waitFor()
  await button('New customer? Create an account').click()
  await page.getByLabel('Email address').fill('shopper@example.com')
  await page.getByLabel('Password').fill('Temporary-' + Date.now())
  await button('Create account').click()
  await page.getByLabel('Full name').fill('Demo Shopper')
  await page.getByLabel('Email', { exact: true }).fill('shopper@example.com')
  await page.getByLabel('Delivery address').fill('Local test address')
  await page.getByRole('button', { name: /Place order/ }).click()
  await page.getByText('GATEWAY PREVIEW · DEMO ONLY').waitFor()
  await button('Create demo order — no payment').click()
  await page.getByText(/Demo order #\d+ placed!/).waitFor()
  await button('Done').click()
  await button('My account').click()
  await page.getByLabel('Account information').getByText('shopper@example.com').waitFor()
  await page.getByRole('heading', { name: 'Your orders' }).waitFor()
  await page.getByText('Order history').waitFor()
  await page.getByText('Local test address').waitFor()
  assert.equal(await page.getByRole('dialog').getByText('Orders', { exact: true }).count(), 1)
  assert.equal(await page.getByRole('dialog').getByText('In progress', { exact: true }).count(), 1)
  assert.equal(await page.getByRole('dialog').getByText('Completed', { exact: true }).count(), 1)
  console.log('PASS: account profile, order summary, delivery address and current order status')
  console.log('PASS: isolated registration, pending product, gateway preview and demo order')
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.reload()
  await button('Animate model').waitFor()
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type.startsWith('webgl') ? null : original.call(this, type, ...args)
    }
  })
  await page.reload()
  await page.locator('.spotlight[data-state=fallback] img').waitFor()
  await button('View product').click()
  await page.locator('.inspect[data-state=fallback] img').waitFor()
  assert.ok(await page.locator('.inspect img').evaluate((img) => img.naturalWidth > 0))
  assert.deepEqual(errors, [])
  console.log(
    'PASS: WebGL, mobile chat, next slide, viewer, keyboard, filter, sort, saved, comparison and order login',
  )
}
