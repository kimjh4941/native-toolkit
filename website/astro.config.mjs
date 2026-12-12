// Stage 0 prototype. Each version is built once with its own base path (plan v3, 4.2).
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import siteLinks from './src/plugins/site-links.mjs';

const version = process.env.SITE_VERSION ?? '1.15.0';
const latest = process.env.LATEST_VERSION ?? version;
const site = 'https://kimjh4941.github.io';
const base = `/native-toolkit/${version}`;
// API reference is English only and not copied per language, so its links are absolute (Starlight would add /ja/ to a root-relative link).
const api = `${site}${base}/api`;

export default defineConfig({
	site,
	base,
	trailingSlash: 'always',
	markdown: { rehypePlugins: [[siteLinks, { base }]] },
	vite: {
		define: {
			__SITE_VERSION__: JSON.stringify(version),
			__LATEST_VERSION__: JSON.stringify(latest),
		},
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
				{ label: 'Overview', slug: 'index' },
				{
					label: 'Guides',
					translations: { ja: 'ガイド', ko: '가이드' },
					items: [{ slug: 'clipboard' }, { slug: 'dialog' }, { slug: 'notification' }, { slug: 'share' }],
				},
				{
					label: 'Specifications',
					translations: { ja: '仕様', ko: '사양' },
					items: [{ autogenerate: { directory: 'spec' } }],
				},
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
				Banner: './src/components/Banner.astro',
				FallbackContentNotice: './src/components/FallbackContentNotice.astro',
			},
			routeMiddleware: './src/routeData.ts',
		}),
	],
});
