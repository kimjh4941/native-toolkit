// Put a short note under each heading of a translated page whose English section changed after it was
// translated (stage 1 design v2, 3.2). The status comes from translation-status.json, which
// scripts/common/translation_status.py writes before every build (npm run status); a build without it stops.
// Runs after heading-ids.mjs, which marks each heading with its id.
import { readFileSync } from 'node:fs';

const CONTENT = 'src/content/docs/';
const TEXT = {
	ja: ['この節は訳した後に英語が更新されています。', '英語の節'],
	ko: ['이 절은 번역한 뒤에 영어 원문이 바뀌었습니다.', '영어 절'],
};

export default function staleNotes({ statusPath }) {
	const status = JSON.parse(readFileSync(statusPath, 'utf8'));
	return (tree, file) => {
		const full = file.path ?? '';
		const at = full.indexOf(CONTENT);
		if (at < 0) return;
		const rel = full.slice(at + CONTENT.length);
		const lang = rel.split('/')[0];
		if (!(lang in TEXT)) return;
		const page = status.pages[rel];
		if (!page) throw new Error(`${rel}: not in translation-status.json (run npm run status)`);
		const english = `/${rel.slice(lang.length + 1, -3).replace(/(^|\/)index$/, '')}/`.replace(/\/+/g, '/');
		const out = [];
		for (const node of tree.children) {
			out.push(node);
			const id = node.type === 'heading' ? node.data?.ntkSection?.id : null;
			if (id && page.sections[id] === 'stale') {
				const [say, link] = TEXT[lang];
				out.push({
					type: 'html',
					value: `<p class="ntk-stale-note">${say}<a href="${english}#${id}" lang="en">${link}</a></p>`,
				});
			}
		}
		tree.children = out;
	};
}
