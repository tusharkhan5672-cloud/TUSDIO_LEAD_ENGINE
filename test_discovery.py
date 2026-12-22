
from agents.osm_provider import OpenStreetMapProvider

provider = OpenStreetMapProvider()

results = provider.search_businesses(
    niche="restaurants",
    city="Gurugram",
    country="India",
    limit=10
)

print("\nBusinesses found:", len(results))

for business in results:
    print("\n", business)
