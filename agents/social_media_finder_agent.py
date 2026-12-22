
import os
import re
import requests
from dotenv import load_dotenv
from urllib.parse import urlparse, parse_qs, unquote

load_dotenv()


class SocialMediaFinderAgent:
    def __init__(self):
        self.api_key = os.getenv("SERPER_API_KEY")
        self.api_url = "https://google.serper.dev/search"

    def find_profiles(self, business_name, city=""):
        if not self.api_key:
            return {"success": False, "error": "SERPER_API_KEY not found in .env"}

        if not business_name or not business_name.strip():
            return {"success": False, "error": "Business name is required."}

        business_name = business_name.strip()
        business_slug = re.sub(r"[^a-z0-9]", "", business_name.lower())

        searches = {
            "instagram": [
                f'site:instagram.com "{business_name}"',
                f'site:instagram.com {business_slug} {city}'
            ],
            "linkedin": [
                f'site:linkedin.com/company "{business_name}"',
                f'site:linkedin.com/company {business_name} {city}'
            ],
            "facebook": [
                f'site:facebook.com "{business_name}"',
                f'site:facebook.com {business_slug} {city}'
            ],
            "youtube": [
                f'site:youtube.com/@ "{business_name}"',
                f'site:youtube.com/channel "{business_name}"'
            ]
        }

        profiles = {}

        allowed_domains = {
            "instagram": ["instagram.com"],
            "linkedin": ["linkedin.com"],
            "facebook": ["facebook.com"],
            "youtube": ["youtube.com"]
        }

        blocked_paths = {
            "instagram": ("p/", "reel/", "reels/", "stories/", "explore/"),
            "facebook": ("posts/", "watch/", "reel/", "photo/", "groups/", "share/"),
            "linkedin": ("feed/", "posts/", "pulse/"),
            "youtube": ("watch", "shorts/", "playlist", "results")
        }

        try:
            for platform, queries in searches.items():
                clean_results = []
                seen_urls = set()

                for query in queries:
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

                    for item in results:
                        url = item.get("link", "")
                        parsed = urlparse(url)

                        if parsed.netloc.lower().endswith("google.com"):
                            url = parse_qs(parsed.query).get("url", [""])[0]

                        if not url:
                            continue

                        url = unquote(url)
                        parsed = urlparse(url)
                        domain = parsed.netloc.lower().replace("www.", "")
                        path = parsed.path.lower().strip("/")

                        if not any(
                            domain == allowed or domain.endswith("." + allowed)
                            for allowed in allowed_domains[platform]
                        ):
                            continue

                        if platform == "linkedin":
                            if not path.startswith("company/"):
                                continue

                        elif platform == "youtube":
                            if not (
                                path.startswith("@")
                                or path.startswith("channel/")
                                or path.startswith("c/")
                                or path.startswith("user/")
                            ):
                                continue

                        elif platform == "instagram":
                            if not path or path.startswith(blocked_paths[platform]):
                                continue
                            if "/" in path:
                                continue

                        elif platform == "facebook":
                            if not path or path.startswith(blocked_paths[platform]):
                                continue
                            if "/" in path:
                                continue

                        if url in seen_urls:
                            continue

                        title = item.get("title", "")
                        snippet = item.get("snippet", "")
                        profile_text = (title + " " + snippet).lower()

                        business_words = [
                            word.lower() for word in business_name.split()
                            if len(word) > 2
                        ]

                        matches = sum(
                            word in profile_text for word in business_words
                        )

                        if matches == 0:
                            continue

                        seen_urls.add(url)

                        url_text = re.sub(r"[^a-z0-9]", "", path)
                        confidence = 20

                        if business_slug and business_slug in url_text:
                            confidence += 50

                        if business_name.lower() in title.lower():
                            confidence += 20

                        if any(term in profile_text for term in [
                            "official", "followers", "proudly", "company"
                        ]):
                            confidence += 10

                        confidence = min(confidence, 100)

                        clean_results.append({
                            "title": title,
                            "url": url,
                            "snippet": snippet,
                            "confidence_score": confidence,
                            "verification": (
                                "Potential official profile"
                                if confidence >= 70
                                else "Needs manual verification"
                            )
                        })

                clean_results.sort(
                    key=lambda result: result["confidence_score"],
                    reverse=True
                )

                profiles[platform] = clean_results

            return {
                "success": True,
                "business": business_name,
                "city": city,
                "profiles": profiles
            }

        except requests.RequestException as error:
            return {"success": False, "error": str(error)}
