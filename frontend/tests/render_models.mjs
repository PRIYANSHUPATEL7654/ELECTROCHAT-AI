// Offline artwork build. Run from frontend after changing the geometry.
import { chromium } from 'playwright-core'
import { createServer } from 'vite'
import { mkdir, writeFile } from 'node:fs/promises'
import { execFileSync } from 'node:child_process'

const python =
  process.env.PYTHON || (process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python')
const items = JSON.parse(
  execFileSync(
    python,
    [
      '-c',
      `
import json
from app.seed import PRODUCTS, new_products
print(json.dumps([dict(name=p[0],category=p[3]) for p in PRODUCTS]+[dict(name=p['name'],category=p['category']) for p in new_products()]))
`,
    ],
    {
      cwd: '../backend',
      encoding: 'utf8',
      env: { ...process.env, DATABASE_URL: 'sqlite:///unused.db', GEMINI_API_KEY: '' },
    },
  ),
)
items.push({ category: 'Assistant', name: 'assistant' })
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-swiftshader'] })
const server = await createServer({ server: { host: '127.0.0.1', port: 5189 } })
try {
  await server.listen()
  const page = await browser.newPage()
  await page.route('**/*', (route) =>
    route.request().url().startsWith(server.resolvedUrls.local[0]) ? route.continue() : route.abort(),
  )
  await page.goto(server.resolvedUrls.local[0] + 'src/models.js')
  await page.evaluate(async () => {
    const { studio } = await import('/src/models.js')
    const canvas = document.createElement('canvas')
    const scene = studio(canvas)
    window.poster = (product, size) => {
      scene.set(product)
      scene.resize(size, size)
      scene.draw()
      return canvas.toDataURL('image/webp', 0.94).split(',')[1]
    }
  })
  await mkdir('public/models', { recursive: true })
  for (const item of items) {
    const data = await page.evaluate((p) => window.poster(p, p.name === 'QuietSpace Max' ? 960 : 480), item)
    const slug = item.name.toLowerCase().replaceAll(' ', '-')
    await writeFile('public/models/' + slug + '.webp', Buffer.from(data, 'base64'))
  }
  console.log('Rendered', items.length, 'posters')
} finally {
  await browser.close()
  await server.close()
}
