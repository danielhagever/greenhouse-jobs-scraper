# Greenhouse jobs scraper: every open job on any Greenhouse board, with pay ranges

One Python file, no dependencies, no API key and no browser. Give it a board (`stripe`, or the address of the
company's jobs page) and it writes every open job to a CSV, from the public API Greenhouse runs for exactly this.
[`companies.csv`](companies.csv) lists 1,000 companies that use Greenhouse, with the token of each board.

- [Quick start](#quick-start)
- [Companies that use Greenhouse](#companies-that-use-greenhouse)
- [Only new jobs](#only-new-jobs)
- [What will catch you out](#what-will-catch-you-out)
- [By company name, or on other systems](#by-company-name-or-on-other-systems)
- [FAQ](#faq)

## Quick start

```bash
git clone https://github.com/danielhagever/greenhouse-jobs-scraper && cd greenhouse-jobs-scraper
python3 greenhouse_jobs.py stripe
python3 greenhouse_jobs.py https://job-boards.greenhouse.io/anthropic --title engineer --location london
python3 greenhouse_jobs.py andurilindustries --pay --title engineer
python3 greenhouse_jobs.py --top 25 --title "data engineer"
```

What the first three printed on 2026-12-27:

```
stripe: 722 open, 722 kept
722 jobs written to jobs.csv

anthropic: 738 open, 15 kept
15 jobs written to jobs.csv

andurilindustries: 2646 open, 1612 kept
1612 jobs written to jobs.csv
```

Each row has the company, title, location, first published and updated dates, job id and link. With `--pay` it also has
the pay range the employer publishes:

```
company,title,location,pay_min,pay_max,currency,pay_for,first_published,updated_at,job_id,board,url
Anduril Industries,2027 Business Operations Engineer Intern,"Ashville, Ohio, United States; Costa Mesa, California, United States",24.0,45.0,USD,US Hourly Range,2026-10-21T15:51:44-04:00,2026-12-22T19:46:20-05:00,5271672007,andurilindustries,https://boards.greenhouse.io/andurilindustries/jobs/5271672007?gh_jid=5271672007
Anduril Industries,2027 Early Career Firmware Engineer,"Costa Mesa, California, United States",112000.0,149000.0,USD,US Salary Range,2026-09-22T14:27:15-04:00,2026-12-22T19:46:20-05:00,5246141007,andurilindustries,https://boards.greenhouse.io/andurilindustries/jobs/5246141007?gh_jid=5246141007
```

## Companies that use Greenhouse

[`companies.csv`](companies.csv) has the 1,000 largest boards by open jobs on 2026-12-27, out of about 6,400 we read
every night: SpaceX, Anduril, Anthropic, Databricks, Stripe, Cloudflare, MongoDB, Datadog, DoorDash, Okta, Waymo,
Roblox, GitLab, Coinbase and so on.

```
company,board,open_roles,url
Anthropic,anthropic,736,https://boards.greenhouse.io/anthropic
```

The link opens the board, or the employer's own careers page where the board sends its visitors there.

For a company that is not in it, open its careers page, click any job and read the address: the token is what follows
`greenhouse.io/`. On a careers page with its own domain, look for `gh_jid=` in the job's address, and for
`boards.greenhouse.io/embed/job_board?for=TOKEN` in the page's source.

## Only new jobs

```bash
python3 greenhouse_jobs.py stripe figma --new      # the first run remembers what is there
python3 greenhouse_jobs.py stripe figma --new      # from then on, only what was added since
```

The ids are kept in `seen.json` beside the script, so one line in `cron` is a daily job alert.

## What will catch you out

Each of these was measured on 2026-12-27.

1. **The token is not the company's name.** `anduril` answers 404, `andurilindustries` has 2,646 jobs. A 404 means a wrong
   token, not a company that is not hiring.
2. **Pay has to be asked for.** Without `?pay_transparency=true` there is no pay field at all. With it, 2,444 of Anduril's
   2,646 jobs had a range. The numbers are in cents, and a range can be yearly or hourly: read its `title`.
3. **A posting is not a job.** SpaceX has 3,635 postings and 2,525 jobs behind them, because one job open in three places
   is three postings. `internal_job_id` groups them.
4. **Descriptions are heavy.** `?content=true` turned Stripe's 440 KB answer into 5.6 MB, and the HTML inside is escaped
   (`&lt;p&gt;`), so unescape it before you strip the tags.
5. **There is no paging.** The whole board is one answer, and `meta.total` says how many jobs to expect. The script
   compares the two and says when they differ.

## By company name, or on other systems

This script needs the board's token, and it reads Greenhouse only. Two hosted tools do the rest, both on Apify:

- [**Company Jobs Scraper**](https://apify.com/glitchbound/ats-jobs-scraper) takes a company's name or website and finds
  the board itself, on Greenhouse, Lever, Ashby, Workday, Oracle and 19 other systems, with the same fields for all.
- [**Greenhouse Jobs API**](https://apify.com/glitchbound/greenhouse-jobs-api) searches every Greenhouse board we read at
  once, by title, place, salary or date, without a list of companies.

```bash
curl -s -X POST -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"companies": ["Stripe", "Marriott", "NVIDIA"], "titleKeywords": ["engineer"], "maxItems": 20}' \
  "https://api.apify.com/v2/acts/glitchbound~ats-jobs-scraper/run-sync-get-dataset-items"
```

## FAQ

**Does Greenhouse have a public jobs API?**
Yes, `boards-api.greenhouse.io/v1/boards/{token}/jobs`. It is documented, needs no key for reading, and is what companies
use to show their jobs on their own site. This script calls nothing else.

**Can I search all Greenhouse jobs at once?**
Not with Greenhouse's API: it answers one board at a time. `--top 1000` walks the boards of `companies.csv`, one every half
second, or use the hosted search above.

**Which companies use Greenhouse?**
[`companies.csv`](companies.csv) has 1,000 of them.

**What about Lever, Ashby and Workday?**
Each has its own public endpoint. They are listed with a tested `curl` in
[job-board-apis](https://github.com/danielhagever/job-board-apis), and Workday has a quick start of its own,
[workday-jobs-scraper](https://github.com/danielhagever/workday-jobs-scraper).

Not affiliated with Greenhouse Software. A board that does not read, or a company to add? Open an issue.

## License

MIT
