"""Streamlit front end. Run with:  streamlit run streamlit_app.py"""

import os
import time

import matplotlib.pyplot as plt
import streamlit as st

from price_tracker import Options, Task, make_client, run_tasks
from price_tracker.ai_summary import summarize
from price_tracker.analysis import (
    add_summary_columns,
    build_df,
    build_pivot,
    results_index,
    retry_candidates,
    sites_in,
    status_grid,
    style_summary,
)
from price_tracker.config import DEFAULT_PRODUCTS, SITES
from price_tracker.models import STATUS_OK
from price_tracker.settings import get_secret

st.set_page_config(page_title="India Price Tracker", page_icon="🛒", layout="wide")


def secret(name):
    return get_secret(name, fallback=lambda n: st.secrets[n])


# ---------------------------------------------------------------- optional password gate
app_pw = secret("APP_PASSWORD")
if app_pw and st.session_state.get("authed") is not True:
    st.title("🛒 India Price Tracker")
    pw = st.text_input("Password", type="password")
    if pw and pw == app_pw:
        st.session_state.authed = True
        st.rerun()
    elif pw:
        st.error("Wrong password.")
    st.stop()

st.session_state.setdefault("results", {})

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Settings")
    api_key = secret("TINYFISH_API_KEY") or st.text_input("TinyFish API key", type="password")
    country = st.text_input("Proxy country (ISO code)", "IN", max_chars=2).strip().upper() or "IN"
    chosen_sites = st.multiselect("Sites", list(SITES), default=list(SITES))
    max_per_site = st.slider("Listings per site", 1, 3, 1)
    max_concurrent = st.slider("Runs at once", 1, 10, 4)
    per_run_min = st.slider("Give up on a run after (min)", 3, 20, 8)
    fast_mode = st.checkbox("Fast mode (cap agent actions)", value=True)
    stealth = st.checkbox(
        "Stealth browser profile", value=True,
        help="Helps get past bot detection, but evading a site's anti-bot measures may breach its terms "
             "of service. Untick to use the standard profile (more sites may block the agent).",
    )
    st.caption("Prices are a snapshot from one browser session. Verify on the retailer's page before "
               "buying or quoting a price. Check each site's terms before automated use.")

opts = Options(
    country=country, max_per_site=max_per_site, max_concurrent=max_concurrent,
    per_run_min=per_run_min, fast_mode=fast_mode, stealth=stealth,
)

# ---------------------------------------------------------------- main
st.title("🛒 India Price Tracker")
st.write("Live prices (₹) from Amazon.in, Flipkart, Croma and Reliance Digital, collected by TinyFish web agents.")

with st.expander("Products to check"):
    products = {}
    cols = st.columns(len(DEFAULT_PRODUCTS))
    for col, (cat, items) in zip(cols, DEFAULT_PRODUCTS.items()):
        text = col.text_area(cat, "\n".join(items), height=170)
        products[cat] = [line.strip() for line in text.splitlines() if line.strip()]

all_tasks = [Task(c, p, s) for c, items in products.items() for p in items for s in chosen_sites]
retry_tasks = retry_candidates(st.session_state.results, all_tasks)

c1, c2, c3 = st.columns([1, 1, 3])
run_all = c1.button("▶️ Run all checks", type="primary", disabled=not all_tasks)
run_retry = c2.button(f"🔁 Retry failed ({len(retry_tasks)})", disabled=not retry_tasks)
c3.caption(f"A full run starts {len(all_tasks)} agent runs and uses TinyFish credits.")

if run_all or run_retry:
    if not api_key:
        st.error("Add your TinyFish API key in the sidebar (or set the TINYFISH_API_KEY secret).")
        st.stop()
    client = make_client(api_key)
    if run_all:
        st.session_state.results = {}
    tasks = all_tasks if run_all else retry_tasks

    bar = st.progress(0.0, text="Starting...")

    def on_progress(done, total, running, waiting):
        bar.progress(min(done / total, 1.0) if total else 1.0,
                     text=f"{done}/{total} done · {running} running · {waiting} waiting")

    run_tasks(client, tasks, st.session_state.results, opts, on_progress=on_progress)
    bar.empty()
    st.session_state.last_run = time.strftime("%d %b %Y, %H:%M")

results = st.session_state.results
if not results:
    st.info("Press **Run all checks** to start.")
    st.stop()

df = build_df(results)
pivot = build_pivot(df, results)
sites = sites_in(results)
if st.session_state.get("last_run"):
    st.caption(f"Data collected: {st.session_state.last_run} (prices change; this is a snapshot)")

tab_cmp, tab_chart, tab_all, tab_status, tab_ai = st.tabs(
    ["Comparison", "Charts", "All listings", "Run status", "Claude summary"])

with tab_cmp:
    if df.empty:
        st.warning("No prices yet. See the Run status tab for reasons.")
    else:
        st.dataframe(style_summary(add_summary_columns(pivot), sites), use_container_width=True)
        st.download_button("⬇️ Download CSV", df.to_csv(index=False), "india_prices.csv", "text/csv")

with tab_chart:
    if df.empty:
        st.write("Nothing to chart yet.")
    else:
        for cat in pivot.index.get_level_values(0).unique():
            sub = pivot.loc[cat].dropna(how="all")
            if sub.empty:
                continue
            fig, ax = plt.subplots(figsize=(9, 0.9 * len(sub) + 2))
            sub.plot.barh(ax=ax, width=0.8)
            ax.set_title(f"{cat}: lowest price per site (₹)")
            ax.set_xlabel("₹")
            ax.invert_yaxis()
            ax.legend(title="Site", loc="lower right")
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

with tab_all:
    if df.empty:
        st.write("No listings yet.")
    else:
        st.dataframe(df.sort_values(["category", "product", "price"]), use_container_width=True,
                     column_config={"url": st.column_config.LinkColumn("url")})

with tab_status:
    st.dataframe(status_grid(results), use_container_width=True)
    st.caption("✅ price found · ➖ site doesn't list it · ⏱️ timed out · ❌ failed · ⏳ not started")
    problems = [(t, r) for t, r in results.items() if r.status != STATUS_OK and r.notes]
    if problems:
        with st.expander("Details / reasons"):
            for t, r in problems:
                st.write(f"**{t.product}** on {t.site}: {r.notes}")

with tab_ai:
    anthropic_key = secret("ANTHROPIC_API_KEY")
    if not anthropic_key:
        st.info("Add an ANTHROPIC_API_KEY secret to enable this tab.")
    elif df.empty:
        st.write("No data to summarize yet.")
    elif st.button("Summarize with Claude"):
        st.markdown(summarize(df, api_key=anthropic_key))
