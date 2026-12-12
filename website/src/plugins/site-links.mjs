// Turn the GitHub-style relative links of the Markdown source into site paths (stage 0 prototype).
//
// Source pages link like GitHub does: `notification.md#anchor`, `../ko/index.md`, `images/x.png`,
// relative to the file. Astro renders a page once and reuses the HTML for every locale that falls
// back to it, so relative links in the output would resolve under the wrong locale. This plugin
// makes them absolute from the file's own place, so English content keeps pointing at English pages.
const CONTENT = 'src/content/docs/';

function sitePath(base, fileRel, url) {
	if (/^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith('/') || url.startsWith('#')) return url;
	const [pathPart, hash = ''] = url.split('#');
	const dir = fileRel.includes('/') ? fileRel.slice(0, fileRel.lastIndexOf('/') + 1) : '';
	let path = new URL(pathPart, `http://x/${dir}`).pathname.slice(1);
	if (path.endsWith('.md')) {
		path = path.slice(0, -3);
		path = path === 'index' ? '' : path.endsWith('/index') ? path.slice(0, -5) : `${path}/`;
	}
	return `${base}/${path}${hash ? `#${hash}` : ''}`;
}

export default function siteLinks({ base }) {
	return (tree, file) => {
		const full = file.path ?? file.history?.[0] ?? '';
		const at = full.indexOf(CONTENT);
		if (at < 0) return;
		const fileRel = full.slice(at + CONTENT.length);
		const visit = (node) => {
			if (node.type === 'element') {
				const p = node.properties ?? {};
				if (node.tagName === 'a' && typeof p.href === 'string') p.href = sitePath(base, fileRel, p.href);
				if (node.tagName === 'img' && typeof p.src === 'string') p.src = sitePath(base, fileRel, p.src);
			} else if (node.type === 'raw' && typeof node.value === 'string') {
				node.value = node.value.replace(/\b(src|href)="([^"]+)"/g, (_, k, v) => `${k}="${sitePath(base, fileRel, v)}"`);
			}
			for (const child of node.children ?? []) visit(child);
		};
		visit(tree);
	};
}
