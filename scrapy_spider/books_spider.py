"""
scrapy_spider/books_spider.py
------------------------------
Spider Scrapy : scraping structuré de books.toscrape.com
Scrapy gère automatiquement : file de requêtes, retry, robots.txt
"""

import scrapy

RATING_MAP = {
    "One": 1.0, "Two": 2.0, "Three": 3.0,
    "Four": 4.0, "Five": 5.0
}


class BooksSpider(scrapy.Spider):
    name = "books"
    start_urls = ["https://books.toscrape.com/catalogue/page-1.html"]
    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "ROBOTSTXT_OBEY": True,
        "LOG_LEVEL": "WARNING",
    }

    def parse(self, response):
        # Extraire tous les livres de la page
        for article in response.css("article.product_pod"):
            nom = article.css("h3 a::attr(title)").get(default="")
            prix_str = article.css("p.price_color::text").get(default="0")
            prix_str = prix_str.replace("Â£", "").replace("£", "").strip()
            try:
                prix = float(prix_str)
            except:
                prix = None

            rating_class = article.css("p.star-rating::attr(class)").get(default="")
            rating = None
            for word in rating_class.split():
                if word in RATING_MAP:
                    rating = RATING_MAP[word]
                    break

            disponible = "in stock" in article.css("p.availability::text").get(default="").lower()
            url = "https://books.toscrape.com/catalogue/" + article.css("h3 a::attr(href)").get(default="")

            yield {
                "nom":         nom,
                "categorie":   "Books",
                "marque":      "",
                "prix":        prix,
                "prix_promo":  None,
                "remise":      None,
                "devise":      "GBP",
                "rating":      rating,
                "nb_reviews":  None,
                "stock":       None,
                "disponible":  disponible,
                "description": "",
                "tags":        "",
                "shop":        "Books To Scrape (Scrapy)",
                "pays":        "UK",
                "plateforme":  "Scrapy",
                "url_produit": url,
            }

        # Suivre la page suivante automatiquement
        next_page = response.css("li.next a::attr(href)").get()
        if next_page:
            next_url = "https://books.toscrape.com/catalogue/" + next_page
            yield response.follow(next_url, self.parse)