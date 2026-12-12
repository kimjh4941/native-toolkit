import {fromMarkdown} from 'mdast-util-from-markdown';
import {gfm} from 'micromark-extension-gfm';
import {gfmFromMarkdown} from 'mdast-util-gfm';
import fs from 'node:fs';
const t = fs.readFileSync(process.argv[2], 'utf8').replace(/^﻿/, '');
const tree = fromMarkdown(t, {extensions: [gfm()], mdastExtensions: [gfmFromMarkdown()]});
const out = [];
const map = {heading:'heading', paragraph:'paragraph', code:'code', html:'html', thematicBreak:'hr', blockquote:'quote'};
for (const n of tree.children) {
  const s = n.position.start.line, e = n.position.end.line;
  if (n.type === 'list') for (const i of n.children) out.push(['item', i.position.start.line, i.position.end.line]);
  else if (n.type === 'table') { n.children.forEach((r, k) => { out.push(['table_row', r.position.start.line, r.position.end.line]); if (k === 0) out.push(['table_sep', s + 1, s + 1]); }); }
  else out.push([map[n.type] ?? n.type, s, e]);
}
console.log(JSON.stringify(out));
