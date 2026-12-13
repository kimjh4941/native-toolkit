// Links of the sidebar and of previous/next that point into this site are root-relative in the built pages.
// astro.config.mjs has to write them with the origin, because Starlight puts /ja/ or /ko/ in front of a
// root-relative link, and neither the API reference nor the list of versions exists per language. Without the
// origin, a version taken from its archive works wherever it is served (stage 2 design v2, 4.2).
import { defineRouteMiddleware } from '@astrojs/starlight/route-data';

type Entry = { type?: string; href?: string; entries?: Entry[] };

export const onRequest = defineRouteMiddleware((context) => {
	const origin = context.site?.origin;
	if (!origin) return;
	const strip = (entry: Entry | undefined) => {
		if (!entry) return;
		if (entry.entries) entry.entries.forEach(strip);
		else if (entry.href?.startsWith(`${origin}/`)) entry.href = entry.href.slice(origin.length);
	};
	const route = context.locals.starlightRoute;
	(route.sidebar as Entry[]).forEach(strip);
	strip(route.pagination.prev as Entry | undefined);
	strip(route.pagination.next as Entry | undefined);
});
