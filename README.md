# Shopify redirect checker

**After a move to Shopify, test every 301 redirect on the live store: right page, one hop, no 404, no home page.**

Uploading a redirects CSV to Shopify doesn't mean the redirects work. A typo, a page that still exists at the old address, or a target that was renamed, and Google lands on a 404 instead of your product. This script opens every old URL and tells you which ones are broken.

On a real Shopify migration we tested **108 redirects this way, and every one lands on the new page**. The whole build is in the video below.

## Watch the video

[![Claude Code Built an $8,000 Shopify Store in Hours](https://img.youtube.com/vi/jwSVCP-DSfc/maxresdefault.jpg)](https://www.youtube.com/watch?v=jwSVCP-DSfc)

Full write-up with costs, the SEO migration and the redirects: **[I built an $8,000 Shopify store with Claude Code](https://proofofdata.io/ai-vibe-coding/i-built-an-8000-shopify-store-with-claude-code-real-client/)**

## Quick start

Python 3.8+, standard library only.

```bash
python check_redirects.py redirects.csv --site https://www.yourstore.com
```

`redirects.csv` is the file Shopify imports and exports (in the Shopify admin, search for **URL redirects** and click **Export**), or the CSV from the [Shopify redirect mapper](https://github.com/iiwhocaresii/shopify-redirect-mapper). See `redirects.example.csv`.

## What it checks

| Verdict | Meaning |
|---|---|
| `OK` | one 301 straight to the expected page, which returns 200 |
| `WARN` temporary redirect | a 302/307 instead of a 301 |
| `WARN` redirect chain | right page, but through 2+ hops |
| `FAIL` no redirect, page still exists | the old URL returns 200, so Shopify never fires the redirect |
| `FAIL` no redirect | the old URL returns 404 |
| `FAIL` goes to the home page | Google treats that like a missing page |
| `FAIL` wrong target / ends on 404 | the redirect points somewhere else, or the new page is gone |

Results go to `redirect-report.csv` (opens in Excel). The script exits with code 1 when anything fails, so you can run it in CI after every theme or URL change.

## Options

| Option | Default | |
|---|---|---|
| `--site` | (required) | your live store |
| `--out` | `redirect-report.csv` | report file |
| `--workers` | `4` | parallel requests |
| `--delay` | `0.2` | pause after each request, seconds |
| `--timeout` | `15` | seconds per request |

Run the tests with `python test_check_redirects.py` (local server, no internet needed).

## Related

- [Shopify redirect mapper](https://iiwhocaresii.github.io/shopify-redirect-mapper/): build the redirects CSV in the first place.
- Lost traffic after the move already? [What usually causes it and what to fix first](https://proofofdata.io/scenarios/moved-to-shopify-lost-google-traffic/).

## License

MIT. Made by [PROOF OF DATA](https://proofofdata.io/), SEO for online stores measured in orders.
