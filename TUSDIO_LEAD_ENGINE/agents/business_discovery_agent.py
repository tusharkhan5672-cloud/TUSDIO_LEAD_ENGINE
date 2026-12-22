
class BusinessDiscoveryAgent:
    """
    Discovers businesses through approved external data providers.
    Supports global, location and niche-based searches.
    """

    def __init__(self, provider=None):
        self.name = "Business Discovery Agent"
        self.provider = provider

    def run(self, niche, country="", city="", limit=20):

        if not niche or not niche.strip():
            return {
                "success": False,
                "error": "Please provide a business niche."
            }

        if not isinstance(limit, int) or limit < 1 or limit > 100:
            return {
                "success": False,
                "error": "Limit must be between 1 and 100."
            }

        if self.provider is None:
            return {
                "success": False,
                "error": (
                    "No discovery provider connected yet. "
                    "Connect a search API before discovering businesses."
                )
            }

        try:
            businesses = self.provider.search_businesses(
                niche=niche.strip(),
                country=country.strip(),
                city=city.strip(),
                limit=limit
            )

            return {
                "success": True,
                "agent": self.name,
                "total_found": len(businesses),
                "businesses": businesses
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }
