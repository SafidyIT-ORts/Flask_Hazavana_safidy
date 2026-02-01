import requests
from bs4 import BeautifulSoup

class PriceScraper:
    def __init__(self, url):
        self.url = url
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    def fetch_page(self):
        """Récupère le contenu HTML de la page."""
        try:
            response = requests.get(self.url, headers=self.headers)
            response.raise_for_status() # Vérifie si la requête a réussi (code 200)
            return response.text
        except Exception as e:
            print(f"Erreur lors de la récupération : {e}")
            return None

    def extract_data(self, html):
        """Extrait le nom et le prix du produit."""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Exemple avec des sélecteurs fictifs (à adapter selon le site)
        # .strip() sert à nettoyer les espaces dont on a parlé dans le quiz !
        try:
            name = soup.find("h1").text.strip()
            price_text = soup.select_one(".price").text.strip()
            return {"name": name, "price": price_text}
        except AttributeError:
            return "Données introuvables sur la page."

# --- TEST DU SCRIPT ---
# On utilise un site de test fait pour le scraping
target_url = "https://www.scrapethissite.com/pages/simple/" 
scraper = PriceScraper(target_url)
html_content = scraper.fetch_page()

if html_content:
    resultat = scraper.extract_data(html_content)
    print(f"Résultat du scraping : {resultat}")