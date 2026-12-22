#import "@preview/obelisk:0.2.0": *

// ---------------------------------------------------------------------------
// Paleta: tinta, grafito y un único acento (verde). Sin degradados.
// ---------------------------------------------------------------------------
#let ink = rgb("#141916")
#let ink-soft = rgb("#4A5550")
#let rule-color = rgb("#C8D0CC")
#let accent = rgb("#15613B")
#let warn-ink = rgb("#9A3412")
#let blue-ink = rgb("#1D4ED8")
#let paper-tint = rgb("#F3F4F1")

// Entornos de Obelisk (filete lateral + rótulo en el margen)
#let precaucion = make-environment("Precaución", "PRE", rgb("#991B1B"))
#let practica = make-environment("Práctica", "LAB", rgb("#1D4ED8"))
#let concepto = make-environment("Concepto", "DEF", rgb("#15613B"))
#let nota = make-environment("Nota", "NOTA", rgb("#475569"))

// Tamaño carta (8.5 × 11 in). Márgenes en la proporción de Obelisk (ancho/9, ancho/4…)
#let letter-w = 8.5in
#let letter-h = 11in

#let compost-doc(doc, parts: true) = {
  set text(lang: "es", region: "co", fill: ink)
  // Obelisk usa estas medidas para su retícula pero no fija el tamaño de página: se fija aquí.
  set page(width: letter-w, height: letter-h)
  show: init.with(
    paper: (width: letter-w, height: letter-h, two-sided: false),
    margin: (t: letter-w / 10, f: letter-w / 7, e: letter-w / 4, s: letter-w / 11),
    texts: (size: 10.5pt, ascender: 7.4pt, step: 15pt),
    fonts: (
      body: "TeX Gyre Pagella",
      math: "TeX Gyre Pagella Math",
      sans: "Inter",
      mono: "IBM Plex Mono",
    ),
    deco: (line-number: false),
    headers: (
      h2: (sym: sym.circle.filled, dy: 0pt, size: 1.5),
      h3: (sym: sym.triangle.filled.small.b, dy: 0pt, size: 1.18),
    ),
  )
  // Portadilla de cada parte en español (Obelisk trae "Section N" en inglés)
  show heading.where(level: 1): it => context {
    let def = default-settings.get()
    let step = def.texts.step
    pagebreak(weak: true)
    counter(figure.where(kind: "theorem")).update(0)
    let n = counter(heading).at(here()).at(0)
    if parts { place(
      top + left,
      dx: -def.margin.e - 10pt,
      dy: -def.margin.t - step - 10pt,
      box(
        stroke: 0.75pt + luma(180),
        width: 6cm,
        height: 6cm,
        align(center + horizon, text(
          font: def.fonts.sans,
          size: 104pt,
          fill: white,
          stroke: 1.5pt + luma(180),
          top-edge: "bounds",
          bottom-edge: "bounds",
        )[#n]),
      ),
    ) }
    v(step * (if parts { 9 } else { 4 }))
    set text(hyphenate: false)
    set par(justify: false)
    align(right, stack(
      spacing: 10pt,
      ..if parts { (text(font: def.fonts.sans, size: def.texts.size * 2.6, weight: "light", top-edge: "ascender", bottom-edge: "descender")[Parte #n],) } else { () },
      text(font: def.fonts.sans, size: def.texts.size * 3.0, weight: "extrabold", top-edge: "ascender", bottom-edge: "descender")[#it.body],
    ))
    v(step * 2)
  }
  doc
}

// Encabezado del documento
#let doc-meta(code: "", subtitle: "", audience: "") = {
  block(width: 100%, above: 4pt, below: 18pt)[
    #set text(top-edge: "ascender", bottom-edge: "descender")
    #set par(leading: 0.6em, spacing: 0.5em, justify: false)
    #text(font: "Inter", size: 8.8pt, weight: "semibold", fill: accent)[
      Maestría en Educación Sostenible y Gestión Ambiental Territorial
    ]
    #v(6pt)
    #text(size: 10.5pt, fill: ink-soft)[#subtitle]
    #v(7pt)
    #line(length: 100%, stroke: 0.6pt + rule-color)
    #v(6pt)
    #grid(
      columns: (1fr, auto),
      column-gutter: 12pt,
      align: (left + top, right + top),
      [#text(font: "Inter", size: 8.4pt, fill: ink-soft)[Dirigido a: #text(fill: ink)[#audience]]],
      [#text(font: "IBM Plex Mono", size: 8pt, fill: ink-soft)[#code]],
    )
  ]
}

// Tabla estilo booktabs
#let editorial-table(columns: auto, headers: (), rows: (), size: 8.5pt) = {
  block(width: 100%, breakable: true, above: 10pt, below: 14pt)[
    #set text(font: "Inter", size: size, top-edge: "ascender", bottom-edge: "descender")
    #set par(leading: 0.55em, spacing: 0.45em, justify: false)
    #table(
      columns: columns,
      inset: (x: 4pt, y: 5.5pt),
      stroke: (x, y) => (
        top: if y == 0 { 1.1pt + ink } else if y == 1 { 0.6pt + ink } else { 0.3pt + rule-color },
        bottom: if y == rows.len() { 1.1pt + ink } else { none },
        left: none,
        right: none,
      ),
      table.header(..headers.map(h => text(weight: "bold", fill: ink)[#h])),
      ..rows.flatten(),
    )
  ]
}

// Paso de ensamble clásico (se conserva para las guías 02 y 03)
#let assembly-step(num: 1, title: "", parts: (), tool: "", check: "", body) = {
  block(width: 100%, breakable: false, above: 18pt, below: 14pt)[
    #set text(top-edge: "ascender", bottom-edge: "descender")
    #set par(leading: 0.55em, justify: false)
    #line(length: 100%, stroke: 0.45pt + rule-color)
    #v(8pt)
    #sidenote[
      #set text(font: "Inter", size: 7.6pt, top-edge: "ascender", bottom-edge: "descender")
      #set par(leading: 0.46em, spacing: 0.3em, justify: false)
      #text(weight: "bold", fill: accent)[Paso #num]\
      #for p in parts { [#p\ ] }
      #if tool != "" { v(2pt); text(fill: ink-soft)[#tool] }
    ]
    #text(font: "Inter", size: 11.5pt, weight: "bold", fill: ink)[#text(fill: accent)[#num.] #title]
  ]
  body
  if check != "" {
    block(width: 100%, above: 8pt, below: 14pt)[
      #set text(font: "Inter", size: 8.8pt, fill: accent, top-edge: "ascender", bottom-edge: "descender")
      #set par(leading: 0.55em, justify: false)
      *Verificación:* #text(fill: ink)[#check]
    ]
  }
}

#let clean-figure(caption: "", body) = {
  figure(
    supplement: [Figura],
    caption: text(font: "Inter", size: 8.2pt, fill: ink-soft)[#caption],
    block(width: 100%, breakable: false, above: 8pt, below: 4pt)[
      #set text(top-edge: "ascender", bottom-edge: "descender")
      #set par(leading: 0.55em, justify: false)
      #align(center)[#body]
    ],
  )
}

// ---------------------------------------------------------------------------
// Manual por pasos (formato de instructivo de bloques)
//   - número de paso grande en la columna principal
//   - recuadro de piezas con miniaturas y cantidades en la columna lateral
//   - render del paso a todo el ancho
//   - instrucciones numeradas y una comprobación final
// ---------------------------------------------------------------------------

// Pieza del recuadro: (img: "ruta.png", n: 4, label: "M3×6", id: "E1")
#let part-cell(p) = {
  let img = p.at("img", default: none)
  let n = p.at("n", default: 1)
  let label = p.at("label", default: "")
  let id = p.at("id", default: none)
  box(width: 100%)[
    #set align(center)
    #set par(leading: 0.35em, spacing: 0.2em, justify: false)
    #if img != none {
      box(height: 1.25cm, width: 100%, align(center + horizon, image(img, height: 1.2cm, fit: "contain")))
    }
    #text(font: "Inter", size: 8.5pt, weight: "bold")[#n×]
    #if id != none { text(font: "IBM Plex Mono", size: 6.2pt, fill: ink-soft)[ #id] }\
    #text(font: "Inter", size: 6.6pt, fill: ink-soft)[#label]
  ]
}

#let parts-box(parts, tools: ()) = {
  block(
    width: 100%,
    fill: paper-tint,
    stroke: 0.6pt + rule-color,
    inset: 5pt,
    breakable: false,
  )[
    #set text(top-edge: "ascender", bottom-edge: "descender")
    #grid(
      columns: (1fr, 1fr),
      column-gutter: 3pt,
      row-gutter: 6pt,
      ..parts.map(part-cell),
    )
    #if tools.len() > 0 {
      v(3pt)
      line(length: 100%, stroke: 0.4pt + rule-color)
      v(1pt)
      set par(leading: 0.4em, spacing: 0.25em, justify: false)
      text(font: "Inter", size: 6.8pt, fill: ink-soft)[#tools.join([\ ])]
    }
  ]
}

#let paso(
  n: 1,
  titulo: "",
  piezas: (),
  herramientas: (),
  imagen: none,
  ancho: 100%,
  alto: 9cm,
  comprobar: none,
  cuerpo,
) = {
  block(width: 100%, breakable: false, above: 16pt, below: 18pt)[
    #set text(top-edge: "ascender", bottom-edge: "descender")
    #set par(leading: 0.55em, spacing: 0.8em, justify: false)
    #line(length: 100%, stroke: 0.6pt + ink)
    #v(4pt)
    #if piezas.len() > 0 or herramientas.len() > 0 {
      sidenote(dy: 4pt)[#parts-box(piezas, tools: herramientas)]
    }
    #grid(
      columns: (auto, 1fr),
      column-gutter: 10pt,
      align: (left + horizon, left + horizon),
      text(font: "Inter", size: 34pt, weight: "black", fill: ink, top-edge: "cap-height", bottom-edge: "baseline")[#n],
      text(font: "Inter", size: 12pt, weight: "bold", fill: ink)[#titulo],
    )
    #if imagen != none {
      v(4pt)
      align(center, box(width: ancho, height: alto, align(center + horizon, image(imagen, width: 100%, height: 100%, fit: "contain"))))
    }
    #v(4pt)
    #block(width: 100%)[
      #set text(size: 10pt)
      #set par(leading: 0.6em, spacing: 0.8em, justify: false)
      #set enum(numbering: "1.", indent: 0pt, body-indent: 6pt, spacing: 0.7em)
      #cuerpo
    ]
    #if comprobar != none {
      v(4pt)
      block(width: 100%, inset: (left: 8pt, y: 2pt), stroke: (left: 2pt + accent))[
        #set text(font: "Inter", size: 8.6pt)
        #set par(leading: 0.55em, justify: false)
        #text(weight: "bold", fill: accent)[Comprueba] #h(4pt) #comprobar
      ]
    }
  ]
}

// Cota o valor técnico en monoespaciada
#let val(x) = text(font: "IBM Plex Mono", size: 0.92em)[#x]
#let k(x) = box(
  inset: (x: 3pt, y: 0pt),
  outset: (y: 2pt),
  stroke: 0.5pt + ink-soft,
  radius: 1.5pt,
  text(font: "IBM Plex Mono", size: 0.85em)[#x],
)
