// Turn the source's links into site paths (stage 0 prototype, kept for stage 1).
//
// The source links like GitHub does, relative to the file: `../ios/clipboard.md#c-abi`, `migrate-2-0.md`.
// Images are written from the site's root: `/images/macos/clipboard/x.webp` (design v2, 5.1).
// Astro renders a page once and reuses the HTML for every locale that falls back to it, so a relative link in
// the output would resolve under the wrong locale. This plugin makes every link absolute from the file's own
// place, and puts the version's base in front of root paths, so English content keeps pointing at English pages.
//
// A page's URL is its file path without `.md`, which holds only while file and folder names use [a-z0-9-]
// (Astro would drop other characters, as it drops the dot of `migrate-2.0`). A link to a page with another
// name stops the build instead of guessing the URL. In raw HTML only the href of <a> and the src of <img> are
// links, whichever quotes and case they are written with.
const CONTENT = 'src/content/docs/';
const PAGE_PATH = /^[a-z0-9-]+(\/[a-z0-9-]+)*$/;

function sitePath(base, fileRel, url) {
	if (/^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith('//') || url.startsWith('#')) return url;
	if (url.startsWith('/')) return url.startsWith(`${base}/`) ? url : `${base}${url}`;
	const m = /^([^?#]*)(\?[^#]*)?(#.*)?$/.exec(url);
	const [, pathPart, query = '', hash = ''] = m;
	const dir = fileRel.includes('/') ? fileRel.slice(0, fileRel.lastIndexOf('/') + 1) : '';
	let path = new URL(pathPart, `http://x/${dir}`).pathname.slice(1);
	if (!path.endsWith('.md')) throw new Error(`${fileRel}: a relative link that is not a page: ${url}`);
	path = path.slice(0, -3);
	if (!PAGE_PATH.test(path)) throw new Error(`${fileRel}: a page name outside [a-z0-9-]: ${url}`);
	path = path === 'index' ? '' : path.endsWith('/index') ? path.slice(0, -5) : `${path}/`;
	return `${base}/${path}${query}${hash}`;
}

const TAG = /<(a|img)\b[^>]*>/gi;
const ATTR = /(\s(href|src)\s*=\s*)("([^"]*)"|'([^']*)'|([^\s"'=<>`]+))/gi;

function rewriteRaw(base, fileRel, html) {
	return html.replace(TAG, (tag, name) =>
		tag.replace(ATTR, (all, lead, attr, _q, dq, sq, bare) => {
			const wanted = name.toLowerCase() === 'a' ? 'href' : 'src';
			if (attr.toLowerCase() !== wanted) return all;
			const value = dq ?? sq ?? bare;
			return `${lead}"${sitePath(base, fileRel, value)}"`;
		}),
	);
}

export default function siteLinks({ base }) {
	return (tree, file) => {
		const full = file.path ?? file.history?.[0] ?? '';
		const at = full.indexOf(CONTENT);
		if (at < 0) return;
		const fileRel = full.slice(at + CONTENT.length);
		if (!PAGE_PATH.test(fileRel.replace(/\.md$/, ''))) throw new Error(`${fileRel}: a page name outside [a-z0-9-]`);
		const visit = (node) => {
			if (node.type === 'element') {
				const p = node.properties ?? {};
				if (node.tagName === 'a' && typeof p.href === 'string') p.href = sitePath(base, fileRel, p.href);
				if (node.tagName === 'img' && typeof p.src === 'string') p.src = sitePath(base, fileRel, p.src);
			} else if (node.type === 'raw' && typeof node.value === 'string') {
				node.value = rewriteRaw(base, fileRel, node.value);
			}
			for (const child of node.children ?? []) visit(child);
		};
		visit(tree);
	};
}
