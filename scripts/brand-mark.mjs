// Generates assets/mark.svg and assets/mark-ondark.svg: a timeline with a cue's start and end
// marks and the span between them, above two centred subtitle lines. Colours from
// assets/palette.json. Usage: node scripts/brand-mark.mjs
import { readFileSync, writeFileSync } from 'node:fs';

export function loadPalette() {
  return JSON.parse(readFileSync(new URL('../assets/palette.json', import.meta.url), 'utf8'));
}

// [x, y, width, height, colourKey] on a 64 x 64 grid.
const SHAPES = [
  [4, 15, 56, 3, 'cue'], // the timeline
  [16, 6, 5, 21, 'cue'], // start mark
  [43, 6, 5, 21, 'cue'], // end mark
  [21, 12, 22, 9, 'cue'], // the cue's span
  [8, 36, 48, 8, 'text'], // first subtitle line
  [16, 50, 32, 8, 'text'], // second subtitle line
];

export function markBody(colours) {
  return SHAPES.map(
    ([x, y, w, h, key]) =>
      `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(2, h / 2)}" fill="${colours[key]}"/>`,
  ).join('\n  ');
}

function markSvg(name, colours) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" role="img" aria-label="${name}">
  <title>${name}</title>
  ${markBody(colours)}
</svg>
`;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const p = loadPalette();
  writeFileSync(new URL('../assets/mark.svg', import.meta.url), markSvg(p.name, p.mark.light));
  writeFileSync(new URL('../assets/mark-ondark.svg', import.meta.url), markSvg(p.name, p.mark.dark));
  console.log('wrote assets/mark.svg and assets/mark-ondark.svg');
}
