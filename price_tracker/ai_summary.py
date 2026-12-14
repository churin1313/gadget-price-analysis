"""Optional: ask Claude to write a short comparison of the collected prices."""

from __future__ import annotations

import pandas as pd

DEFAULT_MODEL = "claude-sonnet-5-5"

PROMPT = (
    "Here are live Indian prices (INR) scraped just now from Amazon.in, Flipkart, Croma and "
    "Reliance Digital. Compare the phones with each other and the laptops with each other: "
    "cheapest, best value, which site is usually cheapest, large gaps between sites, and anything "
    "suspicious (a price far below the others, mismatched models or configurations). Be concise.\n\n"
)


def summarize(df: pd.DataFrame, api_key: str | None = None, model: str = DEFAULT_MODEL,
              max_tokens: int = 1200) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    message = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": PROMPT + df.to_csv(index=False)}],
    )
    return message.content[0].text
