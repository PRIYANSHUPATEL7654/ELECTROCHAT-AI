import {readFile} from 'node:fs/promises'

const source = await readFile(new URL('../src/main.jsx', import.meta.url), 'utf8')
const requiredMarkers = [
  'Skip to chat',
  'aria-live="polite"',
  'aria-label="Ask ElectroChat AI a product question"',
  'role="dialog"',
  'aria-modal="true"',
  'aria-labelledby="account-dialog-title"',
  'aria-labelledby="order-dialog-title"',
]

for (const marker of requiredMarkers) {
  if (!source.includes(marker)) {
    throw new Error(`Missing accessibility marker: ${marker}`)
  }
}

console.log('ACCESSIBILITY_CONTRACT PASS')
