
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin


class ContactIntelligenceAgent:

    def __init__(self):
        self.name = "Contact Intelligence Agent"

    def run(self, website_url):

        if not website_url or not website_url.strip():
            return {
                "success": False,
                "error": "Website URL is required."
            }

        website_url = website_url.strip()

        if not website_url.startswith(("http://", "https://")):
            website_url = "https://" + website_url

        parsed = urlparse(website_url)

        if not parsed.hostname or parsed.scheme not in ("http", "https"):
            return {
                "success": False,
                "error": "Invalid website URL."
            }

        headers = {
            "User-Agent": "TUSDIOContactIntelligence/1.0"
        }

        visited = set()
        discovered_emails = {}
        pages_to_check = [website_url]
        failed_pages = []

        email_pattern = re.compile(
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        )

        while pages_to_check and len(visited) < 5:

            current_url = pages_to_check.pop(0)

            if current_url in visited:
                continue

            visited.add(current_url)

            try:
                response = requests.get(
                    current_url,
                    headers=headers,
                    timeout=15
                )
                response.raise_for_status()

            except requests.exceptions.RequestException:
                failed_pages.append(current_url)
                continue

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            found_emails = email_pattern.findall(
                soup.get_text(" ", strip=True)
            )

            for link in soup.find_all("a", href=True):

                href = link["href"]

                if href.lower().startswith("mailto:"):
                    found_emails.append(
                        href[7:].split("?")[0]
                    )

            for email in found_emails:

                email = email.lower().strip()

                if (
                    "example." in email
                    or email.endswith(".test")
                    or email.endswith(".invalid")
                ):
                    continue

                discovered_emails[email] = current_url

            if len(visited) == 1:

                for link in soup.find_all("a", href=True):

                    href = link["href"]
                    link_text = link.get_text(
                        " ",
                        strip=True
                    ).lower()

                    keywords = [
                        "contact",
                        "about",
                        "support",
                        "reach us"
                    ]

                    if any(
                        keyword in link_text
                        or keyword in href.lower()
                        for keyword in keywords
                    ):

                        next_url = urljoin(
                            current_url,
                            href
                        )

                        next_parsed = urlparse(next_url)

                        if (
                            next_parsed.hostname == parsed.hostname
                            and next_parsed.scheme in ("http", "https")
                            and next_url not in visited
                            and next_url not in pages_to_check
                        ):
                            pages_to_check.append(next_url)

        return {
            "success": True,
            "agent": self.name,
            "website": website_url,
            "emails_found": list(discovered_emails.keys()),
            "email_sources": discovered_emails,
            "total_emails": len(discovered_emails),
            "checked_pages": list(visited),
            "failed_pages": failed_pages
        }
