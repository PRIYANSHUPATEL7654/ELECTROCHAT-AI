
import React, {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import './index.css'
import {request} from './api'

const money = value => `₹${Number(value).toLocaleString('en-IN')}`

const dateTime = value =>
  new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))

const messageTime = value =>
  new Intl.DateTimeFormat('en-IN', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  }).format(new Date(value))

const responseDuration = milliseconds => {
  if (milliseconds < 1000) return `${Math.round(milliseconds)}ms`

  const seconds = milliseconds / 1000

  if (seconds < 60) return `${seconds.toFixed(1)}s`

  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = Math.floor(seconds % 60)

  return `${minutes}m ${remainingSeconds}s`
}

const monthKey = value => {
  const date = new Date(value)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
}

const monthLabel = key =>
  new Intl.DateTimeFormat('en-IN', {
    month: 'long',
    year: 'numeric',
  }).format(new Date(`${key}-01T00:00:00`))

class AppErrorBoundary extends React.Component {
  state = {hasError: false}

  static getDerivedStateFromError() {
    return {hasError: true}
  }

  render() {
    if (!this.state.hasError) return this.props.children

    return (
      <main className="grid min-h-screen place-items-center bg-slate-50 p-6">
        <section role="alert" className="w-full max-w-md rounded-3xl bg-white p-8 text-center shadow-xl">
          <p className="text-sm font-bold uppercase tracking-wider text-red-600">ElectroChat AI needs a refresh</p>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">Something went wrong</h1>
          <p className="mt-3 text-sm leading-6 text-slate-600">The page encountered an unexpected display error. Refresh to safely restart the storefront.</p>
          <button type="button" onClick={() => window.location.reload()} className="mt-6 rounded-xl bg-indigo-600 px-5 py-3 font-bold text-white hover:bg-indigo-700">Refresh storefront</button>
        </section>
      </main>
    )
  }
}

const emptyProduct = {
  name: '',
  description: '',
  price: '',
  category: 'Phones',
  stock: '',
  image_url: 'https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900&q=80',
  brand: '',
  model: '',
  specifications: '{}',
  features: '',
  highlights: '',
  compatibility: '',
  warranty: '',
  advantages: '',
  limitations: '',
  low_stock_threshold: 5,
}

const linesToList = value =>
  String(value || '')
    .split('\n')
    .map(item => item.trim())
    .filter(Boolean)

const productToForm = product => ({
  ...product,
  specifications: JSON.stringify(product.specifications || {}, null, 2),
  features: (product.features || []).join('\n'),
  highlights: (product.highlights || []).join('\n'),
  compatibility: (product.compatibility || []).join('\n'),
  advantages: (product.advantages || []).join('\n'),
  limitations: (product.limitations || []).join('\n'),
})

const initial = {
  answer: 'Hi! I’m ElectroChat AI. Ask me about phones, laptops, headphones, prices, stock, or recommendations.',
  products: [],
  suggestions: [
    'Show me phones',
    'Find budget laptops',
    'Recommend headphones',
  ],
}

const activityMessages = [
  'Connecting to the store assistant…',
  'Processing your question…',
  'Checking relevant store information…',
  'Preparing your response…',
]


function ProductCard({product, onOrder, onCompare, selected, authToken}) {
  return (
    <div className="min-w-0 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
      <img
        src={product.image_url}
        alt={product.name}
        className="h-36 w-full object-cover"
      />

      <div className="p-4">
        <div className="mb-1 flex items-start justify-between gap-2">
          <h3 className="font-bold leading-tight">{product.name}</h3>

          <span className="rounded-full bg-indigo-50 px-2 py-1 text-xs font-semibold text-indigo-700">
            {product.category}
          </span>
        </div>

        <p className="mt-2 line-clamp-2 text-sm text-slate-500">
          {product.description}
        </p>

        <div className="mt-4 flex items-end justify-between gap-3">
          <div>
            <p className="text-lg font-bold text-slate-900">
              {money(product.price)}
            </p>

            <p className={product.stock ? 'text-xs text-emerald-600' : 'text-xs text-red-600'}>
              {product.stock
                ? `${product.stock} in stock`
                : 'Out of stock'}
            </p>
          </div>

          <div className="grid min-w-0 flex-1 grid-cols-2 gap-2">
            <button
              onClick={() => onCompare(product)}
              className={selected
                ? 'min-w-0 rounded-xl bg-indigo-100 px-2 py-2 text-[11px] font-bold leading-tight text-indigo-700'
                : 'min-w-0 rounded-xl border border-slate-200 px-2 py-2 text-[11px] font-bold leading-tight text-slate-600 hover:border-indigo-300'}
            >
              {selected ? 'Compared' : 'Compare'}
            </button>
            <button
              disabled={!product.stock}
              onClick={() => onOrder(product)}
              className="min-w-0 rounded-xl bg-slate-900 px-2 py-2 text-[11px] font-semibold leading-tight text-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              {authToken ? 'Order now' : 'Sign in to order'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}


function AccountModal({close, token, onAuthenticated, onLogout}) {
  const [mode, setMode] = useState(token ? 'orders' : 'login')
  const [form, setForm] = useState({email: '', password: ''})
  const [orders, setOrders] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!token) return
    setBusy(true)
    request('/orders/me', {headers: {Authorization: `Bearer ${token}`}})
      .then(setOrders)
      .catch(err => {
        if (err.status === 401) {
          localStorage.removeItem('customerToken')
          onLogout()
          setError('Your session expired. Please sign in again.')
          return
        }
        setError(err.message)
      })
      .finally(() => setBusy(false))
  }, [token])

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const result = await request(`/auth/${mode === 'register' ? 'register' : 'login'}`, {
        method: 'POST',
        body: JSON.stringify(form),
      })
      localStorage.setItem('customerToken', result.access_token)
      onAuthenticated(result.access_token)
      setMode('orders')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="account-dialog-title" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
      <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-bold text-indigo-600">CUSTOMER ACCOUNT</p>
            <h2 id="account-dialog-title" className="mt-1 text-2xl font-bold">{token ? 'Your orders' : 'Sign in to ElectroChat AI'}</h2>
          </div>
          <button onClick={close} className="text-2xl text-slate-400">×</button>
        </div>

        {!token ? (
          <form onSubmit={submit} className="mt-5 space-y-3">
            <input required aria-label="Email address" type="email" placeholder="Email" value={form.email} onChange={event => setForm({...form, email: event.target.value})} className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500" />
            <input required aria-label="Password" minLength="8" type="password" placeholder="Password (8+ characters)" value={form.password} onChange={event => setForm({...form, password: event.target.value})} className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500" />
            {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
            <button disabled={busy} className="w-full rounded-xl bg-indigo-600 py-3 font-bold text-white disabled:opacity-50">{busy ? 'Working...' : mode === 'register' ? 'Create account' : 'Sign in'}</button>
            <button type="button" onClick={() => {setMode(mode === 'register' ? 'login' : 'register'); setError('')}} className="w-full py-2 text-sm font-semibold text-indigo-600">{mode === 'register' ? 'Already have an account? Sign in' : 'New customer? Create an account'}</button>
          </form>
        ) : (
          <>
            {error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
            {busy ? <p className="mt-6 text-sm text-slate-500">Loading your orders...</p> : orders.length === 0 ? <p className="mt-6 rounded-2xl bg-slate-50 p-5 text-sm text-slate-500">No account orders yet. Your next signed-in checkout will appear here.</p> : <div className="mt-5 space-y-3">{orders.map(order => <article key={order.id} className="rounded-2xl border border-slate-200 p-4"><div className="flex items-center justify-between"><p className="font-bold">Order #{order.id}</p><span className="rounded-full bg-indigo-50 px-2 py-1 text-xs font-bold text-indigo-700">{order.status}</span></div><p className="mt-2 text-sm text-slate-600">{money(order.total_amount)} · {order.items.length} item{order.items.length === 1 ? '' : 's'}</p></article>)}</div>}
            <button onClick={() => {localStorage.removeItem('customerToken'); onLogout(); close()}} className="mt-5 w-full rounded-xl border border-slate-200 py-3 text-sm font-bold text-slate-600">Sign out</button>
          </>
        )}
      </div>
    </div>
  )
}


function OrderModal({product, close, authToken}) {
  const [form, setForm] = useState({
    customer_name: '',
    customer_email: '',
    customer_address: '',
    quantity: 1,
  })

  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)
  const [checkoutPreview, setCheckoutPreview] = useState(false)
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    setError('')
    setCheckoutPreview(true)
  }

  async function createDemoOrder() {

    setBusy(true)
    setError('')

    try {
      const result = await request('/orders', {
        method: 'POST',
        headers: authToken ? {Authorization: `Bearer ${authToken}`} : {},
        body: JSON.stringify({
          customer_name: form.customer_name,
          customer_email: form.customer_email,
          customer_address: form.customer_address,
          items: [
            {
              product_id: product.id,
              quantity: Number(form.quantity),
            },
          ],
        }),
      })

      setDone(result)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="order-dialog-title" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
      <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl">

        {done ? (
          <>
            <div className="text-4xl">🎉</div>

            <h2 className="mt-3 text-2xl font-bold">
              Order #{done.id} placed!
            </h2>

            <div className="mt-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              Demo order created. No payment was collected and no real gateway was opened.
            </div>

            <p className="mt-2 text-slate-600">
              Your total is {money(done.total_amount)}.
              We’ll use your contact details for delivery updates.
            </p>

            <button
              onClick={close}
              className="mt-6 w-full rounded-xl bg-indigo-600 py-3 font-bold text-white"
            >
              Done
            </button>
          </>
        ) : (
          <>
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm text-indigo-600">Ordering</p>
                <h2 id="order-dialog-title" className="text-2xl font-bold">{product.name}</h2>
              </div>

              <button
                onClick={close}
                className="text-2xl text-slate-400"
              >
                ×
              </button>
            </div>

            {checkoutPreview && (
              <div role="alert" className="mt-5 rounded-2xl border-2 border-amber-300 bg-amber-50 p-4 text-sm leading-6 text-amber-950">
                <p className="font-bold text-amber-800">GATEWAY PREVIEW · DEMO ONLY</p>
                <p><strong>No payment processing is connected.</strong> Do not enter card numbers, UPI IDs, passwords, or other financial information. This preview cannot charge money.</p>
              </div>
            )}

            <form onSubmit={submit} className="mt-5 space-y-3">
              {[
                ['customer_name', 'Full name'],
                ['customer_email', 'Email'],
                ['customer_address', 'Delivery address'],
              ].map(([key, label]) => (
                <input
                  key={key}
                  required
                  aria-label={label}
                  minLength={key === 'customer_address' ? 5 : undefined}
                  type={key === 'customer_email' ? 'email' : 'text'}
                  placeholder={label}
                  value={form[key]}
                  onChange={event =>
                    setForm({...form, [key]: event.target.value})
                  }
                  className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
                />
              ))}

              <input
                required
                aria-label="Quantity"
                min="1"
                max={product.stock}
                type="number"
                placeholder="Quantity"
                value={form.quantity}
                onChange={event =>
                  setForm({...form, quantity: event.target.value})
                }
                className="w-full rounded-xl border border-slate-200 px-4 py-3"
              />

              {error && (
                <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  {error}
                </p>
              )}

              <p className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-900">
                Demo checkout only: the next screen is a non-functional gateway preview. No payment information is requested or processed.
              </p>

              <button
                type={checkoutPreview ? 'button' : 'submit'}
                disabled={busy}
                onClick={checkoutPreview ? createDemoOrder : undefined}
                className="w-full rounded-xl bg-indigo-600 py-3 font-bold text-white disabled:opacity-50"
              >
                {busy
                  ? 'Creating demo order...'
                  : checkoutPreview
                    ? 'Create demo order — no payment'
                    : `Place order · ${money(product.price * form.quantity)}`}
              </button>
            </form>
          </>
        )}

      </div>
    </div>
  )
}


function ActivityIndicator({message}) {
  return (
    <div className="max-w-[95%]">
      <div className="overflow-hidden rounded-2xl rounded-bl-sm border border-indigo-100 bg-white shadow-sm">

        <div className="flex items-center gap-3 px-4 py-3">

          <div className="relative grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-indigo-50">
            <span className="absolute h-7 w-7 animate-ping rounded-full bg-indigo-200 opacity-40" />
            <span className="relative text-lg">✦</span>
          </div>

          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-slate-800">
                ElectroChat AI
              </span>

              <span className="flex items-center gap-1">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-500" />
                <span className="text-[10px] font-medium text-emerald-600">
                  Working
                </span>
              </span>
            </div>

            <div className="mt-1 flex min-h-5 items-center gap-2">
              <span className="text-xs text-slate-500 transition-all duration-300">
                {message}
              </span>

              <span className="flex shrink-0 items-center gap-0.5">
                <span className="h-1 w-1 animate-bounce rounded-full bg-indigo-500 [animation-delay:-0.3s]" />
                <span className="h-1 w-1 animate-bounce rounded-full bg-indigo-500 [animation-delay:-0.15s]" />
                <span className="h-1 w-1 animate-bounce rounded-full bg-indigo-500" />
              </span>
            </div>
          </div>

        </div>

        <div className="h-1 overflow-hidden bg-indigo-50">
          <div className="h-full w-2/5 animate-[activity-progress_2s_ease-in-out_infinite] rounded-full bg-indigo-500" />
        </div>

      </div>
    </div>
  )
}


function MotionBackdrop() {
  return (
    <div aria-hidden="true" className="motion-backdrop">
      <div className="motion-grid" />
      <div className="motion-orb motion-orb-one" />
      <div className="motion-orb motion-orb-two" />
      <div className="motion-orb motion-orb-three" />
      <div className="motion-scanline" />
      <div className="motion-noise" />
    </div>
  )
}


function Storefront() {
  const [messages, setMessages] = useState([
    {
      role: 'bot',
      ...initial,
      createdAt: Date.now(),
    },
  ])

  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [order, setOrder] = useState(null)
  const [pendingOrder, setPendingOrder] = useState(null)
  const [activityIndex, setActivityIndex] = useState(0)
  const [conversationId, setConversationId] = useState(null)
  const [compareSelection, setCompareSelection] = useState([])
  const [comparison, setComparison] = useState(null)
  const [compareBusy, setCompareBusy] = useState(false)
  const [accountOpen, setAccountOpen] = useState(false)
  const [authToken, setAuthToken] = useState(() => localStorage.getItem('customerToken') || '')
  const [catalogProducts, setCatalogProducts] = useState([])
  const [catalogLoading, setCatalogLoading] = useState(true)
  const [catalogError, setCatalogError] = useState('')

  const messagesEndRef = useRef(null)
  const messagesPanelRef = useRef(null)
  const busyRef = useRef(false)

  function requestOrder(product) {
    if (!authToken) {
      setPendingOrder(product)
      setAccountOpen(true)
      return
    }

    setOrder(product)
  }

  function handleAuthenticated(token) {
    setAuthToken(token)
    setAccountOpen(false)

    if (pendingOrder) {
      setOrder(pendingOrder)
      setPendingOrder(null)
    }
  }

  useEffect(() => {
    const panel = messagesPanelRef.current
    if (!panel) return

    // Scroll only the chat list, never the document. This prevents a new
    // activity tick from pulling the storefront viewport back to the chat.
    panel.scrollTo({
      top: panel.scrollHeight,
      behavior: 'smooth',
    })
  }, [messages])

  useEffect(() => {
    if (!busy) {
      setActivityIndex(0)
      return
    }

    setActivityIndex(0)

    const interval = window.setInterval(() => {
      setActivityIndex(previous =>
        (previous + 1) % activityMessages.length
      )
    }, 2200)

    return () => window.clearInterval(interval)
  }, [busy])

  useEffect(() => {
    let active = true

    request('/products?limit=100')
      .then(result => {
        if (active) setCatalogProducts(Array.isArray(result) ? result : result.products || [])
      })
      .catch(error => {
        if (active) setCatalogError(error.message)
      })
      .finally(() => {
        if (active) setCatalogLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  async function send(text = input) {
    const messageText = text.trim()

    if (!messageText || busyRef.current) return

    const startedAt = performance.now()

    setMessages(previous => [
      ...previous,
      {
        role: 'user',
        text: messageText,
        createdAt: Date.now(),
      },
    ])

    setInput('')
    busyRef.current = true
    setBusy(true)

    try {
      const chatRequest = (id, token = authToken) => request('/chat', {
        method: 'POST',
        headers: token ? {Authorization: `Bearer ${token}`} : {},
        body: JSON.stringify({
          message: messageText,
          conversation_id: id,
        }),
      })

      let result

      try {
        result = await chatRequest(conversationId)
      } catch (err) {
        // A local runtime may be restarted while a browser tab still holds
        // an older conversation ID. Start a fresh conversation automatically.
        if (err.status === 404 && conversationId) {
          setConversationId(null)
          result = await chatRequest(null)
        } else if (err.status === 401 && authToken) {
          // A browser may retain a token after its server-side session expires.
          // Clear only that customer session and retry this read-only chat turn
          // as a guest so one stale token cannot strand the assistant.
          localStorage.removeItem('customerToken')
          setAuthToken('')
          setConversationId(null)
          result = await chatRequest(null, '')
        } else {
          throw err
        }
      }

      const duration = performance.now() - startedAt

      if (result.conversation_id) {
        setConversationId(result.conversation_id)
      }

      setMessages(previous => [
        ...previous,
        {
          role: 'bot',
          ...result,
          createdAt: Date.now(),
          duration,
        },
      ])

    } catch (err) {
      const duration = performance.now() - startedAt

      setMessages(previous => [
        ...previous,
        {
          role: 'bot',
          answer: `I couldn’t reach the store API: ${err.message}`,
          products: [],
          suggestions: [],
          createdAt: Date.now(),
          duration,
          failed: true,
        },
      ])

    } finally {
      busyRef.current = false
      setBusy(false)
    }
  }

  function toggleCompare(product) {
    setCompareSelection(previous => {
      if (previous.some(item => item.id === product.id)) {
        return previous.filter(item => item.id !== product.id)
      }
      if (previous.length >= 4) return previous
      return [...previous, product]
    })
  }

  async function openComparison() {
    if (compareSelection.length < 2 || compareBusy) return
    setCompareBusy(true)
    try {
      const result = await request('/products/compare', {
        method: 'POST',
        body: JSON.stringify({
          product_ids: compareSelection.map(product => product.id),
        }),
      })
      setComparison(result)
    } catch (err) {
      setMessages(previous => [
        ...previous,
        {
          role: 'bot',
          answer: `I couldn’t compare those products: ${err.message}`,
          products: [],
          suggestions: [],
          createdAt: Date.now(),
          failed: true,
        },
      ])
    } finally {
      setCompareBusy(false)
    }
  }

  return (
    <div className="electro-shell min-h-screen overflow-x-hidden xl:h-screen xl:min-h-0 xl:overflow-hidden">
      <MotionBackdrop />

      <a href="#storefront-chat" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:text-indigo-700">
        Skip to chat
      </a>

      <header className="relative z-10 mx-auto flex w-full max-w-[1680px] shrink-0 flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          <div className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl border border-white/20 bg-white/10 text-xl text-white shadow-lg shadow-indigo-950/30 backdrop-blur">
            ⚡
          </div>

          <div>
            <p className="font-bold text-white">ElectroChat AI</p>
            <p className="text-xs text-slate-300">
              Smart shopping, simple answers
            </p>
          </div>
        </div>

        <a
          href="/admin"
          className="rounded-xl border border-white/15 bg-white/10 px-4 py-2 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/20"
        >
          Admin
        </a>

        <button
          onClick={() => setAccountOpen(true)}
          className="rounded-xl border border-indigo-300/40 bg-indigo-400/20 px-4 py-2 text-sm font-semibold text-indigo-100 backdrop-blur transition hover:bg-indigo-400/30"
        >
          {authToken ? 'My account' : 'Sign in'}
        </button>
      </header>

      <main className="relative z-10 mx-auto grid w-full max-w-[1680px] gap-6 px-4 pb-8 sm:px-6 lg:px-8 xl:h-[calc(100dvh-76px)] xl:min-h-0 xl:overflow-hidden xl:pb-4 xl:items-stretch xl:grid-cols-[minmax(460px,0.78fr)_minmax(640px,1.22fr)]">

        <section className="min-w-0 flex min-h-0 flex-col justify-center py-4 lg:py-8 xl:h-full xl:overflow-hidden xl:py-2 xl:pb-0">
          <p className="mb-3 w-fit rounded-full border border-indigo-300/30 bg-indigo-400/15 px-3 py-1 text-sm font-semibold text-indigo-100 backdrop-blur">
            LIVE PRODUCT Q&A + ORDERS
          </p>

          <h1 className="max-w-3xl text-4xl font-bold leading-[1.02] tracking-tight text-white sm:text-5xl lg:text-6xl xl:text-[clamp(3.25rem,5vw,4.75rem)]">
            Find your next{' '}
            <span className="text-indigo-600">
              favorite gadget.
            </span>
          </h1>

          <p className="mt-4 max-w-2xl text-base leading-7 text-slate-300 sm:text-lg sm:leading-8">
            Ask natural questions. Compare products, check real stock,
            and place an order without leaving the conversation.
          </p>

          <div className="mt-5 grid grid-cols-3 gap-3 text-center">
            <div className="rounded-2xl border border-white/10 bg-white/10 p-3 backdrop-blur">
              <p className="text-2xl font-bold text-white">50</p>
              <p className="text-xs text-slate-300">products</p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/10 p-3 backdrop-blur">
              <p className="text-2xl font-bold text-white">24/7</p>
              <p className="text-xs text-slate-300">assistant</p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/10 p-3 backdrop-blur">
              <p className="text-2xl font-bold text-white">1 tap</p>
              <p className="text-xs text-slate-300">to order</p>
            </div>
          </div>

          <div className="mt-5 min-h-0 min-w-0 flex flex-1 flex-col overflow-hidden rounded-3xl border border-white/15 bg-white/10 p-4 shadow-2xl shadow-indigo-950/20 backdrop-blur-xl">
            <div className="mb-3 flex items-end justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-indigo-200">Full catalog</p>
                <h2 className="mt-1 text-lg font-bold text-white">Browse every product</h2>
              </div>
              <span className="text-xs font-semibold text-slate-500">
                {catalogLoading ? 'Loading…' : `${catalogProducts.length} items`}
              </span>
            </div>

            {catalogError ? (
              <p className="rounded-xl bg-red-50 p-3 text-sm text-red-600">Could not load the catalog: {catalogError}</p>
            ) : (
              <div aria-label="All products" className="grid h-[420px] auto-rows-max content-start items-start gap-3 overflow-y-auto pr-1 sm:grid-cols-2 xl:h-auto xl:min-h-0 xl:flex-1">
                {catalogProducts.map(product => (
                  <ProductCard
                    key={product.id}
                    product={product}
                    onOrder={requestOrder}
                    onCompare={toggleCompare}
                    selected={compareSelection.some(item => item.id === product.id)}
                    authToken={authToken}
                  />
                ))}
              </div>
            )}
          </div>
        </section>

        <section id="storefront-chat" aria-labelledby="assistant-heading" className="glass min-w-0 flex min-h-[620px] flex-col overflow-hidden rounded-[2rem] border border-white/15 shadow-2xl shadow-indigo-950/30 xl:h-full xl:min-h-0 xl:max-h-none">

          {compareSelection.length > 0 && (
            <div className="border-b border-indigo-100 bg-indigo-50 px-5 py-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-indigo-600">
                    Comparison tray
                  </p>
                  <p className="mt-1 text-sm text-indigo-900">
                    {compareSelection.length} product{compareSelection.length === 1 ? '' : 's'} selected. Choose at least two.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={openComparison}
                    disabled={compareSelection.length < 2 || compareBusy}
                    className="rounded-xl bg-indigo-600 px-3 py-2 text-xs font-bold text-white disabled:opacity-40"
                  >
                    {compareBusy ? 'Comparing…' : 'Compare selected'}
                  </button>
                  <button
                    onClick={() => setCompareSelection([])}
                    className="rounded-xl border border-indigo-200 px-3 py-2 text-xs font-bold text-indigo-700"
                  >
                    Clear
                  </button>
                </div>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between border-b border-slate-200/70 px-5 py-4">
            <div>
              <h2 id="assistant-heading" className="font-bold">
                ElectroChat AI assistant
              </h2>

              <p className="flex items-center gap-1.5 text-xs text-emerald-600">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                Online · store database connected
              </p>
            </div>

            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500">
              AI shopping desk
            </span>
          </div>

          <div ref={messagesPanelRef} aria-live="polite" aria-label="Chat messages" className="flex-1 space-y-5 overflow-y-auto p-5">

            {messages.map((message, index) => {
              const isUser = message.role === 'user'

              return (
                <div
                  key={index}
                  className={isUser ? 'ml-auto max-w-[82%]' : 'max-w-[95%]'}
                >

                  <div
                    className={
                      isUser
                        ? 'rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-3 text-white'
                        : 'rounded-2xl rounded-bl-sm bg-white px-4 py-3 shadow-sm'
                    }
                  >
                    <p className="whitespace-pre-wrap break-words text-sm leading-6">
                      {isUser ? message.text : message.answer}
                    </p>

                    <div
                      className={
                        isUser
                          ? 'mt-2 flex items-center justify-end gap-2'
                          : 'mt-2 flex flex-wrap items-center justify-between gap-2'
                      }
                    >
                      <span
                        className={
                          isUser
                            ? 'text-[10px] text-indigo-200'
                            : 'text-[10px] text-slate-400'
                        }
                      >
                        {message.createdAt
                          ? messageTime(message.createdAt)
                          : ''}
                      </span>

                      {!isUser && message.duration !== undefined && (
                        <span
                          className={
                            message.failed
                              ? 'text-[10px] font-medium text-red-500'
                              : 'text-[10px] font-medium text-emerald-600'
                          }
                        >
                          {message.failed ? 'Failed' : 'Answered'} ·{' '}
                          {responseDuration(message.duration)}
                        </span>
                      )}
                    </div>
                  </div>

                  {message.products?.length > 0 && (
                    <div className="mt-3 grid max-h-[460px] auto-rows-max content-start items-start gap-3 overflow-y-auto pr-1 sm:grid-cols-2">
                      {message.products.map(product => (
                        <ProductCard
                          key={product.id}
                          product={product}
                          onOrder={requestOrder}
                          onCompare={toggleCompare}
                          selected={compareSelection.some(item => item.id === product.id)}
                          authToken={authToken}
                        />
                      ))}
                    </div>
                  )}

                  {message.suggestions?.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {message.suggestions.map(suggestion => (
                        <button
                          key={suggestion}
                          onClick={() => send(suggestion)}
                          disabled={busy}
                          className="rounded-full border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-100 disabled:opacity-50"
                        >
                          {suggestion}
                        </button>
                      ))}
                    </div>
                  )}

                </div>
              )
            })}

            {busy && (
              <ActivityIndicator
                message={activityMessages[activityIndex]}
              />
            )}

            <div ref={messagesEndRef} />

          </div>

          <div className="border-t border-slate-200/70 p-4">
            <div className="flex gap-2 rounded-2xl bg-white p-2 shadow-inner">

              <input
                aria-label="Ask ElectroChat AI a product question"
                value={input}
                onChange={event => setInput(event.target.value)}
                onKeyDown={event => {
                  if (event.key === 'Enter' && !event.shiftKey) {
                    event.preventDefault()
                    send()
                  }
                }}
                placeholder="Try: show budget laptops in stock"
                disabled={busy}
                className="min-w-0 flex-1 bg-transparent px-3 py-2 outline-none disabled:opacity-60"
              />

              <button
                onClick={() => send()}
                disabled={busy || !input.trim()}
                className="rounded-xl bg-slate-950 px-5 py-2 font-bold text-white transition hover:bg-indigo-600 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {busy ? 'Wait…' : 'Send'}
              </button>

            </div>
          </div>

        </section>
      </main>

      {order && (
        <OrderModal
          product={order}
          authToken={authToken}
          close={() => setOrder(null)}
        />
      )}

      {accountOpen && (
        <AccountModal
          token={authToken}
          close={() => setAccountOpen(false)}
          onAuthenticated={handleAuthenticated}
          onLogout={() => setAuthToken('')}
        />
      )}

      {comparison && (
        <div role="dialog" aria-modal="true" aria-labelledby="comparison-dialog-title" className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/60 p-4">
          <div className="mx-auto mt-10 w-full max-w-5xl rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-indigo-600">Product comparison</p>
                <h2 id="comparison-dialog-title" className="mt-1 text-2xl font-bold">Side-by-side catalog facts</h2>
              </div>
              <button
                onClick={() => setComparison(null)}
                className="text-2xl text-slate-400"
              >
                ×
              </button>
            </div>

            <div className="mt-5 grid gap-3 md:grid-cols-2">
              {comparison.products.map(product => (
                <div key={product.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex items-center gap-3">
                    <img src={product.image_url} alt="" className="h-14 w-14 rounded-xl object-cover" />
                    <div>
                      <p className="font-bold">{product.name}</p>
                      <p className="text-sm text-indigo-600">{money(product.price)} · {product.stock} in stock</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-5 overflow-x-auto rounded-2xl border border-slate-200">
              <table className="w-full min-w-[620px] text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="p-3">Specification</th>
                    {comparison.products.map(product => <th key={product.id} className="p-3">{product.name}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {comparison.comparison.map(row => (
                    <tr key={row.attribute} className="border-t border-slate-100">
                      <td className="p-3 font-semibold text-slate-700">{row.attribute}</td>
                      {comparison.products.map(product => (
                        <td key={product.id} className="p-3 text-slate-600">{row.values[product.name]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-slate-500">{comparison.missing_data_note}</p>
          </div>
        </div>
      )}

    </div>
  )
}


function StatusBadge({status}) {
  return (
    <span
      className={
        status === 'completed'
          ? 'rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-700'
          : 'rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-700'
      }
    >
      {status === 'completed' ? 'Completed' : 'Pending'}
    </span>
  )
}


function StatCard({label, value, detail, tone}) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className={`mb-5 grid h-10 w-10 place-items-center rounded-2xl ${tone}`}>
        ✦
      </div>

      <p className="text-sm font-medium text-slate-500">{label}</p>

      <p className="mt-1 text-3xl font-bold tracking-tight text-slate-950">
        {value}
      </p>

      <p className="mt-2 text-xs text-slate-400">{detail}</p>
    </div>
  )
}


function Admin() {
  const [key, setKey] = useState('')
  const [authed, setAuthed] = useState(false)
  const [checking, setChecking] = useState(false)
  const [products, setProducts] = useState([])
  const [orders, setOrders] = useState([])
  const [auditEvents, setAuditEvents] = useState([])
  const [tab, setTab] = useState('products')
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(emptyProduct)
  const [orderStatus, setOrderStatus] = useState('all')
  const [orderMonth, setOrderMonth] = useState('all')
  const [knowledgeFile, setKnowledgeFile] = useState(null)
  const [knowledgeProductId, setKnowledgeProductId] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [orderActionId, setOrderActionId] = useState(null)

  const headers = {'X-Admin-Key': key}

  async function load() {
    setLoading(true)
    setChecking(true)
    setError('')

    try {
      const [productData, orderData, auditData] = await Promise.all([
        request('/products'),
        request('/orders', {headers}),
        request('/audit/events?limit=50', {headers}),
      ])

      setProducts(productData)
      setOrders(orderData)
      setAuditEvents(auditData)
      setAuthed(true)

    } catch (err) {
      setError(err.message)
      setAuthed(false)
      localStorage.removeItem('adminKey')

    } finally {
      setLoading(false)
      setChecking(false)
    }
  }

  useEffect(() => {
    if (authed) load()
    else setChecking(false)
  }, [authed])

  function login(event) {
    event.preventDefault()

    setError('')
    setNotice('')

    if (!key.trim()) {
      setError('Enter the admin API key configured for this backend.')
      return
    }

    setAuthed(true)
  }

  function logout() {
    setAuthed(false)
    setProducts([])
    setOrders([])
    setKey('')

  }

  async function saveProduct(event) {
    event.preventDefault()

    setError('')
    setNotice('')

    try {
      let specifications

      try {
        specifications = JSON.parse(form.specifications || '{}')
      } catch {
        throw new Error('Specifications must be valid JSON, for example {"RAM":"8GB"}.')
      }

      const payload = {
        ...form,
        price: Number(form.price),
        stock: Number(form.stock),
        low_stock_threshold: Number(form.low_stock_threshold),
        specifications,
        features: linesToList(form.features),
        highlights: linesToList(form.highlights),
        compatibility: linesToList(form.compatibility),
        advantages: linesToList(form.advantages),
        limitations: linesToList(form.limitations),
      }

      await request(
        editing ? `/products/${editing}` : '/products',
        {
          method: editing ? 'PUT' : 'POST',
          headers,
          body: JSON.stringify(payload),
        }
      )

      setEditing(null)
      setForm(emptyProduct)

      setNotice(
        editing
          ? 'Product updated successfully.'
          : 'Product added successfully.'
      )

      await load()

    } catch (err) {
      setError(err.message)
    }
  }

  async function removeProduct(id) {
    if (!window.confirm('Delete this product?')) return

    try {
      await request(`/products/${id}`, {
        method: 'DELETE',
        headers,
      })

      setNotice('Product deleted.')
      await load()

    } catch (err) {
      setError(err.message)
    }
  }

  async function uploadKnowledgeFile(event) {
    event.preventDefault()
    setError('')
    setNotice('')

    if (!knowledgeFile) {
      setError('Choose a document before uploading.')
      return
    }

    try {
      const bytes = await knowledgeFile.arrayBuffer()
      let binary = ''
      const view = new Uint8Array(bytes)
      for (const byte of view) binary += String.fromCharCode(byte)

      const result = await request('/knowledge/files', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          filename: knowledgeFile.name,
          content_base64: btoa(binary),
          product_id: knowledgeProductId ? Number(knowledgeProductId) : null,
        }),
      })

      setNotice(`${result.title} indexed successfully (${result.chunk_count} chunks).`)
      setKnowledgeFile(null)
      setKnowledgeProductId('')
      event.target.reset()
    } catch (err) {
      setError(err.message)
    }
  }

  async function updateOrderStatus(order) {
    if (orderActionId === order.id) return

    const nextStatus =
      order.status === 'completed' ? 'pending' : 'completed'

    setOrderActionId(order.id)
    try {
      await request(`/orders/${order.id}/status`, {
        method: 'PATCH',
        headers,
        body: JSON.stringify({
          status: nextStatus,
        }),
      })

      setNotice(`Order #${order.id} marked ${nextStatus}.`)
      await load()

    } catch (err) {
      setError(err.message)
    } finally {
      setOrderActionId(null)
    }
  }

  async function removeOrder(order) {
    if (orderActionId === order.id) return

    if (
      !window.confirm(
        `Delete order #${order.id}? Pending order stock will be returned to inventory.`
      )
    ) return

    setOrderActionId(order.id)
    try {
      await request(`/orders/${order.id}`, {
        method: 'DELETE',
        headers,
      })

      setNotice(`Order #${order.id} deleted.`)
      await load()

    } catch (err) {
      setError(err.message)
    } finally {
      setOrderActionId(null)
    }
  }

  const pendingOrders = orders.filter(
    order => order.status === 'pending'
  )

  const completedOrders = orders.filter(
    order => order.status === 'completed'
  )

  const inventoryUnits = products.reduce(
    (sum, product) => sum + Number(product.stock || 0),
    0
  )

  const monthOptions = [
    ...new Set(orders.map(order => monthKey(order.created_at))),
  ].sort().reverse()

  const filteredOrders = orders.filter(
    order =>
      (orderStatus === 'all' || order.status === orderStatus) &&
      (orderMonth === 'all' || monthKey(order.created_at) === orderMonth)
  )

  const groupedOrders = filteredOrders.reduce((groups, order) => {
    const key = monthKey(order.created_at)
    const existing = groups.find(group => group.key === key)

    if (existing) {
      existing.orders.push(order)
    } else {
      groups.push({
        key,
        orders: [order],
      })
    }

    return groups
  }, [])

  if (!authed) {
    return (
      <div className="grid min-h-screen place-items-center bg-[radial-gradient(circle_at_top,#312e81,#0f172a_55%)] p-5">
        <form
          onSubmit={login}
          className="w-full max-w-md rounded-[2rem] border border-white/20 bg-white p-8 shadow-2xl"
        >
          <div className="mb-8 flex items-center gap-3">
            <div className="grid h-12 w-12 place-items-center rounded-2xl bg-indigo-600 text-xl text-white">
              ⚡
            </div>

            <div>
              <p className="text-sm font-semibold text-indigo-600">
                ELECTROCHAT
              </p>
              <h1 className="text-2xl font-bold">
                Admin workspace
              </h1>
            </div>
          </div>

          <p className="mb-5 text-sm leading-6 text-slate-500">
            Manage products, review customer orders, and keep fulfillment moving.
          </p>

          <input
            required
            aria-label="Admin API key"
            type="password"
            value={key}
            onChange={event => setKey(event.target.value)}
            placeholder="Admin API key"
            className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
          />

          {error && (
            <p className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-700">
              {error}
            </p>
          )}

          <button className="mt-5 w-full rounded-xl bg-indigo-600 py-3 font-bold text-white transition hover:bg-indigo-700">
            Open dashboard
          </button>

          <a
            href="/"
            className="mt-4 block text-center text-sm font-semibold text-indigo-600"
          >
            Back to store
          </a>
        </form>
      </div>
    )
  }

  if (checking) {
    return (
      <div className="grid min-h-screen place-items-center bg-slate-50">
        <div className="rounded-3xl bg-white p-8 text-center shadow-sm">
          <div className="mx-auto mb-4 h-8 w-8 animate-spin rounded-full border-4 border-indigo-100 border-t-indigo-600" />
          <p className="font-semibold">
            Verifying admin access…
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#f5f7fb]">

      <header className="bg-slate-950 text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-4">

          <a href="/" className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-indigo-500 text-lg">
              ⚡
            </span>

            <span>
              <span className="block font-bold">ElectroChat AI</span>
              <span className="block text-xs text-slate-400">
                Admin command center
              </span>
            </span>
          </a>

          <div className="flex items-center gap-3">
            <span className="hidden items-center gap-2 rounded-full bg-emerald-400/10 px-3 py-2 text-xs font-semibold text-emerald-300 sm:flex">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              API connected
            </span>

            <button
              onClick={load}
              className="rounded-xl border border-slate-700 px-3 py-2 text-sm font-semibold transition hover:bg-slate-800"
            >
              ↻ Refresh
            </button>

            <button
              onClick={logout}
              className="rounded-xl px-3 py-2 text-sm font-semibold text-slate-300 transition hover:bg-slate-800 hover:text-white"
            >
              Log out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-8">

        <section className="mb-8 flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="mb-2 text-sm font-bold tracking-[0.2em] text-indigo-600">
              STORE OPERATIONS
            </p>

            <h1 className="text-4xl font-bold tracking-tight text-slate-950 md:text-5xl">
              Good morning, admin.
            </h1>

            <p className="mt-3 max-w-2xl text-slate-500">
              Monitor inventory, prioritize pending orders, and keep every customer request moving.
            </p>
          </div>

          <div className="rounded-2xl border border-indigo-100 bg-indigo-50 px-4 py-3 text-sm text-indigo-700">
            <p className="font-bold">Today’s focus</p>

            <p className="mt-1">
              {pendingOrders.length
                ? `${pendingOrders.length} order${pendingOrders.length === 1 ? '' : 's'} waiting for action`
                : 'All orders are completed'}
            </p>
          </div>
        </section>

        <section className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Total products"
            value={products.length}
            detail="Catalog items managed"
            tone="bg-indigo-100 text-indigo-700"
          />

          <StatCard
            label="Pending orders"
            value={pendingOrders.length}
            detail="Prioritized for fulfillment"
            tone="bg-amber-100 text-amber-700"
          />

          <StatCard
            label="Completed orders"
            value={completedOrders.length}
            detail="Successfully processed"
            tone="bg-emerald-100 text-emerald-700"
          />

          <StatCard
            label="Inventory units"
            value={inventoryUnits.toLocaleString('en-IN')}
            detail="Available across catalog"
            tone="bg-sky-100 text-sky-700"
          />
        </section>

        <div className="mb-6 flex flex-wrap gap-2 rounded-2xl border border-slate-200 bg-white p-2 shadow-sm">
          <button
            onClick={() => setTab('products')}
            className={
              tab === 'products'
                ? 'rounded-xl bg-slate-950 px-5 py-3 text-sm font-bold text-white'
                : 'rounded-xl px-5 py-3 text-sm font-bold text-slate-500 hover:bg-slate-100'
            }
          >
            Products <span className="ml-1 opacity-70">{products.length}</span>
          </button>

          <button
            onClick={() => setTab('orders')}
            className={
              tab === 'orders'
                ? 'rounded-xl bg-indigo-600 px-5 py-3 text-sm font-bold text-white'
                : 'rounded-xl px-5 py-3 text-sm font-bold text-slate-500 hover:bg-slate-100'
            }
          >
            Orders <span className="ml-1 opacity-70">{orders.length}</span>
          </button>

          <button
            onClick={() => setTab('knowledge')}
            className={
              tab === 'knowledge'
                ? 'rounded-xl bg-emerald-600 px-5 py-3 text-sm font-bold text-white'
                : 'rounded-xl px-5 py-3 text-sm font-bold text-slate-500 hover:bg-slate-100'
            }
          >
            Knowledge base
          </button>

          <button
            onClick={() => setTab('audit')}
            className={
              tab === 'audit'
                ? 'rounded-xl bg-slate-700 px-5 py-3 text-sm font-bold text-white'
                : 'rounded-xl px-5 py-3 text-sm font-bold text-slate-500 hover:bg-slate-100'
            }
          >
            Audit trail <span className="ml-1 opacity-70">{auditEvents.length}</span>
          </button>
        </div>

        {error && (
          <div className="mb-5 flex items-center justify-between rounded-2xl border border-red-100 bg-red-50 p-4 text-sm text-red-700">
            <span>{error}</span>
            <button onClick={() => setError('')} className="text-lg">
              ×
            </button>
          </div>
        )}

        {notice && (
          <div className="mb-5 flex items-center justify-between rounded-2xl border border-emerald-100 bg-emerald-50 p-4 text-sm text-emerald-700">
            <span>{notice}</span>
            <button onClick={() => setNotice('')} className="text-lg">
              ×
            </button>
          </div>
        )}

        {loading && (
          <div className="mb-5 rounded-2xl bg-indigo-50 p-3 text-center text-sm font-semibold text-indigo-700">
            Updating dashboard…
          </div>
        )}

        {tab === 'products' ? (

          <section className="grid gap-6 xl:grid-cols-[360px_1fr]">

            <form
              onSubmit={saveProduct}
              className="h-fit rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="mb-5 flex items-start justify-between">
                <div>
                  <p className="text-xs font-bold tracking-widest text-indigo-600">
                    CATALOG
                  </p>

                  <h2 className="mt-1 text-2xl font-bold">
                    {editing ? 'Edit product' : 'Add product'}
                  </h2>
                </div>

                <span className="rounded-xl bg-slate-100 px-3 py-2 text-xs font-bold text-slate-500">
                  {editing ? `#${editing}` : 'NEW'}
                </span>
              </div>

              {[
                ['name', 'Product name'],
                ['description', 'Description'],
                ['price', 'Price'],
                ['stock', 'Stock quantity'],
                ['image_url', 'Image URL'],
              ].map(([field, label]) => (
                <input
                  key={field}
                  required={field !== 'image_url'}
                  type={
                    field === 'price' || field === 'stock'
                      ? 'number'
                      : 'text'
                  }
                  placeholder={label}
                  value={form[field]}
                  onChange={event =>
                    setForm({
                      ...form,
                      [field]: event.target.value,
                    })
                  }
                  className="mb-3 w-full rounded-xl border border-slate-200 px-3 py-3 text-sm outline-none transition focus:border-indigo-500"
                />
              ))}

              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                {[
                  ['brand', 'Brand'],
                  ['model', 'Model'],
                  ['warranty', 'Warranty'],
                  ['low_stock_threshold', 'Low-stock threshold'],
                ].map(([field, label]) => (
                  <input
                    key={field}
                    type={field === 'low_stock_threshold' ? 'number' : 'text'}
                    min={field === 'low_stock_threshold' ? 0 : undefined}
                    placeholder={label}
                    value={form[field] ?? ''}
                    onChange={event =>
                      setForm({...form, [field]: event.target.value})
                    }
                    className="w-full rounded-xl border border-slate-200 px-3 py-3 text-sm outline-none transition focus:border-indigo-500"
                  />
                ))}
              </div>

              <textarea
                rows="5"
                placeholder={'Specifications JSON, e.g. {"RAM":"8GB","Storage":"256GB"}'}
                value={form.specifications}
                onChange={event =>
                  setForm({...form, specifications: event.target.value})
                }
                className="mt-3 w-full rounded-xl border border-slate-200 px-3 py-3 font-mono text-xs outline-none transition focus:border-indigo-500"
              />

              {[
                ['features', 'Features (one per line)'],
                ['highlights', 'Highlights (one per line)'],
                ['compatibility', 'Compatibility (one per line)'],
                ['advantages', 'Advantages (one per line)'],
                ['limitations', 'Limitations (one per line)'],
              ].map(([field, label]) => (
                <textarea
                  key={field}
                  rows="2"
                  placeholder={label}
                  value={form[field]}
                  onChange={event =>
                    setForm({...form, [field]: event.target.value})
                  }
                  className="mt-3 w-full rounded-xl border border-slate-200 px-3 py-3 text-sm outline-none transition focus:border-indigo-500"
                />
              ))}

              <select
                value={form.category}
                onChange={event =>
                  setForm({
                    ...form,
                    category: event.target.value,
                  })
                }
                className="w-full rounded-xl border border-slate-200 px-3 py-3 text-sm outline-none focus:border-indigo-500"
              >
                <option>Phones</option>
                <option>Laptops</option>
                <option>Headphones</option>
                <option>Earbuds</option>
                <option>Smartwatches</option>
                <option>Cameras</option>
                <option>Accessories</option>
              </select>

              <button className="mt-4 w-full rounded-xl bg-slate-950 py-3 font-bold text-white transition hover:bg-indigo-600">
                {editing ? 'Save changes' : 'Add product'}
              </button>

              {editing && (
                <button
                  type="button"
                  onClick={() => {
                    setEditing(null)
                    setForm(emptyProduct)
                  }}
                  className="mt-2 w-full rounded-xl py-2 text-sm font-semibold text-slate-500 hover:bg-slate-50"
                >
                  Cancel editing
                </button>
              )}
            </form>

            <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">

              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
                <div>
                  <h2 className="text-xl font-bold">
                    Product inventory
                  </h2>

                  <p className="mt-1 text-sm text-slate-500">
                    Current catalog stock and pricing.
                  </p>
                </div>

                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600">
                  {products.length} items
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-sm">

                  <thead className="bg-slate-50 text-xs uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="p-4">Product</th>
                      <th>Category</th>
                      <th>Price</th>
                      <th>Stock</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {products.map(product => (
                      <tr
                        key={product.id}
                        className="border-t border-slate-100 transition hover:bg-slate-50"
                      >
                        <td className="p-4">
                          <div className="flex items-center gap-3">
                            <img
                              src={product.image_url}
                              alt=""
                              className="h-11 w-11 rounded-xl object-cover"
                            />

                            <div>
                              <p className="font-bold text-slate-800">
                                {product.name}
                              </p>

                              <p className="text-xs text-slate-400">
                                ID #{product.id}
                              </p>
                            </div>
                          </div>
                        </td>

                        <td>
                          <span className="rounded-full bg-indigo-50 px-2 py-1 text-xs font-semibold text-indigo-700">
                            {product.category}
                          </span>
                        </td>

                        <td className="font-semibold">
                          {money(product.price)}
                        </td>

                        <td>
                          <span
                            className={
                              product.stock < 10
                                ? 'font-bold text-amber-600'
                                : 'font-semibold text-emerald-600'
                            }
                          >
                            {product.stock}
                          </span>
                        </td>

                        <td>
                          <button
                            onClick={() => {
                              setEditing(product.id)
                              setForm(productToForm(product))
                            }}
                            className="mr-3 font-semibold text-indigo-600 hover:text-indigo-800"
                          >
                            Edit
                          </button>

                          <button
                            onClick={() => removeProduct(product.id)}
                            className="font-semibold text-red-500 hover:text-red-700"
                          >
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>

                </table>
              </div>
            </div>

          </section>

        ) : tab === 'knowledge' ? (

          <section className="grid gap-6 lg:grid-cols-[1fr_1.2fr]">
            <form
              onSubmit={uploadKnowledgeFile}
              className="h-fit rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <p className="text-xs font-bold tracking-widest text-emerald-600">GROUNDED AI</p>
              <h2 className="mt-1 text-2xl font-bold">Upload store knowledge</h2>
              <p className="mt-2 text-sm leading-6 text-slate-500">
                Add a TXT, Markdown, CSV, JSON, DOCX, or text-based PDF document for local retrieval.
                No paid embedding service is used.
              </p>

              <input
                required
                type="file"
                accept=".txt,.md,.csv,.json,.docx,.pdf"
                onChange={event => setKnowledgeFile(event.target.files?.[0] || null)}
                className="mt-5 w-full rounded-xl border border-dashed border-slate-300 px-3 py-4 text-sm"
              />

              <select
                value={knowledgeProductId}
                onChange={event => setKnowledgeProductId(event.target.value)}
                className="mt-3 w-full rounded-xl border border-slate-200 px-3 py-3 text-sm outline-none focus:border-emerald-500"
              >
                <option value="">General store knowledge</option>
                {products.map(product => (
                  <option key={product.id} value={product.id}>
                    {product.name} (#{product.id})
                  </option>
                ))}
              </select>

              <button className="mt-4 w-full rounded-xl bg-emerald-600 py-3 font-bold text-white transition hover:bg-emerald-700">
                Upload and index
              </button>
            </form>

            <div className="rounded-3xl border border-emerald-100 bg-emerald-50 p-6">
              <p className="text-xs font-bold tracking-widest text-emerald-700">RETRIEVAL BASELINE</p>
              <h3 className="mt-2 text-xl font-bold text-emerald-950">How this works</h3>
              <div className="mt-4 space-y-3 text-sm leading-6 text-emerald-900">
                <p>1. The document is extracted locally and split into bounded overlapping chunks.</p>
                <p>2. The store indexes the chunks with source metadata and optional product linkage.</p>
                <p>3. Chat retrieves matching chunks and cites the document when answering manuals, setup, warranty, or policy questions.</p>
              </div>
              <p className="mt-5 rounded-2xl bg-white/70 p-4 text-xs leading-5 text-emerald-800">
                Scanned PDFs and complex PDF layouts still require the later OCR/parser milestone.
              </p>
            </div>
          </section>

        ) : tab === 'audit' ? (

          <section className="rounded-3xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-100 p-6">
              <p className="text-xs font-bold tracking-widest text-slate-500">OPERATIONS HISTORY</p>
              <h2 className="mt-1 text-2xl font-bold">Audit trail</h2>
              <p className="mt-2 text-sm text-slate-500">
                Recent administrative and automated changes from the local store runtime.
              </p>
            </div>

            {auditEvents.length === 0 ? (
              <div className="p-10 text-center text-sm text-slate-500">No audit events yet.</div>
            ) : (
              <div className="divide-y divide-slate-100">
                {auditEvents.map(event => (
                  <article key={event.id} className="flex flex-wrap items-start justify-between gap-3 p-5">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold text-slate-700">
                          {event.action}
                        </span>
                        <span className="text-sm font-semibold text-slate-800">
                          {event.resource_type}{event.resource_id ? ` #${event.resource_id}` : ''}
                        </span>
                      </div>
                      <p className="mt-2 text-xs text-slate-500">
                        Actor: {event.actor} · {dateTime(event.created_at)}
                      </p>
                    </div>
                    <code className="max-w-full rounded-xl bg-slate-50 px-3 py-2 text-xs text-slate-600">
                      {JSON.stringify(event.details || {})}
                    </code>
                  </article>
                ))}
              </div>
            )}
          </section>

        ) : (

          <section>

            <div className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
              <div>
                <h2 className="text-2xl font-bold">
                  Order queue
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Pending orders appear first, then the newest activity.
                </p>
              </div>

              <div className="flex flex-wrap gap-2">

                <select
                  value={orderStatus}
                  onChange={event => setOrderStatus(event.target.value)}
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-semibold outline-none"
                >
                  <option value="all">All statuses</option>
                  <option value="pending">Pending</option>
                  <option value="completed">Completed</option>
                </select>

                <select
                  value={orderMonth}
                  onChange={event => setOrderMonth(event.target.value)}
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-semibold outline-none"
                >
                  <option value="all">All months</option>

                  {monthOptions.map(month => (
                    <option key={month} value={month}>
                      {monthLabel(month)}
                    </option>
                  ))}
                </select>

              </div>
            </div>

            {groupedOrders.length === 0 && (
              <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-12 text-center">
                <div className="text-4xl">📦</div>

                <h3 className="mt-4 text-xl font-bold">
                  No orders found
                </h3>

                <p className="mt-2 text-sm text-slate-500">
                  New customer orders will appear here.
                </p>
              </div>
            )}

            {groupedOrders.map(group => (
              <section key={group.key} className="mb-8">

                <div className="mb-3 flex items-center gap-3">
                  <h3 className="text-lg font-bold text-slate-800">
                    {monthLabel(group.key)}
                  </h3>

                  <span className="rounded-full bg-slate-200 px-2.5 py-1 text-xs font-bold text-slate-600">
                    {group.orders.length} order{group.orders.length === 1 ? '' : 's'}
                  </span>
                </div>

                <div className="space-y-4">

                  {group.orders.map(order => (
                    <article
                      key={order.id}
                      className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md"
                    >

                      <div className="flex flex-wrap items-start justify-between gap-4">

                        <div className="flex items-start gap-3">

                          <div
                            className={
                              order.status === 'completed'
                                ? 'grid h-11 w-11 place-items-center rounded-2xl bg-emerald-100 text-emerald-700'
                                : 'grid h-11 w-11 place-items-center rounded-2xl bg-amber-100 text-amber-700'
                            }
                          >
                            {order.status === 'completed' ? '✓' : '!'}
                          </div>

                          <div>
                            <div className="flex flex-wrap items-center gap-2">
                              <h4 className="font-bold text-slate-900">
                                Order #{order.id}
                              </h4>

                              <StatusBadge status={order.status}/>
                            </div>

                            <p className="mt-1 text-sm font-semibold text-slate-700">
                              {order.customer_name}
                            </p>

                            <p className="mt-1 text-xs text-slate-400">
                              {dateTime(order.created_at)} · {order.customer_email}
                            </p>
                          </div>
                        </div>

                        <div className="text-left sm:text-right">
                          <p className="text-2xl font-bold text-indigo-600">
                            {money(order.total_amount)}
                          </p>

                          <p className="mt-1 text-xs text-slate-400">
                            {order.items.length} line item{order.items.length === 1 ? '' : 's'}
                          </p>
                        </div>

                      </div>

                      <div className="mt-5 grid gap-4 border-t border-slate-100 pt-4 lg:grid-cols-[1fr_auto] lg:items-end">

                        <div>
                          <p className="text-xs font-bold uppercase tracking-wider text-slate-400">
                            Delivery
                          </p>

                          <p className="mt-1 text-sm text-slate-600">
                            {order.customer_address}
                          </p>

                          <div className="mt-3 flex flex-wrap gap-2">
                            {order.items.map(item => (
                              <span
                                key={item.product_id}
                                className="rounded-xl bg-slate-100 px-3 py-2 text-sm font-semibold text-slate-700"
                              >
                                {item.product_name} × {item.quantity}
                              </span>
                            ))}
                          </div>
                        </div>

                        <div className="flex flex-wrap gap-2 lg:justify-end">

                          <button
                            onClick={() => updateOrderStatus(order)}
                            disabled={orderActionId === order.id}
                            className={
                              order.status === 'completed'
                                ? 'rounded-xl border border-amber-200 px-3 py-2 text-sm font-bold text-amber-700 hover:bg-amber-50 disabled:cursor-wait disabled:opacity-50'
                                : 'rounded-xl bg-emerald-600 px-3 py-2 text-sm font-bold text-white hover:bg-emerald-700 disabled:cursor-wait disabled:opacity-50'
                            }
                          >
                            {orderActionId === order.id
                              ? 'Saving...'
                              : order.status === 'completed'
                              ? 'Mark pending'
                              : 'Mark completed'}
                          </button>

                          <button
                            onClick={() => removeOrder(order)}
                            disabled={orderActionId === order.id}
                            className="rounded-xl border border-red-200 px-3 py-2 text-sm font-bold text-red-600 hover:bg-red-50 disabled:cursor-wait disabled:opacity-50"
                          >
                            {orderActionId === order.id ? 'Saving...' : 'Delete order'}
                          </button>

                        </div>
                      </div>

                    </article>
                  ))}

                </div>
              </section>
            ))}

          </section>
        )}

      </main>
    </div>
  )
}


createRoot(document.getElementById('root')).render(
  <AppErrorBoundary>
    {location.pathname.startsWith('/admin') ? <Admin/> : <Storefront/>}
  </AppErrorBoundary>
)
