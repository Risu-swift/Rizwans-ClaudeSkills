/* ref-overlay.js — framework-agnostic design reference overlay + measure tool.
   Part of the place-asset skill. Copy into the project (e.g. src/dev/) and
   load in DEV BUILDS ONLY — never ship it.

   Usage:
     import { init } from './ref-overlay'
     init({
       stage: '#stage',            // element hosting the design canvas
                                   // (must be position: relative/absolute)
       designWidth: 1920,          // design-px size of that element
       designHeight: 1080,
       resolve: () => url | null,  // reference image for the CURRENT screen,
                                   // re-queried every time the overlay toggles
     })

   Keys (ignored while typing in inputs):
     O  cycle reference overlay: off -> 50% -> 100%
     M  toggle measure mode: click point A, then B -> distance + dx/dy in
        design px; click again starts a new measurement
     Esc  exit measure mode / hide overlay
*/

export function init({ stage, designWidth, designHeight, resolve }) {
  const host = typeof stage === 'string' ? document.querySelector(stage) : stage
  if (!host) return console.warn('[ref-overlay] stage not found:', stage)

  const root = document.createElement('div')
  root.style.cssText =
    'position:absolute;inset:0;z-index:99999;pointer-events:none;font:12px monospace;'
  host.appendChild(root)

  const img = document.createElement('img')
  img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:none;'
  img.draggable = false
  root.appendChild(img)

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:none;'
  svg.setAttribute('preserveAspectRatio', 'none')
  root.appendChild(svg)

  const hud = document.createElement('div')
  hud.style.cssText =
    'position:absolute;left:8px;bottom:8px;padding:4px 8px;background:rgba(0,0,0,.75);' +
    'color:#0f0;display:none;white-space:pre;'
  root.appendChild(hud)

  const OPACITIES = [0, 0.5, 1]
  let opIdx = 0
  let measuring = false
  let ptA = null

  const toDesign = (e) => {
    const r = host.getBoundingClientRect()
    return {
      x: ((e.clientX - r.left) / r.width) * designWidth,
      y: ((e.clientY - r.top) / r.height) * designHeight
    }
  }

  const showHud = (text) => {
    hud.style.display = text ? 'block' : 'none'
    hud.textContent = text || ''
  }

  const applyOverlay = () => {
    const url = OPACITIES[opIdx] > 0 && resolve ? resolve() : null
    if (url) {
      img.src = url
      img.style.display = 'block'
      img.style.opacity = OPACITIES[opIdx]
      showHud(`ref ${OPACITIES[opIdx] * 100}%`)
    } else {
      img.style.display = 'none'
      if (!measuring) showHud('')
    }
  }

  const resetMeasure = () => {
    ptA = null
    svg.innerHTML = ''
    svg.setAttribute('viewBox', `0 0 ${designWidth} ${designHeight}`)
  }

  const setMeasuring = (on) => {
    measuring = on
    root.style.pointerEvents = on ? 'auto' : 'none'
    root.style.cursor = on ? 'crosshair' : ''
    svg.style.display = on ? 'block' : 'none'
    resetMeasure()
    showHud(on ? 'measure: click two points (Esc exits)' : '')
    if (!on) applyOverlay() // restore the ref HUD text if the overlay is on
  }

  const mark = (p, color) => {
    const c = document.createElementNS(svg.namespaceURI, 'circle')
    c.setAttribute('cx', p.x)
    c.setAttribute('cy', p.y)
    c.setAttribute('r', 3)
    c.setAttribute('fill', color)
    svg.appendChild(c)
  }

  root.addEventListener('pointerdown', (e) => {
    if (!measuring) return
    e.preventDefault()
    e.stopPropagation()
    const p = toDesign(e)
    if (!ptA) {
      resetMeasure()
      ptA = p
      mark(p, '#0f0')
      showHud(`A: ${p.x.toFixed(1)}, ${p.y.toFixed(1)}`)
    } else {
      const line = document.createElementNS(svg.namespaceURI, 'line')
      line.setAttribute('x1', ptA.x)
      line.setAttribute('y1', ptA.y)
      line.setAttribute('x2', p.x)
      line.setAttribute('y2', p.y)
      line.setAttribute('stroke', '#0f0')
      line.setAttribute('stroke-width', 1)
      svg.appendChild(line)
      mark(p, '#f00')
      const dx = p.x - ptA.x
      const dy = p.y - ptA.y
      showHud(
        `A: ${ptA.x.toFixed(1)}, ${ptA.y.toFixed(1)}\n` +
          `B: ${p.x.toFixed(1)}, ${p.y.toFixed(1)}\n` +
          `dx ${dx.toFixed(1)}  dy ${dy.toFixed(1)}  dist ${Math.hypot(dx, dy).toFixed(1)}`
      )
      ptA = null
    }
  })

  window.addEventListener('keydown', (e) => {
    const t = e.target
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT')) return
    const k = e.key.toLowerCase()
    if (k === 'o') {
      opIdx = (opIdx + 1) % OPACITIES.length
      applyOverlay()
    } else if (k === 'm') {
      setMeasuring(!measuring)
    } else if (k === 'escape') {
      if (measuring) setMeasuring(false)
      else if (opIdx !== 0) {
        opIdx = 0
        applyOverlay()
      }
    }
  })
}
