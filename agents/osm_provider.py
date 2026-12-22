
import geopandas as gpd
from pathlib import Path


class OpenStreetMapProvider:
    """Local business discovery using an OpenStreetMap GeoPackage."""

    def __init__(self, database_path=None):
        self.database_path = (
            Path(database_path)
            if database_path
            else Path(__file__).resolve().parent.parent
            / "data"
            / "northern-zone.gpkg"
        )

        if not self.database_path.exists():
            raise FileNotFoundError(
                f"OpenStreetMap dataset not found: {self.database_path}"
            )

        self.data = gpd.read_file(
            self.database_path,
            layer="gis_osm_pois_free"
        )

        self.data = self.data.to_crs("EPSG:32643")

        self.places = gpd.read_file(
            self.database_path,
            layer="gis_osm_places_free"
        )

    def search_businesses(
        self,
        niche,
        country="",
        city="",
        limit=20
    ):
        if not niche or not niche.strip():
            return []

        if not isinstance(limit, int) or not 1 <= limit <= 100:
            return []

        location = city.strip() if city else country.strip()

        if not location:
            return []

        matching_places = self.places[
            self.places["name"].str.contains(
                location,
                case=False,
                na=False,
                regex=False
            )
        ]

        if matching_places.empty:
            return []

        place = matching_places.iloc[0].geometry

        if place.geom_type not in ("Point", "Polygon", "MultiPolygon"):
            return []

        if place.geom_type == "Point":
            center = gpd.GeoSeries(
                [place],
                crs=self.places.crs
            ).to_crs("EPSG:32643").iloc[0]
        else:
            center = gpd.GeoSeries(
                [place],
                crs=self.places.crs
            ).to_crs("EPSG:32643").iloc[0].centroid

        nearby = self.data[
            self.data.geometry.distance(center) <= 10000
        ].copy()

        search_term = niche.strip().lower()

        nearby = nearby[
            nearby["fclass"].str.contains(
                search_term,
                case=False,
                na=False,
                regex=False
            )
        ]

        nearby = nearby[nearby["name"].notna()]

        results = []

        for _, item in nearby.head(limit).iterrows():
            point = gpd.GeoSeries(
                [item.geometry],
                crs="EPSG:32643"
            ).to_crs("EPSG:4326").iloc[0]

            results.append({
                "name": item["name"],
                "category": item["fclass"],
                "website": "",
                "phone": "",
                "address": "",
                "latitude": point.y,
                "longitude": point.x,
                "source": "OpenStreetMap GeoPackage"
            })

        return results
