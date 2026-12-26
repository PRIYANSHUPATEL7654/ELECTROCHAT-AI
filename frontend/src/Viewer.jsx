import React, { useEffect, useRef, useState } from 'react'
import { Rotate3D, Pause, Play, RotateCcw, ZoomIn, ZoomOut } from 'lucide-react'

const images = new Set(__POSTERS__)
export const poster = (p) => {
  const url = '/models/' + p.name.toLowerCase().replaceAll(' ', '-') + '.webp'
  if (p.image_url?.startsWith('/models/')) return p.image_url
  return p.category === 'Assistant' ||
    (p.image_url?.startsWith('https://images.unsplash.com/') && images.has(url.slice(8)))
    ? url
    : p.image_url
}
export const hasModel = (p) => poster(p)?.startsWith('/models/')
export const assistant = { name: 'assistant', category: 'Assistant' }

export function Viewer({ product, detail = false, suspended = false, accent = '#087f70' }) {
  const canvas = useRef(null)
  const sceneRef = useRef(null)
  const productRef = useRef(product)
  const orbRef = useRef(product === assistant)
  productRef.current = product
  orbRef.current = product === assistant
  const drag = useRef(null)
  const pose = useRef({ x: 0, y: 0, zoom: 1 })
  const auto = useRef(
    !matchMedia('(prefers-reduced-motion: reduce)').matches && !navigator.connection?.saveData,
  )
  const paused = useRef(suspended)
  paused.current = suspended
  const [moving, move] = useState(auto.current)
  const [status, setStatus] = useState('loading')
  const orb = product === assistant
  const change = (values) => {
    auto.current = false
    move(false)
    Object.assign(pose.current, values)
    canvas.current?.dispatchEvent(new Event('redraw'))
  }
  useEffect(() => {
    const el = canvas.current
    if (!el) return
    let disposed = false,
      scene,
      frame,
      observer,
      visible = false,
      last = 0
    const reduce = matchMedia('(prefers-reduced-motion: reduce)')
    function draw(time) {
      frame = null
      if (!visible || disposed || document.hidden || paused.current || !scene) return
      const p = pose.current
      if (auto.current) {
        if (time - last < 33) {
          schedule()
          return
        }
        last = time
      }
      const drift = auto.current ? Math.sin(time * 0.00063) * (orbRef.current ? 0.54 : 0.23) : 0
      scene.draw(p.y + drift, p.x, p.zoom)
      if (auto.current) schedule()
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(draw)
    }
    function resize() {
      if (!scene || !el.clientWidth || !el.clientHeight) return
      const scale = Math.min(2, devicePixelRatio, 1000 / Math.max(el.clientWidth, el.clientHeight))
      scene.resize(Math.round(el.clientWidth * scale), Math.round(el.clientHeight * scale))
      schedule()
    }
    function stop() {
      if (reduce.matches) change({})
    }
    function fail() {
      visible = false
      setStatus('fallback')
    }
    const intersection = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
      schedule()
    })
    intersection.observe(el)
    el.addEventListener('redraw', schedule)
    el.addEventListener('webglcontextlost', fail)
    reduce.addEventListener('change', stop)
    document.addEventListener('visibilitychange', schedule)
    if (!el.getContext('webgl2', { alpha: true, antialias: true })) fail()
    else
      import('./models')
        .then(({ studio }) => {
          if (disposed) return
          scene = studio(el)
          sceneRef.current = scene
          const latest = productRef.current
          scene.set(latest.category === 'Assistant' ? { ...latest, accent } : latest)
          observer = new ResizeObserver(resize)
          observer.observe(el)
          resize()
          setStatus('ready')
        })
        .catch(() => {
          if (!disposed) fail()
        })
    return () => {
      disposed = true
      cancelAnimationFrame(frame)
      intersection.disconnect()
      observer?.disconnect()
      document.removeEventListener('visibilitychange', schedule)
      reduce.removeEventListener('change', stop)
      el.removeEventListener('redraw', schedule)
      el.removeEventListener('webglcontextlost', fail)
      if (sceneRef.current === scene) sceneRef.current = null
      scene?.dispose()
    }
  }, [hasModel(product)])
  useEffect(() => {
    const scene = sceneRef.current
    if (!scene || !hasModel(product)) return
    scene.set(product.category === 'Assistant' ? { ...product, accent } : product)
    pose.current = { x: 0, y: 0, zoom: 1 }
    canvas.current?.dispatchEvent(new Event('redraw'))
  }, [product, accent])
  useEffect(() => {
    if (!suspended) canvas.current?.dispatchEvent(new Event('redraw'))
  }, [suspended])
  const ready = status === 'ready'
  if (!hasModel(product)) return <img className="custom-photo" src={product.image_url} alt={product.name} />
  return (
    <div data-state={status} className={'viewer ' + (orb ? 'orb' : detail ? 'inspect' : 'spotlight')}>
      {(!ready || suspended) && <img src={poster(product)} alt={orb ? '' : product.name} />}
      <canvas
        ref={canvas}
        hidden={!ready || suspended}
        aria-hidden={orb || undefined}
        aria-label={orb ? undefined : product.name + ' 3D preview. Drag or use arrow keys to rotate.'}
        tabIndex={orb ? -1 : 0}
        onPointerDown={(e) => {
          if (orb) return
          e.currentTarget.setPointerCapture(e.pointerId)
          drag.current = { x: e.clientX, y: e.clientY, start: { ...pose.current } }
        }}
        onPointerMove={(e) => {
          const d = drag.current
          if (!d) return
          change({ y: d.start.y + (e.clientX - d.x) * 0.016, x: d.start.x + (e.clientY - d.y) * 0.013 })
        }}
        onLostPointerCapture={() => (drag.current = null)}
        onKeyDown={(e) => {
          const delta = {
            ArrowLeft: [-0.3, 0],
            ArrowRight: [0.3, 0],
            ArrowUp: [0, -0.3],
            ArrowDown: [0, 0.3],
          }[e.key]
          if (delta) {
            e.preventDefault()
            change({ y: pose.current.y + delta[0], x: pose.current.x + delta[1] })
          }
        }}
      />
      {!orb && ready && (
        <div className="view-tools">
          {detail && (
            <>
              <button
                aria-label="Zoom out"
                onClick={() => change({ zoom: Math.max(0.6, pose.current.zoom - 0.2) })}
              >
                <ZoomOut />
              </button>
              <button aria-label="Reset view" onClick={() => change({ x: 0, y: 0, zoom: 1 })}>
                <RotateCcw />
              </button>
              <button
                aria-label="Zoom in"
                onClick={() => change({ zoom: Math.min(2, pose.current.zoom + 0.2) })}
              >
                <ZoomIn />
              </button>
            </>
          )}
          <button
            aria-label={moving ? 'Pause rotation' : 'Animate model'}
            onClick={() => {
              auto.current = !moving
              move(!moving)
              canvas.current.dispatchEvent(new Event('redraw'))
            }}
          >
            {moving ? <Pause /> : <Play />}
          </button>
          <span>
            <Rotate3D /> Drag to rotate
          </span>
        </div>
      )}
    </div>
  )
}
