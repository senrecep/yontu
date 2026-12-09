// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

const moved = ['/yontu/en/', '/yontu/en/install/', '/yontu/kurulum/'];

export default defineConfig({
  site: 'https://senrecep.github.io',
  base: '/yontu',
  trailingSlash: 'always',
  output: 'static',
  build: { format: 'directory' },
  integrations: [
    sitemap({
      // 404 and the redirect stubs of moved pages stay out.
      filter: (page) => !page.includes('/404') && !moved.includes(new URL(page).pathname),
      // /english/ is a separate product, not a translation of the tr and en pages.
      serialize: (item) => {
        if (item.url.includes('/english/')) delete item.links;
        return item;
      },
      i18n: {
        defaultLocale: 'en',
        locales: { en: 'en', tr: 'tr' },
      },
    }),
  ],
});
