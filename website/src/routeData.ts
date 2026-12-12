// Point the canonical link of every page at the same page of the latest version (plan v3, 3.3).
import { defineRouteMiddleware } from '@astrojs/starlight/route-data';

declare const __SITE_VERSION__: string;
declare const __LATEST_VERSION__: string;

export const onRequest = defineRouteMiddleware((context) => {
	if (__SITE_VERSION__ === __LATEST_VERSION__) return;
	for (const entry of context.locals.starlightRoute.head) {
		if (entry.tag === 'link' && entry.attrs?.rel === 'canonical' && typeof entry.attrs.href === 'string') {
			entry.attrs.href = entry.attrs.href.replace(`/native-toolkit/${__SITE_VERSION__}/`, `/native-toolkit/${__LATEST_VERSION__}/`);
		}
	}
});
