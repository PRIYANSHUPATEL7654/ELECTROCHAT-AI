import {readFile} from 'node:fs/promises'

const source = (await Promise.all(['main','Showroom','Viewer'].map(name =>
  readFile(new URL('../src/'+name+'.jsx',import.meta.url),'utf8')))).join('\n')
const requiredMarkers = [
  'Skip to chat',
  'aria-label="Search products"',
  'aria-labelledby="product-title"',
  'aria-label="Reset view"',
  'aria-live="polite"',
  'aria-label="Ask ElectroChat AI a product question"',
  'role="dialog"',
  'aria-modal="true"',
  'aria-labelledby="account-dialog-title"',
  'aria-labelledby="order-dialog-title"',
  'aria-label="Admin password"',
  "request('/auth/admin/login'",
  "Authorization: `Bearer ${adminToken}`",
  "request('/auth/me', {headers})",
  'aria-label="Account information"',
  'aria-labelledby="account-orders-title"',
  'Order history',
]

for (const marker of requiredMarkers) {
  if (!source.includes(marker)) {
    throw new Error(`Missing accessibility marker: ${marker}`)
  }
}

console.log('ACCESSIBILITY_CONTRACT PASS')
