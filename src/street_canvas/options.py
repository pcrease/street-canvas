"""Choices shared by the command line and the library."""

from enum import StrEnum


class NetworkType(StrEnum):
    """Which streets to include, using OSMnx's network type names."""

    ALL = "all"
    ALL_PUBLIC = "all_public"
    BIKE = "bike"
    DRIVE = "drive"
    DRIVE_SERVICE = "drive_service"
    WALK = "walk"


class Background(StrEnum):
    """How to clear the area around the map."""

    REMBG = "rembg"
    BOUNDARY = "boundary"
    KEEP = "keep"


class PageSize(StrEnum):
    """ISO 216 paper sizes."""

    A0 = "A0"
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"
    A4 = "A4"

    @property
    def millimetres(self) -> tuple[int, int]:
        """The (short, long) sides in millimetres."""
        return {
            PageSize.A0: (841, 1189),
            PageSize.A1: (594, 841),
            PageSize.A2: (420, 594),
            PageSize.A3: (297, 420),
            PageSize.A4: (210, 297),
        }[self]
