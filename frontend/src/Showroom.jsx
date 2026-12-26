import React, { useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  ArrowUpDown,
  Box,
  ChevronLeft,
  ChevronRight,
  GitCompareArrows,
  Heart,
  LayoutGrid,
  Search,
  ShoppingBag,
  Sparkles,
  UserRound,
  X,
} from 'lucide-react'
import { Viewer, poster, hasModel } from './Viewer'

const money = (value) => '₹' + Number(value).toLocaleString('en-IN')
const picks = [
  'QuietSpace Max',
  'Nova X1 Pro',
  'Vector Flux',
  'TimeTrack S5',
  'Canvas Pro 13',
  'Lumina Mirrorless M50',
  'Tempo Wave',
  'GameCore 16',
]
const featured = picks.slice(0, 5)
const colors = ['#f0eee9', '#eceef2', '#f4ebe5', '#e9efed']
export const categories = [
  'Phones',
  'Laptops',
  'Headphones',
  'Earbuds',
  'Smartwatches',
  'Cameras',
  'Accessories',
  'Tablets',
  'Monitors',
  'Televisions',
  'Speakers',
  'Projectors',
  'Routers',
  'Controllers',
  'Storage',
]

function ProductDialog({ product, close, actions }) {
  const ref = useRef(null)
  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog
      className="product-dialog"
      aria-labelledby="product-title"
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <article>
        <button className="dismiss" aria-label="Close product" onClick={close}>
          <X />
        </button>
        <div className="model-stage">
          <Viewer product={product} detail />
        </div>
        <div className="product-facts">
          <small>{product.category}</small>
          <h2 id="product-title">{product.name}</h2>
          <strong>{money(product.price)}</strong>
          <p>{product.description}</p>
          <dl>
            {Object.entries(product.specifications || {}).map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{String(value)}</dd>
              </div>
            ))}
            <div>
              <dt>Availability</dt>
              <dd>{product.stock ? product.stock + ' in stock' : 'Out of stock'}</dd>
            </div>
          </dl>
          <div className="fact-buttons">
            <button
              disabled={!product.stock}
              onClick={() => {
                close()
                actions.order(product)
              }}
            >
              <ShoppingBag />
              {actions.token ? 'Order now' : 'Sign in to order'}
            </button>
            <button
              aria-pressed={actions.selected(product)}
              disabled={actions.full(product)}
              onClick={() => actions.compare(product)}
            >
              <GitCompareArrows />
              {actions.selected(product) ? 'Selected' : 'Compare'}
            </button>
          </div>
          <p className="disclosure">Demo store · Illustrative preview · No real payments</p>
        </div>
      </article>
    </dialog>
  )
}

export function Card({ product, actions }) {
  const saved = actions.saved.includes(product.id)
  const selected = actions.selected(product)
  return (
    <article className="sku">
      <div className="sku-art" style={{ backgroundColor: colors[product.id % colors.length] }}>
        <button
          className="show-sku"
          aria-label={'View ' + product.name}
          onClick={() => actions.view(product)}
        >
          <img
            src={poster(product)}
            loading="lazy"
            alt=""
            className={hasModel(product) ? '' : 'custom-photo'}
          />
          {hasModel(product) && (
            <span>
              <Box /> 3D
            </span>
          )}
        </button>
        <button
          className="save"
          aria-label={'Save ' + product.name}
          aria-pressed={saved}
          onClick={() => actions.save(product.id)}
        >
          <Heart />
        </button>
      </div>
      <div className="sku-info">
        <small>{product.category}</small>
        <h3>
          <button onClick={() => actions.view(product)}>{product.name}</button>
        </h3>
        <div>
          <b>{money(product.price)}</b>
          <span>{product.stock ? product.stock + ' in stock' : 'Sold out'}</span>
        </div>
        <footer>
          <button
            aria-pressed={selected}
            disabled={actions.full(product)}
            onClick={() => actions.compare(product)}
          >
            {selected ? 'Selected' : 'Compare'}
          </button>
          <button disabled={!product.stock} onClick={() => actions.order(product)}>
            {actions.token ? 'Order now' : 'Sign in to order'}
          </button>
        </footer>
      </div>
    </article>
  )
}

export function Showroom({
  products,
  loading,
  error,
  actions,
  account,
  compareCount,
  compareNow,
  clearComparison,
  chat,
  modalOpen,
}) {
  const [query, search] = useState('')
  const [category, choose] = useState('')
  const [sort, sortBy] = useState('')
  const [savedOnly, filterSaved] = useState(false)
  const [slide, flip] = useState(0)
  const [heroPaused, pauseHero] = useState(false)
  const [inChat, showChat] = useState(false)
  const panel = useRef(null)
  const matches = products.filter(
    (p) =>
      (!savedOnly || actions.saved.includes(p.id)) &&
      (!category || category === p.category) &&
      [p.name, p.description, p.category, ...Object.values(p.specifications || {})]
        .join(' ')
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  )
  const rank = (p) => (picks.includes(p.name) ? picks.indexOf(p.name) : p.id + 100)
  matches.sort((a, b) =>
    sort === 'low' ? a.price - b.price : sort === 'high' ? b.price - a.price : rank(a) - rank(b),
  )
  const slides = featured.map((name) => products.find((p) => p.name === name)).filter(Boolean)
  if (!slides.length && products.length) slides.push(products[0])
  const current = slides[slide % slides.length]
  const reset = () => {
    filterSaved(false)
    choose('')
    search('')
    sortBy('')
    showChat(false)
  }
  const filtering = !!(query || category || savedOnly)
  useEffect(() => {
    panel.current?.scrollTo(0, 0)
  }, [query, category, sort, savedOnly])
  useEffect(() => {
    if (slides.length < 2 || modalOpen || inChat || heroPaused) return
    const timer = window.setInterval(() => {
      flip((currentSlide) => (currentSlide + 1) % slides.length)
    }, 3000)
    return () => window.clearInterval(timer)
  }, [slides.length, modalOpen, inChat, heroPaused])
  const changeSlide = (n) => flip((slide + n + slides.length) % slides.length)
  return (
    <div className="showroom-app theme-emerald">
      <a href="#storefront-chat" className="skip" onClick={() => showChat(true)}>
        Skip to chat
      </a>
      <header className="store-head">
        <button className="wordmark" onClick={reset}>
          <svg viewBox="0 0 40 40" aria-hidden="true">
            <path fill="currentColor" d="M10 3h28L27 14H0zM10 16h22L21 27H0zM10 29h17L18 38H1z" />
          </svg>
          ElectroChat <span>AI</span>
        </button>
        <label className="lookup">
          <Search />
          <input
            type="search"
            aria-label="Search products"
            placeholder="Search products, categories..."
            value={query}
            onChange={(e) => {
              search(e.target.value)
              showChat(false)
            }}
          />
        </label>
        <nav>
          <a href="/admin">Admin</a>
          <button
            className="favorites"
            aria-label="Saved products"
            aria-pressed={savedOnly}
            onClick={() => {
              filterSaved(!savedOnly)
              showChat(false)
            }}
          >
            <Heart />
            {actions.saved.length > 0 && <sup>{actions.saved.length}</sup>}
          </button>
          <button className="login" onClick={account}>
            <UserRound />
            {actions.token ? 'My account' : 'Sign in'}
          </button>
        </nav>
      </header>
      <div className="mobile-switch">
        <button aria-pressed={!inChat} onClick={() => showChat(false)}>
          <LayoutGrid />
          Store
        </button>
        <button aria-pressed={inChat} onClick={() => showChat(true)}>
          <Sparkles />
          AI assistant
        </button>
      </div>
      <main className={'showroom ' + (inChat ? 'on-chat' : '')}>
        <section className="store-column" aria-label="Store">
          {!filtering && (
            <div
              className={'hero slide-' + slide}
              aria-label="Featured products"
              onPointerEnter={() => pauseHero(true)}
              onPointerLeave={() => pauseHero(false)}
              onFocusCapture={() => pauseHero(true)}
              onBlurCapture={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget)) pauseHero(false)
              }}
            >
              <div className="orbits" aria-hidden="true">
                {Array.from({ length: 9 }, (_, i) => (
                  <i key={i} style={{ inset: i * 13 }} />
                ))}
              </div>
              {current ? (
                <>
                  <div className="hero-copy">
                    <small>
                      <span />
                      Featured · {current.category}
                    </small>
                    <h1>{current.name}</h1>
                    <p>{money(current.price)}</p>
                    <button className="shop" onClick={() => actions.view(current)}>
                      View product <ArrowUpRight />
                    </button>
                  </div>
                  <Viewer key={current.id} product={current} suspended={modalOpen} accent="#087f70" />
                  {slides.length > 1 && (
                    <div className="slide-nav">
                      <button aria-label="Previous product" onClick={() => changeSlide(-1)}>
                        <ChevronLeft />
                      </button>
                      <button aria-label="Next product" onClick={() => changeSlide(1)}>
                        <ChevronRight />
                      </button>
                      {slides.map((p, i) => (
                        <button
                          key={p.id}
                          aria-label={'Feature ' + p.name}
                          aria-current={i === slide}
                          onClick={() => flip(i)}
                        >
                          <i />
                        </button>
                      ))}
                    </div>
                  )}
                </>
              ) : (
                <h1>{loading ? 'Loading showroom…' : 'ElectroChat AI'}</h1>
              )}
            </div>
          )}
          <div className="collection-head">
            <h2>
              {savedOnly ? 'Saved' : filtering ? 'Results' : 'Explore products'}{' '}
              <span>{loading ? '…' : matches.length}</span>
            </h2>
            <div>
              <label>
                <LayoutGrid />
                <select aria-label="Category" value={category} onChange={(e) => choose(e.target.value)}>
                  <option value="">All categories</option>
                  {[...new Set(products.map((p) => p.category))].sort().map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              <label>
                <ArrowUpDown />
                <select aria-label="Sort products" value={sort} onChange={(e) => sortBy(e.target.value)}>
                  <option value="">Sort by</option>
                  <option value="low">Price ↑</option>
                  <option value="high">Price ↓</option>
                </select>
              </label>
              {filtering && (
                <button aria-label="Clear filters" onClick={reset}>
                  <X />
                </button>
              )}
            </div>
          </div>
          {error ? (
            <p role="alert">
              Could not load the catalog. {error} <button onClick={() => location.reload()}>Retry</button>
            </p>
          ) : (
            <div key={category} className="inventory" aria-label="All products" ref={panel}>
              {matches.map((product) => (
                <Card key={product.id} product={product} actions={actions} />
              ))}
              {!loading && !matches.length && (
                <p>
                  {savedOnly
                    ? 'No saved items here. Use the heart on a product to save it.'
                    : 'No matches found.'}{' '}
                  <button onClick={reset}>
                    Show all products <ArrowRight />
                  </button>
                </p>
              )}
            </div>
          )}
        </section>
        {chat}
      </main>
      {!!compareCount && (
        <div className="compare-bar">
          <span>{compareCount} of 4 selected</span>
          <button disabled={compareCount < 2 || actions.busy} onClick={compareNow}>
            {actions.busy ? 'Comparing…' : 'Compare selected'}
          </button>
          <button aria-label="Clear comparison" onClick={clearComparison}>
            <X />
          </button>
        </div>
      )}
      {actions.product && (
        <ProductDialog product={actions.product} close={() => actions.view(null)} actions={actions} />
      )}
    </div>
  )
}
