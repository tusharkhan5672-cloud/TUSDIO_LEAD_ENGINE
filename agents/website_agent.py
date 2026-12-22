
from website_audit import audit_website


class WebsiteIntelligenceAgent:

    def __init__(self):
        self.name = "Website Intelligence Agent"

    def run(self, website_url):

        if not website_url or not website_url.strip():
            return {
                "success": False,
                "error": "Website URL is required."
            }

        report = audit_website(website_url)

        if "error" in report:
            return {
                "success": False,
                "error": report["error"]
            }

        return {
            "success": True,
            "agent": self.name,
            "website": report["final_url"],
            "audit_report": report
        }
