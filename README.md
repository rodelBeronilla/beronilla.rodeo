# beronilla.rodeo

The source of [beronilla.rodeo](https://beronilla.rodeo), my personal site, and the small amount of tooling that deploys it.

It is a handful of static files (`index.html`, `404.html`, `sent.html`, one stylesheet, one script, plus a favicon, a social-preview image and `security.txt`). No framework, no build step, no bundler, no dependencies, and nothing to install before you can read it. The page you get is the files in `site/`, served as they are.

## What's interesting in here

It is built to be fast and quiet. System fonts, no images on the page (`og.png` is only the social-preview card), one stylesheet, one script, and no third-party requests at all. The footer reads the browser's own timing data and reports what the page actually cost to load. Each section is laid out to fill one screen, so the page reads as six pages rather than one long scroll.

The one interactive thing is the grid of dots in the header. Every calendar month since January 2015 is one record, with the degree counted as its class terms from September to April rather than as a continuous block, generated in the browser from the dates in the Experience section, and the three buttons group those records by year, by place, or by activity. Grouped by year the columns are months, January on the left, so each row is one year of twelve; the other groupings get the full width with the name above each block. Every dot carries a tooltip naming its month and where it was spent. A dot keeps its colour when the grouping changes, which is what makes the regrouping worth watching: months that were two things at once, a part-time job running through the class terms of 2017 and 2018, carry both colours. It is a pivot table that happens to be drawn as dots, and it stops moving as soon as it has arrived.

| Path | What it is |
|------|------------|
| `site/index.html` | The page |
| `site/style.css` | All of the styling |
| `site/app.js` | Theme switch, command palette, navigation, load-cost readout, the contact form's proof of work |
| `site/404.html` | Not-found page, same system |
| `site/sent.html` | Where the contact form lands after a successful send |
| `site/og.png`, `site/favicon.svg`, `site/.well-known/security.txt` | Social-preview image, icon, security contact file |
| `contact-relay/` | The form backend: a standard-library Python service, its Dockerfile and compose file |
| `scripts/deploy.py` | Copies `site/` to the docroot, content-hashes the asset links, smoke-tests the result |
| `server-config/Caddyfile` | A mirror of the live Caddy vhost (headers, caching, the `/contact` routes) |

## Running it

Any static server will do:

```bash
cd site && python3 -m http.server 8080
```

## Deploying it

`main` is production and changes only through a pull request; the deploy runs after a merge that changes `site/`.

The site is served by Caddy on a machine in my house. The deploy script copies the files, stamps each asset link with a hash of its contents so browsers pick up changes immediately, and then checks that the live page and every stamped asset return 200.

```bash
python scripts/deploy.py                 # defaults to the local docroot
python scripts/deploy.py /path/to/docroot
```

Pages are served with `Cache-Control: public, max-age=60, stale-if-error=86400`; the hashed assets (`.css`, `.js`, `.svg`) with `public, max-age=604800`.

## The contact form

The page has one form, posting to `/contact` on the same origin, so the Content-Security-Policy does not change. Caddy routes `/contact` and `/contact/challenge` to `contact-relay/`, a small standard-library Python service that joins the reverse proxy's Docker network. The page fetches a signed, expiring, single-use proof-of-work puzzle from `/contact/challenge` and solves it in the background. The relay checks the request's `Origin`, drops anything that filled the honeypot, and rate-limits by sender and in total. A message with a valid proof is emailed straight away; one without, or any message once more than five went out in the last hour, waits in a queue and goes out in one digest email an hour, so nothing is dropped. Mail goes through Gmail SMTP with an app password that lives only in `contact-relay/.env`. The address appears nowhere in the page, the repo or the headers; replies go to the sender's address. A real submission ends on `sent.html`, and anything else gets a one-line page in the same style.

```bash
cd contact-relay
cp .env.example .env            # fill in GMAIL_USER and GMAIL_APP_PASSWORD
docker compose up -d --build    # joins the proxy network as contact-relay:8080
```

## Notes

The Content-Security-Policy (`style-src 'self'`, `connect-src 'self'`, no third-party sources) pins the SHA-256 of the one inline script in `index.html`, the three lines that set the colour theme before first paint. If you edit that script, the hash in the live Caddy vhost and in `server-config/Caddyfile` has to change with it.

No analytics, no trackers, no cookies. The theme choice is kept in your own browser and never leaves it.
