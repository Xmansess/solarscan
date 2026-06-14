"""Helpers to translate between PostGIS POINT geometry and lat/lon floats."""
from __future__ import annotations

from geoalchemy2 import WKBElement
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Point


def point_from_latlon(lat: float | None, lon: float | None) -> WKBElement | None:
    if lat is None or lon is None:
        return None
    return from_shape(Point(lon, lat), srid=4326)


def latlon_from_point(geo: WKBElement | None) -> tuple[float | None, float | None]:
    if geo is None:
        return (None, None)
    point = to_shape(geo)
    return (point.y, point.x)
