// SIA-T: genera las versiones en Word (.docx) de los manuales para entregarlos al colegio.
// Lee los .md de docs/ (manual técnico, manual de usuario, plan de capacitación y guía rápida) y escribe
// docs/entregables/*.docx. No genera PDF.
//
// Uso, desde la raíz del repositorio:
//     node scripts/generar-manuales.mjs
//
// Necesita la librería «docx» de npm. Por defecto la busca en node_modules del repositorio y, si no está,
// en la carpeta del blog del proyecto; se puede indicar otra con la variable SIAT_DOCX_DIR (carpeta que
// contiene node_modules/docx).

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const DOCS = path.join(RAIZ, "docs");
const SALIDA = path.join(DOCS, "entregables");

function cargarDocx() {
  const candidatas = [process.env.SIAT_DOCX_DIR, RAIZ, path.join(RAIZ, "..", "peruano-frances-gti")].filter(Boolean);
  for (const base of candidatas) {
    try {
      return createRequire(path.join(base, "package.json"))("docx");
    } catch {}
  }
  throw new Error("No se encontró la librería «docx». Instálela (npm i docx) o defina SIAT_DOCX_DIR.");
}
const D = cargarDocx();
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer, PageNumber, AlignmentType, HeadingLevel, LevelFormat, WidthType, ShadingType, BorderStyle, ExternalHyperlink, VerticalAlign } = D;

const DOCUMENTOS = [
  { md: "manual-tecnico.md", docx: "Manual-tecnico-SIA-T.docx", corto: "Manual técnico" },
  { md: "manual-usuario.md", docx: "Manual-de-usuario-SIA-T.docx", corto: "Manual de usuario" },
  { md: "plan-de-capacitacion.md", docx: "Plan-de-capacitacion-SIA-T.docx", corto: "Plan de capacitación" },
  { md: "guia-rapida.md", docx: "Guia-rapida-SIA-T.docx", corto: "Guía rápida", compacto: true },
];

const COLOR = { titulo: "1B1464", acento: "B3261E", encabezado: "E7E6F2", borde: "BFBFCF", codigo: "F2F2F5", gris: "595959" };
const A4 = { ancho: 11906, alto: 16838 };

// ───────────────────────── Markdown (el subconjunto que usan los documentos) ─────────────────────────
function leerBloques(texto) {
  const lineas = texto.replace(/\r\n/g, "\n").split("\n");
  const bloques = [];
  let i = 0;
  while (i < lineas.length) {
    const l = lineas[i];
    if (!l.trim()) { i++; continue; }
    if (l.startsWith("```")) {
      const codigo = [];
      i++;
      while (i < lineas.length && !lineas[i].startsWith("```")) codigo.push(lineas[i++]);
      i++;
      bloques.push({ t: "codigo", lineas: codigo });
      continue;
    }
    const h = l.match(/^(#{1,3}) (.*)$/);
    if (h) { bloques.push({ t: "h", n: h[1].length, texto: h[2] }); i++; continue; }
    const img = l.match(/^!\[(.*)\]\((.*)\)\s*$/);
    if (img) { bloques.push({ t: "img", alt: img[1], ruta: img[2] }); i++; continue; }
    if (l.startsWith("|")) {
      const filas = [];
      while (i < lineas.length && lineas[i].startsWith("|")) filas.push(lineas[i++]);
      const celdas = (f) => f.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const [cab, , ...cuerpo] = filas;
      bloques.push({ t: "tabla", cab: celdas(cab), filas: cuerpo.map(celdas) });
      continue;
    }
    if (/^- /.test(l) || /^\d+\. /.test(l)) {
      const ordenada = /^\d+\. /.test(l);
      const items = [];
      while (i < lineas.length && (ordenada ? /^\d+\. /.test(lineas[i]) : /^- /.test(lineas[i]))) {
        let item = lineas[i++].replace(ordenada ? /^\d+\. / : /^- /, "");
        // continuación con sangría (por ejemplo, un bloque de código dentro de un paso)
        const extra = [];
        while (i < lineas.length && /^ {2,}\S/.test(lineas[i]) && !(ordenada ? /^\d+\. / : /^- /).test(lineas[i])) {
          if (lineas[i].trim().startsWith("```")) {
            const codigo = [];
            i++;
            while (i < lineas.length && !lineas[i].trim().startsWith("```")) codigo.push(lineas[i++].replace(/^ {3}/, ""));
            i++;
            extra.push({ t: "codigo", lineas: codigo });
          } else item += " " + lineas[i++].trim();
        }
        items.push({ texto: item, extra });
      }
      bloques.push({ t: "lista", ordenada, items });
      continue;
    }
    const parrafo = [];
    while (i < lineas.length && lineas[i].trim() && !/^(#{1,3} |\||```|!\[|- |\d+\. )/.test(lineas[i])) parrafo.push(lineas[i++]);
    bloques.push({ t: "p", lineas: parrafo });
  }
  return bloques;
}

// ───────────────────────── Texto con formato ─────────────────────────
function corridas(texto, base = {}) {
  const salida = [];
  const re = /(\*\*(?:[^*`]|`[^`]*`)+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
  let ult = 0, m;
  while ((m = re.exec(texto))) {
    if (m.index > ult) salida.push(new TextRun({ text: texto.slice(ult, m.index), ...base }));
    const f = m[0];
    if (f.startsWith("**")) salida.push(...corridas(f.slice(2, -2), { ...base, bold: true }));
    else if (f.startsWith("`")) salida.push(new TextRun({ text: f.slice(1, -1), ...base, font: "Consolas", size: Math.max(16, (base.size ?? 22) - 2) }));
    else {
      const [, etiqueta, destino] = f.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (/^https?:/.test(destino)) salida.push(new ExternalHyperlink({ link: destino, children: [new TextRun({ text: etiqueta, ...base, style: "Hyperlink" })] }));
      else salida.push(new TextRun({ text: etiqueta, ...base }));
    }
    ult = m.index + f.length;
  }
  if (ult < texto.length) salida.push(new TextRun({ text: texto.slice(ult), ...base }));
  return salida;
}

// ───────────────────────── Construcción del documento ─────────────────────────
function pngTamano(ruta) {
  const b = fs.readFileSync(ruta);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function construir(def) {
  const md = fs.readFileSync(path.join(DOCS, def.md), "utf8");
  const bloques = leerBloques(md);
  const compacto = !!def.compacto;
  const tam = compacto ? 19 : 21; // medios puntos: 9,5 pt y 10,5 pt
  const margen = compacto ? 1000 : 1134;
  const ancho = A4.ancho - 2 * margen;
  const hijos = [];
  const numeraciones = [];
  let nTitulo = 0;

  const parrafo = (texto, opciones = {}) => new Paragraph({ spacing: { after: compacto ? 60 : 120, line: compacto ? 252 : 276 }, ...opciones, children: corridas(texto, { size: tam }) });

  const borde = { style: BorderStyle.SINGLE, size: 4, color: COLOR.borde };
  const bordes = { top: borde, bottom: borde, left: borde, right: borde };

  function tabla(b) {
    const n = b.cab.length;
    // anchos proporcionales al largo del texto (con mínimo), en DXA; la suma es el ancho útil
    const largo = (j) => Math.max(...[b.cab[j], ...b.filas.map((f) => f[j] ?? "")].map((t) => t.replace(/[*`]|\]\([^)]*\)|\[/g, "").length), 4);
    const pesos = Array.from({ length: n }, (_, j) => Math.min(Math.max(Math.sqrt(largo(j)) * (j === n - 1 && n > 1 ? 1.6 : 1), 2.4), 12));
    const suma = pesos.reduce((a, c) => a + c, 0);
    let col = pesos.map((p) => Math.round((p / suma) * ancho));
    col[n - 1] += ancho - col.reduce((a, c) => a + c, 0);
    const tt = compacto ? 18 : 19;
    const celda = (texto, j, cab) =>
      new TableCell({
        width: { size: col[j], type: WidthType.DXA },
        borders: bordes,
        shading: { type: ShadingType.CLEAR, color: "auto", fill: cab ? COLOR.encabezado : "FFFFFF" },
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        verticalAlign: VerticalAlign.TOP,
        children: [new Paragraph({ spacing: { after: 0, line: 245 }, children: corridas(texto, { size: tt, bold: cab ? true : undefined }) })],
      });
    return new Table({
      width: { size: ancho, type: WidthType.DXA },
      columnWidths: col,
      rows: [
        new TableRow({ tableHeader: true, cantSplit: true, children: b.cab.map((t, j) => celda(t, j, true)) }),
        ...b.filas.map((f) => new TableRow({ cantSplit: true, children: b.cab.map((_, j) => celda(f[j] ?? "", j, false)) })),
      ],
    });
  }

  function imagenes(grupo) {
    const movil = grupo.every((g) => /movil/.test(g.ruta));
    if (movil && grupo.length > 1) {
      const ancho3 = Math.floor(ancho / grupo.length);
      const sinBorde = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
      const nb = { top: sinBorde, bottom: sinBorde, left: sinBorde, right: sinBorde };
      const celdas = grupo.map((g) => {
        const ruta = path.join(DOCS, g.ruta);
        const { w, h } = pngTamano(ruta);
        const px = 190;
        return new TableCell({
          width: { size: ancho3, type: WidthType.DXA },
          borders: nb,
          margins: { top: 40, bottom: 40, left: 60, right: 60 },
          children: [
            new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 }, children: [new ImageRun({ type: "png", data: fs.readFileSync(ruta), transformation: { width: px, height: Math.round((px * h) / w) }, altText: { title: g.alt, description: g.alt, name: path.basename(ruta) } })] }),
            new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: g.alt, italics: true, size: 17, color: COLOR.gris })] }),
          ],
        });
      });
      return [new Table({ width: { size: ancho3 * grupo.length, type: WidthType.DXA }, columnWidths: grupo.map(() => ancho3), rows: [new TableRow({ cantSplit: true, children: celdas })] }), new Paragraph({ spacing: { after: 120 }, children: [] })];
    }
    return grupo.flatMap((g) => {
      const ruta = path.join(DOCS, g.ruta);
      const { w, h } = pngTamano(ruta);
      const px = Math.min(560, w);
      const alto = Math.round((px * h) / w);
      return [
        new Paragraph({ keepNext: true, alignment: AlignmentType.CENTER, spacing: { before: 60, after: 40 }, children: [new ImageRun({ type: "png", data: fs.readFileSync(ruta), transformation: { width: px, height: alto }, altText: { title: g.alt, description: g.alt, name: path.basename(ruta) } })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: g.alt, italics: true, size: 18, color: COLOR.gris })] }),
      ];
    });
  }

  for (let k = 0; k < bloques.length; k++) {
    const b = bloques[k];
    if (b.t === "h") {
      if (b.n === 1) {
        nTitulo++;
        hijos.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: b.texto })] }));
      } else hijos.push(new Paragraph({ heading: b.n === 2 ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2, children: [new TextRun({ text: b.texto })] }));
    } else if (b.t === "p") {
      b.lineas.forEach((linea, j) => {
        const esUltima = j === b.lineas.length - 1;
        hijos.push(parrafo(linea, { spacing: { after: esUltima ? (compacto ? 60 : 120) : 20, line: compacto ? 252 : 276 }, keepNext: !esUltima }));
      });
    } else if (b.t === "tabla") {
      hijos.push(tabla(b), new Paragraph({ spacing: { after: compacto ? 60 : 120 }, children: [] }));
    } else if (b.t === "codigo") {
      b.lineas.forEach((linea, j) =>
        hijos.push(new Paragraph({ shading: { type: ShadingType.CLEAR, color: "auto", fill: COLOR.codigo }, spacing: { after: j === b.lineas.length - 1 ? 120 : 0, line: 240 }, indent: { left: 140, right: 140 }, children: [new TextRun({ text: linea || " ", font: "Consolas", size: 18 })] })),
      );
    } else if (b.t === "lista") {
      let ref = "vinetas";
      if (b.ordenada) {
        ref = `num-${numeraciones.length}`;
        numeraciones.push({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] });
      }
      for (const it of b.items) {
        hijos.push(new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: compacto ? 40 : 60, line: compacto ? 252 : 276 }, children: corridas(it.texto, { size: tam }) }));
        for (const x of it.extra) {
          x.lineas.forEach((linea, j) =>
            hijos.push(new Paragraph({ shading: { type: ShadingType.CLEAR, color: "auto", fill: COLOR.codigo }, spacing: { after: j === x.lineas.length - 1 ? 100 : 0, line: 240 }, indent: { left: 700, right: 140 }, children: [new TextRun({ text: linea || " ", font: "Consolas", size: 18 })] })),
          );
        }
      }
      hijos.push(new Paragraph({ spacing: { after: compacto ? 20 : 60 }, children: [] }));
    } else if (b.t === "img") {
      const grupo = [b];
      while (bloques[k + 1]?.t === "img" && /movil/.test(b.ruta) === /movil/.test(bloques[k + 1].ruta)) grupo.push(bloques[++k]);
      hijos.push(...imagenes(grupo));
    }
  }

  const base = { font: "Calibri", size: tam };
  return new Document({
    creator: "Equipo del proyecto SIA-T",
    title: `SIA-T: ${def.corto}`,
    description: "I.E.P. Peruano Francés · Versión 1.0 · 28/11/2026",
    styles: {
      default: { document: { run: base } },
      paragraphStyles: [
        { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: compacto ? 36 : 44, bold: true, color: COLOR.titulo }, paragraph: { spacing: { before: 0, after: compacto ? 80 : 160 }, keepNext: true } },
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: compacto ? 26 : 30, bold: true, color: COLOR.titulo }, paragraph: { spacing: { before: compacto ? 140 : 320, after: compacto ? 60 : 120 }, keepNext: true, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: COLOR.acento, space: 2 } } } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 25, bold: true, color: COLOR.titulo }, paragraph: { spacing: { before: 220, after: 80 }, keepNext: true, outlineLevel: 1 } },
      ],
      characterStyles: [{ id: "Hyperlink", name: "Hyperlink", basedOn: "DefaultParagraphFont", run: { color: "1F4E9C", underline: { type: "single" } } }],
    },
    numbering: {
      config: [
        { reference: "vinetas", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
        ...numeraciones,
      ],
    },
    sections: [
      {
        properties: { page: { size: { width: A4.ancho, height: A4.alto }, margin: { top: compacto ? 900 : 1247, bottom: compacto ? 800 : 1134, left: margen, right: margen, header: 500, footer: 450 } } },
        headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: COLOR.borde, space: 2 } }, children: [new TextRun({ text: `SIA-T · ${def.corto} · Versión 1.0 · I.E.P. Peruano Francés`, size: 17, color: COLOR.gris })] })] }) },
        footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Página ", size: 17, color: COLOR.gris }), new TextRun({ children: [PageNumber.CURRENT], size: 17, color: COLOR.gris }), new TextRun({ text: " de ", size: 17, color: COLOR.gris }), new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 17, color: COLOR.gris })] })] }) },
        children: hijos,
      },
    ],
  });
}

fs.mkdirSync(SALIDA, { recursive: true });
for (const def of DOCUMENTOS) {
  const buffer = await Packer.toBuffer(construir(def));
  const destino = path.join(SALIDA, def.docx);
  fs.writeFileSync(destino, buffer);
  console.log(`${path.relative(RAIZ, destino)}  ${(buffer.length / 1024).toFixed(0)} KB`);
}
