import {readFile} from 'node:fs/promises'

const source = await readFile(new URL('../src/main.jsx', import.meta.url), 'utf8')
const requiredMarkers = [
  'GATEWAY PREVIEW',
  'No payment processing is connected.',
  'Create demo order',
  'no payment',
]

for (const marker of requiredMarkers) {
  if (!source.toLowerCase().includes(marker.toLowerCase())) {
    throw new Error(`Missing demo-payment safety marker: ${marker}`)
  }
}

for (const forbidden of ['razorpay', 'stripe', 'card_number', 'cardNumber', 'cvvInput', 'upi_id']) {
  if (source.toLowerCase().includes(forbidden)) {
    throw new Error(`Forbidden real-payment marker found: ${forbidden}`)
  }
}

console.log('DEMO_PAYMENT_CONTRACT PASS')
