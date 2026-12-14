"""Static configuration: retailer search pages and the default product list."""

# Site name -> search URL template. ``{q}`` is replaced by the URL-encoded product name.
SITES: dict[str, str] = {
    "Amazon.in": "https://www.amazon.in/s?k={q}",
    "Flipkart": "https://www.flipkart.com/search?q={q}",
    "Croma": "https://www.croma.com/searchB?q={q}%3Arelevance&text={q}",
    "Reliance Digital": "https://www.reliancedigital.in/search?q={q}",
}

DEFAULT_PRODUCTS: dict[str, list[str]] = {
    "Phones": [
        "Samsung Galaxy S26 Ultra",
        "Google Pixel 10a",
        "Samsung Galaxy Z Fold 8 Ultra",
        "iPhone 17",
        "Oppo Find X9 Ultra",
    ],
    "Laptops": [
        "Apple MacBook Air",
        "Acer Swift Go 14",
        "Asus Zenbook 14 OLED",
        "Dell XPS 13",
        "Razer Blade 18",
    ],
}
