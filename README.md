# Home board

One black-and-white page for an e-ink pad: current and next electricity price, next buses, next bin collection.

- `public/index.html`: the page. Redraws every minute and reloads bus data every 5 minutes.
- `public/tariff.js`: electricity prices and hours. Edit here when the tariff changes.
- `api/board.py`: Vercel function. Reads bus times from nctx.co.uk, falling back to bustimes.org (scheduled times only), and the next collection from `events.en-GB.ics`.
- `events.en-GB.ics`: bin calendar, used when `BIN_ICS_URL` is not set or fails.
- `archive/octopus/`: the retired Octopus Agile version. Run it from inside that folder; from the repo root it would overwrite `public/index.html`.

Tests: `python api/board.py` and `node test_tariff.js`. Pushing to `main` runs both, then deploys to Vercel.
The deploy needs the GitHub secrets `VERCEL_TOKEN`, `VERCEL_ORG_ID` and `VERCEL_PROJECT_ID`.

## Updating the bin calendar

Look up your address on the [council page](https://www.nottinghamcity.gov.uk/information-for-residents/bin-and-rubbish-collections/check-my-bin-collection-day/) and choose the option to get a calendar. Then either:

- **Use the link (no yearly update):** copy the calendar link (it contains `.ics`) into a Vercel environment variable named `BIN_ICS_URL`, then redeploy. Keep it out of the repo: it identifies your address.
- **Replace the file:** open the link, save it over `events.en-GB.ics`, delete the `X-WR-CALNAME` line (it contains your address), then commit and push.
