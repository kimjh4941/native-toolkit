// The documentation site (artifact/topics/manual-website). Each version is built once with its own base path
// (plan v3, 4.2): SITE_VERSION names it, and website/release.json gives the values of the version marks.
import { defineConfig } from 'astro/config';
import { unified } from '@astrojs/markdown-remark';
import starlight from '@astrojs/starlight';
import { fileURLToPath } from 'node:url';
import headingIds from './src/plugins/heading-ids.mjs';
import releaseMarks, { releaseValues } from './src/plugins/release-marks.mjs';
import siteLinks from './src/plugins/site-links.mjs';
import staleNotes from './src/plugins/stale-notes.mjs';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const values = releaseValues(here('./release.json'));
const version = process.env.SITE_VERSION ?? values.release;
const site = 'https://kimjh4941.github.io';
const base = `/native-toolkit/${version}`;
// The API reference is English only and not copied per language, so its links are absolute
// (Starlight would put /ja/ in front of a root-relative link).
const api = `${site}${base}/api`;

const osGroup = (label, dir) => ({
	label,
	items: [{ autogenerate: { directory: `guide/${dir}` } }],
});

export default defineConfig({
	site,
	base,
	trailingSlash: 'always',
	markdown: {
		processor: unified({
			remarkPlugins: [
				headingIds,
				[releaseMarks, { values }],
				[staleNotes, { statusPath: here('./translation-status.json') }],
			],
			rehypePlugins: [[siteLinks, { base }]],
		}),
	},
	integrations: [
		starlight({
			title: 'native-toolkit',
			defaultLocale: 'root',
			locales: {
				root: { label: 'English', lang: 'en' },
				ja: { label: '日本語', lang: 'ja' },
				ko: { label: '한국어', lang: 'ko' },
			},
			sidebar: [
				{ label: 'Overview', translations: { ja: '概要', ko: '개요' }, slug: 'index' },
				osGroup('Android', 'android'),
				osGroup('iOS', 'ios'),
				osGroup('macOS', 'macos'),
				osGroup('Windows', 'windows'),
				{
					label: 'API reference',
					translations: { ja: 'API リファレンス', ko: 'API 레퍼런스' },
					items: [
						{ label: 'Android (Kotlin)', link: `${api}/android/kotlin/` },
						{ label: 'Android (C)', link: `${api}/android/c/` },
						{ label: 'iOS (Swift)', link: `${api}/ios/swift/documentation/ioslibrary/` },
						{ label: 'iOS (C)', link: `${api}/ios/c/` },
						{ label: 'macOS (Swift)', link: `${api}/mac/swift/documentation/maclibrary/` },
						{ label: 'macOS (C)', link: `${api}/mac/c/` },
						{ label: 'Windows (C++)', link: `${api}/windows/cpp/` },
					],
				},
			],
			components: {
				PageTitle: './src/components/PageTitle.astro',
			},
		}),
	],
});
