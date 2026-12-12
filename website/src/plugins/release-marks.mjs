// Replace the version marks {{release}} and {{lib.<os>}} with the values of website/release.json
// (stage 1 design v2, 5.2), in text, inline code, code blocks, HTML and link URLs. An unknown mark stops the
// build, so a typo never reaches the site as text. scripts/common/docs_source.py replaces them the same way
// for the checkers.
import { readFileSync } from 'node:fs';

// Anything that looks like a mark must be a known one, so that {{relese}} or {{lib.iOS}} stops the build.
// {{1, 2}} (C++) does not look like one. The same rule as scripts/common/docs_source.py (MARK_LIKE).
const MARK = /\{\{\s*([A-Za-z][A-Za-z0-9_.]*)\s*\}\}/g;
const OSES = ['android', 'ios', 'macos', 'windows'];
const VERSION = /^\d+\.\d+\.\d+$/;

export function releaseValues(path) {
	const data = JSON.parse(readFileSync(path, 'utf8'));
	const keys = Object.keys(data).sort().join();
	const libs = Object.keys(data.lib ?? {}).sort().join();
	if (keys !== 'lib,release' || libs !== OSES.join()) {
		throw new Error(`${path}: keys must be release and lib.{${OSES.join(', ')}}`);
	}
	const values = { release: data.release };
	for (const [os, version] of Object.entries(data.lib)) values[`lib.${os}`] = version;
	for (const [k, v] of Object.entries(values)) {
		if (typeof v !== 'string' || !VERSION.test(v)) throw new Error(`${path}: ${k} is not a version x.y.z: ${v}`);
	}
	return values;
}

export default function releaseMarks({ values }) {
	const replace = (text, where) =>
		text.replace(MARK, (all, key) => {
			if (!(key in values) || all !== `{{${key}}}`) throw new Error(`${where}: unknown version mark ${all}`);
			return values[key];
		});
	return (tree, file) => {
		const where = file.path ?? '';
		const visit = (node) => {
			if (typeof node.value === 'string' && ['text', 'inlineCode', 'code', 'html'].includes(node.type)) {
				node.value = replace(node.value, where);
			}
			if (typeof node.url === 'string') node.url = replace(node.url, where);
			for (const child of node.children ?? []) visit(child);
		};
		visit(tree);
	};
}
