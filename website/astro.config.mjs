// The documentation site (artifact/topics/manual-website). Each version is built once with its own base path
// (plan v3, 4.2): SITE_VERSION names it, and website/release.json gives the values of the version marks.
import { defineConfig } from 'astro/config';
import { unified } from '@astrojs/markdown-remark';
import starlight from '@astrojs/starlight';
import { readFileSync } from 'node:fs';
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
// The API reference is English only and not copied per language, and the list of versions is outside every
// version. Their links are written with the origin, or Starlight would put /ja/ in front of them;
// src/routeData.ts takes the origin off again in the built pages.
const api = `${site}${base}/api`;
const apiRoots = JSON.parse(readFileSync(here('./api-roots.json'), 'utf8')).roots;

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
			title: `native-toolkit ${version}`,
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
					label: 'Specification',
					translations: { ja: '仕様', ko: '사양' },
					items: [{ autogenerate: { directory: 'spec' } }],
				},
				{
					label: 'API reference',
					translations: { ja: 'API リファレンス', ko: 'API 레퍼런스' },
					items: apiRoots.map((r) => ({ label: r.label, link: `${api}/${r.path}/${r.entry}` })),
				},
				{
					label: 'All versions',
					translations: { ja: '版の一覧', ko: '버전 목록' },
					link: `${site}/native-toolkit/`,
				},
			],
			routeMiddleware: './src/routeData.ts',
			components: {
				Banner: './src/components/Banner.astro',
				FallbackContentNotice: './src/components/FallbackContentNotice.astro',
				MarkdownContent: './src/components/MarkdownContent.astro',
				PageTitle: './src/components/PageTitle.astro',
			},
		}),
	],
});
