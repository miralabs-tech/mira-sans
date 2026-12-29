# The site of Mira Sans

[miralabs-tech.github.io/miralabs-font](https://miralabs-tech.github.io/miralabs-font/): the page that shows the font, and the one that composes a variant in the browser. This branch holds the site alone; the font lives on [`main`](https://github.com/miralabs-tech/miralabs-font/tree/main).

Made with [standarui](https://github.com/miralabs-tech/standarui) and [bun](https://bun.sh).

```sh
bun install
bun run dev        # http://localhost:4173/miralabs-font/, and /miralabs-font/games/ in the colours of miralabs.games
bun run test       # the names written in the fonts, nothing else moved
bun run e2e        # Chromium, Firefox and WebKit; needs bunx playwright install once
bun run font       # after the font changed: brings it from ../mira-sans, a checkout of main with its programs built
```

A push on this branch publishes it.
