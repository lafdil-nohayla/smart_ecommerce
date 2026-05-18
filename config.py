SHOPIFY_SITES = [
    {
        "name": "AllBirds",
        "url": "https://www.allbirds.com",
        "api_url": "https://www.allbirds.com/products.json",
        "pays": "USA"
    },
    {
        "name": "Kylie Cosmetics",
        "url": "https://www.kyliecosmetics.com",
        "api_url": "https://www.kyliecosmetics.com/products.json",
        "pays": "USA"
    },
    {
        "name": "Fashion Nova",
        "url": "https://www.fashionnova.com",
        "api_url": "https://www.fashionnova.com/products.json",
        "pays": "USA"
    },
    {
        "name": "Colour Pop",
        "url": "https://colourpop.com",
        "api_url": "https://colourpop.com/products.json",
        "pays": "USA"
    },
    {
        "name": "Cettire",
        "url": "https://www.cettire.com",
        "api_url": "https://www.cettire.com/products.json",
        "pays": "AUS"
    },
    {
        "name": "Negative Underwear",
        "url": "https://www.negativeunderwear.com",
        "api_url": "https://www.negativeunderwear.com/products.json",
        "pays": "USA"
    },
    {
        "name": "Beardbrand",
        "url": "https://www.beardbrand.com",
        "api_url": "https://www.beardbrand.com/products.json",
        "pays": "USA"
    },
    {
        "name": "Taylor Stitch",
        "url": "https://www.taylorstitch.com",
        "api_url": "https://www.taylorstitch.com/products.json",
        "pays": "USA"
    },
]

WOOCOMMERCE_SITES = [
    {
        "name": "WooCommerce Store1",
        "api_url": "https://woocommercedemo.wpsandbox.io/wp-json/wc/v3/products",
        "pays": "Demo",
        "consumer_key": "",
        "consumer_secret": ""
    },
]

MAX_PAGES = 10
PRODUCTS_PER_PAGE = 250
DELAY = 1.5
TIMEOUT = 15
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept": "application/json, text/html",
}
OUTPUT_CSV = "data/products_raw.csv"