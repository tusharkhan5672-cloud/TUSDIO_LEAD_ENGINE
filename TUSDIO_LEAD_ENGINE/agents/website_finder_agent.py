import os
import re
import requests
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()


class WebsiteFinderAgent:
    BLOCKED_DOMAINS = {
        "instagram.com", "facebook.com", "linkedin.com",
        "youtube.com", "twitter.com", "x.com", "wikipedia.org",
        "tripadvisor.com", "justdial.com", "sulekha.com",
        "indiamart.com", "pissedconsumer.com", "yelp.com",
        "yellowpages.com", "glassdoor.com"
    }

    def __init__(self):
        self.api_key = os.getenv("SERPER_API_KEY")
        self.api_url = "https://google.serper.dev/search"

    def find_website(self, business_name, city=""):
        if not self.api_key:
            return {"success": False, "error": "SERPER_API_KEY not found in .env"}

        if not business_name or not business_name.strip():
            return {"success": False, "error": "Business name is required."}

        query = f'"{business_name}" official website {city}'.strip()

        try:
            response = requests.post(
                self.api_url,
                headers={
                    "X-API-KEY": self.api_key,
                    "Content-Type": "application/json"
                },
                json={"q": query, "num": 10},
                timeout=20
            )
            response.raise_for_status()

            results = response.json().get("organic", [])

            homepage_response = requests.post(
                self.api_url,
                headers={
                    "X-API-KEY": self.api_key,
                    "Content-Type": "application/json"
                },
                json={"q": f'{business_name} {city} homepage', "num": 10},
                timeout=20
            )
            homepage_response.raise_for_status()
            results += homepage_response.json().get("organic", [])

            candidates = []

            for item in results:
                link = item.get("link", "")
                parsed = urlparse(link)

                domain = parsed.netloc.lower().replace("www.", "")
                business_words = re.findall(r"[a-z0-9]+", business_name.lower())
                if not domain or any(
                    domain == blocked or domain.endswith("." + blocked)
                    for blocked in self.BLOCKED_DOMAINS
                ) or not any(
                    len(word) > 2 and word in domain for word in business_words
                ):
                    continue

                homepage = f"{parsed.scheme}://{parsed.netloc}/"

                try:
                    check = requests.get(
                        homepage,
                        timeout=10,
                        headers={"User-Agent": "Mozilla/5.0"}
                    )
                    if check.status_code >= 400:
                        continue
                except requests.RequestException:
                    continue

                title = item.get("title", "")
                snippet = item.get("snippet", "")

                score = 0
                business_words = re.findall(
                    r"[a-z0-9]+", business_name.lower()
                )
                searchable_text = f"{domain} {title} {snippet}".lower()

                for word in business_words:
                    if len(word) > 2 and word in searchable_text:
                        score += 2

                if parsed.path in ("", "/"):
                    score += 3
                elif any(x in parsed.path.lower() for x in ["privacy", "terms", "policy", "contact"]):
                    score -= 5

                if "official" in title.lower() or "official" in snippet.lower():
                    score += 2

                candidates.append({
                    "title": title,
                    "website": homepage,
                    "source_url": link,
                    "snippet": snippet,
                    "score": score
                })

            candidates.sort(key=lambda item: item["score"], reverse=True)

            unique = []
            seen_domains = set()

            for item in candidates:
                domain = urlparse(item["website"]).netloc.lower()
                if domain not in seen_domains:
                    seen_domains.add(domain)
                    unique.append(item)

            return {
                "success": True,
                "business": business_name,
                "city": city,
                "total_found": len(unique),
                "results": unique[:5]
            }

        except requests.RequestException as error:
            return {"success": False, "error": str(error)}
