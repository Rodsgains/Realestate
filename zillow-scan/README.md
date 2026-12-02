# Daily Zillow seller-lead scan

A scheduled Claude session runs this each morning using the Zillow connector.
A plain cron job can't do it because the Zillow search is only available through that connector.

## Areas (GUESS, waiting on confirmation)
Provo, Orem, Lehi, American Fork, Springville, Spanish Fork, Payson, Pleasant Grove, Saratoga Springs, Eagle Mountain (all UT). No price filter yet.

## Steps for the scheduled session
1. Run three `zillow_property_search` calls for the areas above. Split by city when a search reports more than 100 matches.
   - `fsbo.json`: `homeStatuses: ["fsbo"]`
   - `preforeclosure.json`: `homeStatuses: ["preforeclosure"]`
   - `stale-price-cut-120d.json`: `daysOnZillow.min: 120`, `saleShowOnly: ["priceReduction"]`, exclude pending/underContract/contingent, home types singleFamily/townhome/condo/multiFamily
2. Save the raw results to `/mnt/project-files/leads/zillow-snapshots/<YYYY-MM-DD>/`.
3. Run `python3 zillow-scan/diff_snapshots.py <yesterday> <today> /mnt/project-files/leads/new-seller-leads-<date>.csv`.
4. For new Tier A FSBOs, look up the Zestimate and add a one-line talking point.
5. For each "Stale listing dropped off (likely expired)" row:
   - Search that city with `homeStatuses: ["recentlySold"]` and drop the address if it sold.
   - Get the Zestimate and its top comp with `get_zestimate`. If it says "The listing price ... is a key input", the home is still listed (likely pending or a builder listing): skip it. Also skip 2025+ builds with lot numbers (builder spec homes).
   - Fill the expired-listing call script, text and letter from `/mnt/project-files/leads/seller-scripts.md` section 4 with the address, city, last list price, comp address and comp price. Save them to `/mnt/project-files/leads/expired-drafts-<date>.md`.
   - Mark each one: "Confirm expired in MLS and check DNC before contacting."
   - Check the previous day's expired list: if any of those homes are back in today's stale results, it was a Zillow blip. Mark them "not expired" in the tracker and the drafts file, and say so in the summary.
6. Append new leads to the lead tracker and post a short summary in the project that links the drafts file.

## Rebuilding snapshots
`snap.py <since-ISO-time> <out_dir>` rebuilds the three snapshot files from this session's transcript, for when search results were shown inline instead of saved to disk.

## Rules
- Don't contact anyone. The scan only produces lists.
- Stale listings belong to other agents. Flag them only after they drop off without going pending.
