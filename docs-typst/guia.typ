// Plantilla de la guía completa de CompostIOT, sobre @preview/obelisk:0.2.0.
#import "@preview/obelisk:0.2.0": *

#let ink = rgb("#141916")
#let ink-soft = rgb("#5A6460")
#let rule-color = rgb("#C8D0CC")
#let accent = rgb("#15613B")
#let step-blue = rgb("#1F3A8A")
#let tint = rgb("#F3F4F1")

#let sans = "Inter"
#let mono = "IBM Plex Mono"

// Colores de código de las piezas (iguales a los de las ilustraciones)
#let code-color = (
  E1: rgb(43, 107, 77), E2: rgb(204, 158, 77), E3: rgb(237, 120, 38), E4: rgb(61, 92, 140),
  E5: rgb(128, 87, 158), E6: rgb(184, 51, 46), R1: rgb(31, 120, 133), R2: rgb(204, 158, 77),
  R3: rgb(107, 115, 128),
  // Variantes con batería 18650 (mismos colores que la pieza equivalente)
  E7: rgb(43, 107, 77), E8: rgb(61, 92, 140), R4: rgb(31, 120, 133), R5: rgb(107, 115, 128),
)

#let letter-w = 8.5in
#let letter-h = 11in

#let guia(doc, title: "") = {
  set document(title: title)
  set text(lang: "es", region: "co", fill: ink)
  set page(width: letter-w, height: letter-h)
  show: init.with(
    paper: (width: letter-w, height: letter-h, two-sided: false),
    margin: (t: letter-w / 10, f: letter-w / 7, e: letter-w / 4, s: letter-w / 11),
    texts: (size: 10.5pt, ascender: 7.4pt, step: 15pt),
    fonts: (body: "TeX Gyre Pagella", math: "TeX Gyre Pagella Math", sans: sans, mono: mono),
    deco: (line-number: true),
    headers: (h2: (sym: sym.circle.filled, dy: 0pt, size: 1.55), h3: (sym: sym.triangle.filled.small.b, dy: 0pt, size: 1.2)),
  )
  // Portadilla de cada parte, en español
  show heading.where(level: 1): it => context {
    let def = default-settings.get()
    let step = def.texts.step
    pagebreak(weak: true)
    counter(figure.where(kind: "theorem")).update(0)
    counter("paso").update(0)
    let n = counter(heading).at(here()).at(0)
    place(top + left, dx: -def.margin.e - 10pt, dy: -def.margin.t - step - 10pt, box(
      stroke: 0.75pt + luma(180), width: 6cm, height: 6cm,
      align(center + horizon, text(font: sans, size: 104pt, fill: white, stroke: 1.5pt + luma(180),
        top-edge: "bounds", bottom-edge: "bounds")[#n]),
    ))
    v(step * 9)
    set text(hyphenate: false)
    set par(justify: false)
    align(right, stack(
      spacing: 10pt,
      text(font: sans, size: 27pt, weight: "light", top-edge: "ascender", bottom-edge: "descender")[Parte #n],
      text(font: sans, size: 31pt, weight: "extrabold", top-edge: "ascender", bottom-edge: "descender")[#it.body],
    ))
    v(step * 2)
  }
  // Figuras: "FIGURA n" en mono, pequeño
  set figure(supplement: [FIGURA])
  show figure.caption: it => {
    set text(font: mono, size: 6.8pt, fill: ink-soft, top-edge: "ascender", bottom-edge: "descender")
    set par(leading: 0.5em, justify: false)
    [#upper(it.supplement) #context it.counter.display(it.numbering)#h(0.6em)#it.body]
  }
  show figure.where(kind: image): set block(breakable: false)
  doc
}

// ---------------------------------------------------------------------------
// Bloque con rótulo lateral y filete vertical (pasos, controles, cuidados, notas)
// ---------------------------------------------------------------------------
#let side-block(side, color, body, rule: 2.6pt) = context {
  let def = default-settings.get()
  let hg = def.side.half-gutter
  let sw = def.side.width
  let side-box = box(width: sw, inset: (x: hg), align(right, side))
  let sh = measure(side-box).height
  let bh = measure(block(width: def.body.width, body)).height
  block(
    width: 100%,
    height: if sh > bh { sh } else { auto },
    stroke: (left: rule + color),
    outset: (left: hg, y: 2pt),
    inset: (left: 0pt),
    above: 12pt,
    below: 14pt,
    breakable: false,
  )[
    #place(top + left, dx: -sw - hg, dy: 0pt, side-box)
    #body
  ]
}

#let lateral(label, color, title: none, items: (), body) = side-block(
  {
    set par(leading: 0.5em, spacing: 0.3em, justify: false)
    set text(top-edge: "ascender", bottom-edge: "descender")
    text(font: sans, size: 9.5pt, weight: "bold", fill: color)[#label]
    if title != none { linebreak(); text(font: sans, size: 9.5pt, fill: color)[#title] }
    if items.len() > 0 {
      v(3pt)
      set par(leading: 0.42em, spacing: 0.42em)
      for it in items { text(font: mono, size: 6.6pt, fill: ink-soft)[#it]; linebreak() }
    }
  },
  color,
  {
    set par(leading: 0.62em, spacing: 0.75em, justify: true)
    set text(top-edge: "ascender", bottom-edge: "descender")
    set enum(spacing: 0.55em)
    body
  },
)

// PASO h.n con título y lista de piezas
#let paso(title, items: (), body) = {
  counter("paso").step()
  context {
    let h = counter(heading).get().at(0)
    let n = counter("paso").get().at(0)
    lateral([PASO #h.#n], step-blue, title: title, items: items, body)
  }
}
#let control(body) = lateral([CONTROL], accent, body)
#let cuidado(body) = lateral([CUIDADO], rgb("#B42318"), body)
#let nota(body) = lateral([NOTA], rgb("#475569"), body)
#let porque(body) = lateral([POR QUÉ], rgb("#6D28D9"), body)

// ---------------------------------------------------------------------------
// Tablas: encabezado en mono, filetes horizontales finos
// ---------------------------------------------------------------------------
#let tabla(columns: auto, headers: (), rows: (), size: 8.2pt, align: left) = {
  block(width: 100%, breakable: true, above: 10pt, below: 14pt)[
    #set text(top-edge: "ascender", bottom-edge: "descender", size: size)
    #set par(leading: 0.5em, spacing: 0.4em, justify: false)
    #table(
      columns: columns,
      align: align,
      inset: (x: 4pt, y: 4.6pt),
      stroke: (x, y) => (
        top: if y == 0 { 0.9pt + ink } else if y == 1 { 0.5pt + ink } else { 0.3pt + rule-color },
        bottom: if y == rows.len() { 0.9pt + ink } else { none },
        left: none, right: none,
      ),
      table.header(..headers.map(h => text(font: mono, size: 6.4pt, fill: ink-soft, tracking: 0.3pt)[#upper(h)])),
      ..rows.flatten(),
    )
  ]
}

#let val(x) = text(font: mono, size: 0.9em)[#x]
#let k(x) = box(inset: (x: 3pt), outset: (y: 2pt), stroke: 0.5pt + ink-soft, radius: 1.5pt,
  text(font: mono, size: 0.85em)[#x])
#let swatch(c, w: 22pt) = box(width: w, height: 7pt, fill: c, baseline: 0.5pt)

// Cifra clave (portada y "Sobre este proyecto")
#let cifra(label, value, sub: none) = {
  set par(leading: 0.45em, spacing: 0.35em, justify: false)
  set text(top-edge: "ascender", bottom-edge: "descender")
  text(font: mono, size: 6.4pt, fill: ink-soft, tracking: 0.4pt)[#upper(label)]
  linebreak()
  v(2pt)
  text(font: sans, size: 9pt, weight: "bold")[#value]
  if sub != none { linebreak(); text(font: sans, size: 7.4pt, fill: ink-soft)[#sub] }
}

// Celda del catálogo de piezas
#let pieza(img, name, qty, code: none, dims: none, use: none, h: 2.3cm) = {
  set par(leading: 0.45em, spacing: 0.3em, justify: false)
  set text(top-edge: "ascender", bottom-edge: "descender")
  block(width: 100%, breakable: false)[
    #box(width: 100%, height: h, align(left + bottom, image(img, height: h, width: 100%, fit: "contain")))
    #v(3pt)
    #grid(columns: (1fr, auto),
      text(font: sans, size: 7.6pt, weight: "bold")[#name],
      text(font: sans, size: 8.4pt, weight: "bold")[×#qty])
    #if code != none or dims != none {
      text(font: mono, size: 6pt, fill: ink-soft)[#if code != none [#code · ]#dims]
      linebreak()
    }
    #if use != none { text(size: 7.4pt)[#use] }
  ]
}
