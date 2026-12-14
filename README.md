# TinyFish Price Tracker (India)

A Google Colab notebook that uses [TinyFish](https://agent.tinyfish.ai) web agents to look up live prices for 5 phones and 5 laptops on four Indian retail sites (Amazon.in, Flipkart, Croma, Reliance Digital), then compares them side by side in rupees (₹).

It is a **personal price-comparison tool**: it reads publicly displayed prices and shows them to you. It does not set prices, talk to sellers, or feed an automated repricer. Please read the [Responsible use](#responsible-use-and-ethics) section before adapting it for anything beyond personal shopping research.

- **Notebook:** `tinyfish_price_tracker_india.ipynb`
- **Default products:** Samsung Galaxy S26 Ultra, Google Pixel 10a, Samsung Galaxy Z Fold 8 Ultra, iPhone 17, Oppo Find X9 Ultra; Apple MacBook Air, Acer Swift Go 14, Asus Zenbook 14 OLED, Dell XPS 13, Razer Blade 18
- **Output:** a comparison table (cheapest site highlighted), bar charts, a full listing table, and `india_prices.csv`
- **Optional:** a Claude-written summary of the results

---

## Quick start

1. Get a TinyFish API key at <https://agent.tinyfish.ai/api-keys>.
2. Open <https://colab.research.google.com>, choose **File → Upload notebook**, and upload the `.ipynb`.
3. Open the **🔑 Secrets** panel in the left sidebar, add `TINYFISH_API_KEY`, and switch on **Notebook access**.
4. *(Optional)* Add an `ANTHROPIC_API_KEY` secret (from <https://console.anthropic.com>) for the final summary cell. API usage is billed separately from a claude.ai subscription.
5. Run the cells from top to bottom.

> Each full run launches 40 agent runs (10 products x 4 sites) and uses TinyFish credits. Try a single product first by trimming the `PRODUCTS` dictionary.

---

## How it works

| Cell | What it does |
|------|--------------|
| Install | Installs `tinyfish`, `anthropic`, `pandas`, `matplotlib` |
| Keys | Loads API keys from Colab Secrets into environment variables |
| Config | Country (`IN`), the four site search URLs, the product list, concurrency and timeout settings |
| Define tasks | Defines the answer schema, the plain-English instruction for each agent, and the list of 40 checks |
| Run | Starts agents (up to `MAX_CONCURRENT` at a time) and polls until they finish or time out |
| Table | Builds one row per product with a column per site, highlights the cheapest, and lists products a site did not carry |
| Charts | Bar chart per category, full listing table, CSV download |
| Claude (optional) | Sends the collected data to Claude for a written comparison |

**Data flow:** config → tasks → TinyFish agents → results → pandas table → charts/CSV → optional Claude summary.

Each agent is sent to *one* site's search page, told to find the exact model, ignore accessories and used items, report the selling price in rupees (not the struck-through MRP), and **not guess**. If the product isn't listed, the agent returns `found: false` with a reason instead of a price.

### Configuration

| Setting | Meaning |
|---------|---------|
| `COUNTRY` | Proxy country so sites show that country's prices (`"IN"` by default) |
| `SITES` | Site name → search URL template (`{q}` is replaced by the product name) |
| `PRODUCTS` | Categories and product names to check |
| `MAX_PER_SITE` | Max listings (e.g. different storage or configurations) collected per site |
| `MAX_CONCURRENT` | Agents running at once; lower it if your plan limits concurrency or runs stall |
| `TIMEOUT_MIN` | How long the run cell waits before giving up |

---

## Known limitations

- **Accuracy is not guaranteed.** AI agents read web pages and can misread a price, pick the wrong variant, or match a similar-looking model. Always open the listing link and confirm before buying or quoting a figure.
- **Configurations differ.** Laptop prices in particular vary by CPU/RAM/storage. Check the `configuration` column before comparing across sites.
- **A price is a snapshot.** Prices change by the minute and may depend on bank offers, coupons, pincode, login state, or seller. The notebook records what one browser session saw at one moment.
- **Some models may not exist in India.** Several default products may be unreleased or unsold there; they will show as "no listing found".
- **Sites block automation.** Amazon.in and Flipkart in particular may slow, challenge, or block agents. If runs stall: lower `MAX_CONCURRENT`, drop the problem site from `SITES`, and cancel stuck runs from the Runs page in the TinyFish dashboard so they stop using credits.
- **Search URLs can change.** If a site's column is empty, edit its entry in `SITES`.
- **Untrusted web content.** Agents read arbitrary page text, and a hostile page could try to steer an agent with injected instructions. Treat the output as data to verify, and never give the agents access to your accounts or payment details.

---

## Responsible use and ethics

Price information sits close to some serious legal and moral territory. This section explains where a personal comparison tool like this one sits, and where adapting it would change that.

*This is general information, not legal advice. Competition, consumer-protection, and computer-misuse laws vary by country and change over time. If you are building anything commercial, get advice from a qualified lawyer.*

### 1. Price fixing and why it is wrong

Price fixing is when competitors agree, openly or tacitly, to set, raise, stabilize, or avoid undercutting each other's prices instead of competing independently. The moral core is simple: markets work for ordinary people because rivals have to win customers by being cheaper or better. Replacing that rivalry with coordination moves money from buyers to sellers without creating any value, and it falls hardest on people with the fewest alternatives. Cartels are illegal in most jurisdictions for that reason, including under Section 3 of India's Competition Act, 2002, which prohibits agreements (the Act's definition extends to "action in concert") that cause or are likely to cause an appreciable adverse effect on competition.

**Where this notebook sits:** it collects prices that retailers publish to everyone, for one buyer's comparison. It does not exchange information with competitors and does not set any price. In general, observing competitors' public prices is not itself collusion; Indian Competition Commission (CCI) airline cases have held that price parallelism and use of public competitor prices do not establish liability on their own without information exchange or other collusive conduct. (Source below.)

### 2. Algorithmic collusion: the modern version

Regulators now worry that software can do what cartels used to do, with no smoke-filled room:

- **Hub-and-spoke:** many competitors feed their data to, and follow recommendations from, the same pricing tool, so prices align through the shared tool.
- **Tacit learning:** self-learning pricing algorithms can settle on aligned, above-competitive prices without anyone instructing them to.
- **Signalling and monitoring:** fast, automatic price tracking lets a seller punish undercutting within minutes, which can make cheating on an unspoken understanding pointless.

Two real examples of the scrutiny:

- **United States, RealPage:** In November 2025 the U.S. Department of Justice announced a proposed settlement with RealPage, whose rent-pricing software the DOJ alleged used competing landlords' nonpublic, competitively sensitive data to align rental prices. Reported terms include stopping the use of competitors' nonpublic, current data in runtime price recommendations. The settlement involved no admission of wrongdoing, and commentators disagree about whether it went far enough or whether it risks over-regulating legitimate pricing software. The case turned on *use of competitors' nonpublic data and alignment of pricing*, not on the mere use of algorithms. (Check for the current status of the settlement and related state cases.)
- **India, CCI market study:** The Competition Commission of India's 2025 market study on AI and competition flagged algorithmic collusion and AI-enabled price discrimination as risks, and recommended that businesses run self-audits of their AI systems. Legal commentators note that Section 3's focus on "agreement" can be hard to apply when no humans coordinated, which is an active area of debate.

**What this means if you adapt the notebook:**

| Use | Risk level | Notes |
|-----|-----------|-------|
| Personal shopping comparison (this notebook as shipped) | Low | One buyer, public prices, no feedback into any seller's pricing |
| Publishing a consumer comparison | Low to moderate | Be accurate, dated, and clear about methodology; see section 5 |
| A seller tracking rivals' public prices to inform its *own independent* decisions | Moderate | Generally common practice, but keep decisions independent; document your process; use human review |
| Auto-repricing that mirrors or follows competitors' prices | Higher | Especially if several rivals use the same tool or the tool is designed to avoid undercutting |
| Sharing your pricing plans, or receiving rivals' planned prices | **Do not do this** | Exchanging future pricing intentions with competitors is the classic route into a cartel finding |

Basic safeguards for any commercial adaptation: set prices independently; never use or request competitors' non-public data; don't share your pricing intentions with competitors, directly or through a common vendor; keep a human in the loop for pricing decisions; and take legal advice before automating.

### 3. Transparency cuts both ways

Price comparison is usually good for consumers: it exposes gaps, lowers search costs, and pressures sellers to compete. But economists also note that in concentrated markets, very fast, very visible pricing can help rivals sustain unspoken coordination, because everyone can see and answer a price cut instantly. A tool being on the consumer side does not make every use of the data benign. The same data pipeline is ethically different depending on who uses it and what it feeds into.

### 4. Personalized pricing and what "the price" means

Prices shown online may differ by location, device, login history, time, seller, or bank-card offer. Competition authorities, including the CCI, have raised price discrimination as a concern in AI-driven markets. For this notebook that means:

- The proxy country and browser session influence what the agents see. Your own price on your own device may differ.
- A single result is not "the" price. Treat it as an indicator and confirm at checkout.
- If you publish results, say how and when the data was collected.

### 5. Honest comparisons and consumer harm

If you publish or share comparisons (a blog, a group chat deal alert, a newsletter):

- Compare like with like (same model, storage, condition, seller type) and show the configuration.
- Include the date and time, and note that prices change.
- Don't cherry-pick a stale or one-off price to mislead. Misleading price claims can raise consumer-protection issues, and they can unfairly hurt a retailer.
- Don't present AI-extracted numbers as verified fact without checking them.

### 6. Scraping, terms of service, and bot detection

This is the part of the notebook that deserves the most honest scrutiny.

- **Terms of service:** Most large retail sites restrict automated access in their terms. Using an agent to browse them may breach those terms even when the data is public, and sites may block or suspend access. Read each site's terms and `robots.txt` before using this regularly.
- **Stealth mode and proxies:** The notebook runs agents with TinyFish's **stealth browser profile** through an **Indian proxy**. Those features exist to get past bot detection and to see local prices. Deliberately evading a site's anti-bot measures is ethically contestable and, depending on jurisdiction and circumstances, may carry legal risk. If you are uncomfortable with that, switch the profile to `BrowserProfile.LITE`, accept that some sites will block the agent, and prefer sources that explicitly allow access.
- **Better options where they exist:** official product feeds, affiliate/partner APIs, or price-comparison services with licensed data are the more clearly legitimate route for anything commercial.
- **Be a light visitor:** 40 runs is modest, but don't schedule this to run constantly, don't hammer a single site, and don't use it to scrape at scale. Respect rate limits.
- **No accounts, no personal data:** don't log in, don't scrape reviews or seller personal details, and don't collect anything about individuals.

### 7. Quick checklist before you share or commercialize anything

- [ ] I verified the prices I'm quoting against the live listing.
- [ ] I labelled the date, location setting, and product configuration.
- [ ] I read the target sites' terms and understand the risk of automated access.
- [ ] No competitor's non-public information is involved, and I'm not sharing my own pricing plans with competitors.
- [ ] If prices feed any automated decision, a human reviews it and I took legal advice.
- [ ] My API keys are in Colab Secrets, not pasted into the notebook.

---

## Further reading

- U.S. Department of Justice, Antitrust Division: press release on the proposed RealPage settlement, 24 November 2025 (justice.gov)
- NPR: "New limits for rent algorithm that prosecutors say let landlords drive up prices" (<https://www.npr.org/2025/11/25/g-s1-99331/realpage-rent-algorithm-limits-settlement>)
- Wolters Kluwer Competition Law Blog: "Smart Pricing or Secret Cartel? How Competition Law Draws the Line on Algorithms" (<https://legalblogs.wolterskluwer.com/competition-blog/smart-pricing-or-secret-cartel-how-competition-law-draws-the-line-on-algorithms/>)
- Competition Commission of India: *Market Study on Artificial Intelligence and Competition* (2025), and commentary such as "Addressing Algorithmic Collusion in Indian Competition Law" (<https://cbcl.nliu.ac.in/competition-law/addressing-algorithmic-collusion-in-indian-competition-law/>)

## Disclaimer

This notebook and README are provided as-is, for personal and educational use, without warranty. Prices it reports may be wrong or out of date. Nothing here is legal, financial, or purchasing advice. You are responsible for complying with the terms of the sites you access and with the laws that apply to you.
