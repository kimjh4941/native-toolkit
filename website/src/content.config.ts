import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

export const collections = {
	docs: defineCollection({
		loader: docsLoader(),
		// translation.intro: the hash of the English title and intro this translation follows (design v2, 3.2).
		// Without `extend`, Zod would drop the key without a word.
		schema: docsSchema({
			extend: z.object({
				translation: z.object({ intro: z.string().regex(/^[0-9a-f]{8}$/) }).optional(),
			}),
		}),
	}),
};
