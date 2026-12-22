import os
import requests
from dotenv import load_dotenv

load_dotenv()


class WebsiteFinderAgent:
    def __init__(self):
        self.api_key = os.getenv("SERPER_API_KEY")
        self.api_url = "https://google.serper.dev/search"

    def find_website(self, business_name, city=""):
        if not self.api_key:
            return {
                "success": False,
                "error": "SERPER_API_KEY not found in .env"
            }

        query = f"{business_name} official website {city}".strip()

        try:
            response = requests.post(
                self.api_url,
                headers={
                    "X-API-KEY": self.api_key,
                    "Content-Type": "application/json"
                },
                json={"q": query, "num": 5},
                timeout=15
            )

            response.raise_for_status()
            results = response.json().get("organic", [])

            return {
                "success": True,
                "business": business_name,
                "results": [
                    {
                        "title": item.get("title", ""),
                        "link": item.get("link", ""),
                        "snippet": item.get("snippet", "")
                    }
                    for item in results
                ]
            }

        except requests.RequestException as error:
            return {
                "success": False,
                "error": str(error)
            }