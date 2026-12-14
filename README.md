# India Price Tracker

Compare live prices for phones and laptops on **Amazon.in, Flipkart, Croma and Reliance Digital**, using [TinyFish](https://agent.tinyfish.ai) web agents. Results are shown in rupees (₹) in a comparison table, charts and a CSV, with an optional Claude-written summary.

It is a **personal price-comparison tool**: it reads publicly displayed prices and shows them to you. It does not set prices or share data with sellers. Please read [docs/RESPONSIBLE_USE.md](docs/RESPONSIBLE_USE.md) before adapting it for anything beyond personal shopping research. It covers price fixing, algorithmic collusion, scraping terms of service, and the use of the stealth browser profile.

## Features

- One agent per product per site, run in parallel with a **concurrency cap** and a **per-run time limit**, so a stuck run can't block the batch
- **Retry** only the checks that timed out or failed (not the ones where a site genuinely doesn't list the product)
- Comparison table with the cheapest site highlighted, plus the lowest price and the spread between sites
- Three front ends over the same code: a **CLI**, a **Streamlit app**, and a **Colab notebook**
- Agents are told not to guess: a missing product comes back as "not listed" with a reason, never an invented price

## Repository layout

```
india-price-tracker/
├── price_tracker/          # the package (no UI code)
│   ├── config.py           # site search URLs, default product list
│   ├── models.py           # Task, Result, Options, status constants
│   ├── agent.py            # TinyFish: schema, instructions, queue, parse results
│   ├── runner.py           # batch scheduler (concurrency, time limits, retries)
│   ├── analysis.py         # listings table, comparison pivot, status grid
│   ├── ai_summary.py       # optional Claude summary
│   ├── settings.py         # secret lookup (env vars, optional fallback)
│   └── cli.py              # command-line interface
├── streamlit_app.py        # Streamlit front end
├── notebooks/              # Colab quickstart
├── tests/                  # unit tests (no network or API key needed)
├── docs/RESPONSIBLE_USE.md # legal and ethical context
├── pyproject.toml
├── requirements.txt
└── .github/workflows/ci.yml
```

## Setup

You need Python 3.11+ and a TinyFish API key from <https://agent.tinyfish.ai/api-keys>.

```bash
git clone https://github.com/YOUR_USERNAME/india-price-tracker.git
cd india-price-tracker
pip install -e ".[app,ai]"          # or: pip install -r requirements.txt
export TINYFISH_API_KEY=your_key    # Windows: set TINYFISH_API_KEY=your_key
```

> A full run starts 40 agent runs (10 products x 4 sites) and uses TinyFish credits. Start small with `--only` and `--sites` as shown below.

## Usage

### Command line

```bash
# a quick, cheap test: one product on two sites
price-tracker --only "iphone 17" --sites Croma Flipkart

# everything, four runs at a time, with a Claude summary
price-tracker --concurrency 4 --summary

# laptops only, standard browser profile
price-tracker --category Laptops --no-stealth
```

`python -m price_tracker --help` lists every option. Results print as a table, and listings are saved to `india_prices.csv`. Timed-out or failed checks are retried once by default (`--retries`).

### Streamlit app

```bash
streamlit run streamlit_app.py
```

Set your key in the sidebar, or via environment variable / secrets (below). Tabs: Comparison, Charts, All listings, Run status, Claude summary.

**Deploy on Streamlit Community Cloud:** push the repo to GitHub, create an app at <https://share.streamlit.io> with `streamlit_app.py` as the main file, and add secrets under *Settings → Secrets* (see `.streamlit/secrets.toml.example`). Set `APP_PASSWORD` so strangers can't spend your credits.

### Google Colab

Open `notebooks/colab_quickstart.ipynb` in Colab (edit the repository URL in its first code cell to your own).

### As a library

```python
from price_tracker import Options, Task, make_client, run_tasks
from price_tracker.analysis import build_df, build_pivot, add_summary_columns

tasks = [Task("Phones", "iPhone 17", site) for site in ("Croma", "Flipkart")]
results = {}
run_tasks(make_client(), tasks, results, Options(max_concurrent=2), 
          on_progress=lambda done, total, running, waiting: print(done, "/", total))

df = build_df(results)
print(add_summary_columns(build_pivot(df, results)))
```

## Configuration

| Where | What |
|-------|------|
| `price_tracker/config.py` | `SITES` (search URL per retailer) and `DEFAULT_PRODUCTS`. Edit these to change what is tracked. If a site's column is always empty, its search URL may have changed. |
| `Options` (`models.py`) | `country`, `max_per_site`, `max_concurrent`, `per_run_min`, `overall_min`, `fast_mode`, `stealth` |
| Environment / secrets | `TINYFISH_API_KEY` (required), `ANTHROPIC_API_KEY` (optional summary), `APP_PASSWORD` (optional, Streamlit) |

Copy `.env.example` or `.streamlit/secrets.toml.example` for templates. Both real files are git-ignored. **Never commit API keys.**

## How it works

```
config -> Tasks -> agent.submit (TinyFish) -> runner (poll, cap, time limit) -> Results
                                                                                  |
                                          analysis (listings, pivot, status grid) <
                                                      |
                                       CLI table / Streamlit tabs / CSV / Claude summary
```

Each agent is sent to one retailer's search page and told to find the exact model, ignore accessories and used items, report the selling price (not the MRP), and **not guess**. TinyFish returns structured data matching the schema in `agent.py`. `runner.py` keeps at most `max_concurrent` runs active, abandons any run that exceeds `per_run_min` (cancelling it on a best-effort basis), and records every outcome as a `Result` with a status: `ok`, `empty`, `timeout`, `failed`, `error` or `not_started`.

## Development

```bash
pip install -e ".[dev]"
pytest
```

The tests use fake clients, so they need no network, API key or credits. CI runs them on Python 3.11 and 3.12 (`.github/workflows/ci.yml`).

## Limitations

- **Accuracy is not guaranteed.** Agents can misread a price or pick the wrong variant. Open the listing link and confirm before buying or quoting a figure.
- **Configurations differ.** Laptop prices in particular vary by CPU/RAM/storage. Check the `configuration` column.
- **A price is a snapshot.** It may depend on location, login, seller, coupons or bank offers.
- **Some models may not be sold in India**, and will show as "not listed".
- **Sites block automation.** Amazon.in and Flipkart in particular may slow, challenge or block agents. If runs stall, lower `--concurrency`, drop the problem site, and cancel stuck runs from the Runs page in the TinyFish dashboard so they stop using credits.
- **Search URLs can change.** Update `SITES` in `config.py` if a retailer's column comes back empty.
- **Untrusted web content.** Agents read arbitrary page text, and a hostile page could try to steer an agent with injected instructions. Treat output as data to verify, and never give the agents access to your accounts or payment details.

## Responsible use

Read [docs/RESPONSIBLE_USE.md](docs/RESPONSIBLE_USE.md). In short: observing public prices for your own comparison is low risk, but sharing pricing plans with competitors, feeding shared repricing tools, or evading a site's bot protection against its terms are not. The stealth profile is a visible option (`--no-stealth`, or the sidebar checkbox) so you can make that choice deliberately.

## License

No license has been chosen yet. Add a `LICENSE` file (for example MIT or Apache-2.0) before publishing if you want others to be able to use the code.

## Disclaimer

Provided as-is, for personal and educational use, without warranty. Prices it reports may be wrong or out of date. Nothing here is legal, financial or purchasing advice. You are responsible for complying with the terms of the sites you access and the laws that apply to you.
