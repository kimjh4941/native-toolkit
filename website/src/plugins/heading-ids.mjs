// Give each heading the id written in the comment on the line before it (stage 1 design v2, 3.1):
//
//   <!-- id: copy-sensitive -->            <!-- id: copy-sensitive src: 3f2a9c1b -->
//   ### Copy - Sensitive                   ### コピー（機密）
//
// Astro's rehypeHeadingIds keeps an id that is already there, so the table of contents and the anchors use it.
// The comment is removed from the page. A comment that is not followed by a heading, a heading without one,
// and an id used twice on a page stop the build: no id is made up here (scripts/common/docs_source.py and
// the checks say the same). Headings and id comments are read at the top level of the page only: one inside a
// list, a quote or any other container stops the build, as docs_source does.
const ID = /^<!-- id: ([a-z0-9]+(?:-[a-z0-9]+)*)(?: src: ([0-9a-f]{8}))? -->$/;
const ANY = /^\s*<!--\s*id:/;

export default function headingIds() {
	return (tree, file) => {
		const where = file.path ?? '';
		const seen = new Set();
		const children = tree.children;
		const keep = [];
		for (let i = 0; i < children.length; i++) {
			const node = children[i];
			if (node.type === 'html' && ANY.test(node.value)) {
				const m = ID.exec(node.value.trim());
				const next = children[i + 1];
				if (!m) throw new Error(`${where}:${node.position?.start.line}: malformed id comment ${node.value}`);
				if (!next || next.type !== 'heading' || next.position.start.line !== node.position.end.line + 1) {
					throw new Error(`${where}:${node.position?.start.line}: id comment not followed by a heading`);
				}
				if (seen.has(m[1])) throw new Error(`${where}: id ${m[1]} is used twice`);
				seen.add(m[1]);
				next.data ??= {};
				next.data.hProperties = { ...(next.data.hProperties ?? {}), id: m[1] };
				next.data.ntkSection = { id: m[1], src: m[2] ?? null };
				continue; // the comment itself is not rendered
			}
			if (node.type === 'heading' && !node.data?.ntkSection) {
				throw new Error(`${where}:${node.position?.start.line}: heading without an id comment`);
			}
			keep.push(node);
		}
		tree.children = keep;
		const nested = (node, depth) => {
			for (const child of node.children ?? []) {
				if (depth > 0 && (child.type === 'heading' || (child.type === 'html' && ANY.test(child.value)))) {
					throw new Error(`${where}:${child.position?.start.line}: a heading or id comment inside a ${node.type} (not supported)`);
				}
				nested(child, depth + 1);
			}
		};
		nested(tree, 0);
	};
}
