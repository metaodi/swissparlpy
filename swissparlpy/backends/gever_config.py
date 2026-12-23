"""Instance configuration for the Gever backend

The configuration describes the two known Gever (Geschaeftsverwaltungssystem)
instances of the canton and the city of Zurich. It is the swissparlpy
counterpart of the ``config.yml`` of goifer (https://github.com/metaodi/goifer).

Table (index) names are lowercase, the paths of the API are kept as-is.

``null_dates`` are the dates an instance uses as placeholder for "no date": a
date at or before ``min``, or at or after ``max`` is returned as ``None``.
"""

from typing import Any

from .null_dates import DEFAULT_NULL_DATES

# Namespaces used by the CMI CDWS API for search and schema responses
DEFAULT_NAMESPACES = {
    "sd": "http://www.cmiag.ch/cdws/searchDetailResponse",
    "xsd": "http://www.w3.org/2001/XMLSchema",
}

INSTANCES: dict[str, dict[str, Any]] = {
    "canton_zurich": {
        "api_base": "https://parlzhcdws.cmicloud.ch",
        "null_dates": DEFAULT_NULL_DATES,
        "files_api": {"path": "/cdws/Files"},
        "indexes": {
            "behoerden": {"section": "parlzh2", "path": "/cdws/Index/BEHOERDEN"},
            "sitzungendetail": {
                "section": "parlzh3",
                "path": "/cdws/Index/SITZUNGENDETAIL",
            },
            "geschaeft": {"section": "parlzh5", "path": "/cdws/Index/GESCHAEFT"},
            "mitglieder": {"section": "parlzh2", "path": "/cdws/Index/MITGLIEDER"},
            "parteien": {"section": "parlzh2", "path": "/cdws/Index/PARTEIEN"},
            "wahlkreise": {"section": "parlzh2", "path": "/cdws/Index/WAHLKREISE"},
            "direktion": {
                "section": "parlzh5",
                "path": "/cdws/Index/GESCHAEFT_DIREKTION",
            },
            "geschaeftsart": {
                "section": "parlzh5",
                "path": "/cdws/Index/GESCHAEFT_GESCHAEFTSART",
            },
            "gremiumtyp": {"section": "parlzh3", "path": "/cdws/Index/GREMIUMTYP"},
            "krversand": {"section": "parlzh1", "path": "/cdws/Index/KRVERSAND"},
            "ablaufschritte": {
                "section": "parlzh5",
                "path": "/cdws/Index/ABLAUFSCHRITTE",
            },
        },
    },
    "city_zurich": {
        "api_base": "https://www.gemeinderat-zuerich.ch",
        "null_dates": DEFAULT_NULL_DATES,
        "files_api": {"path": "/api/files"},
        "indexes": {
            "ablaufschritt": {"path": "/api/ablaufschritt"},
            "abstimmung": {"path": "/api/abstimmung"},
            "behoerdenmandat": {"path": "/api/behoerdenmandat"},
            "departement": {"path": "/api/departement"},
            "dokument": {"path": "/api/dokument"},
            "geschaeft": {"path": "/api/geschaeft"},
            "geschaeftsart": {"path": "/api/geschaeftsart"},
            # the endpoint /api/geschlecht is currently unavailable (404)
            "gremiumdetail": {"path": "/api/gremiumdetail"},
            "gremiumstyp": {"path": "/api/gremiumstyp"},
            "gremiumsuebersicht": {"path": "/api/gremiumsuebersicht"},
            "kontakt": {"path": "/api/kontakt"},
            "partei": {"path": "/api/partei"},
            "pendentbei": {"path": "/api/pendentbei"},
            "ratspost": {"path": "/api/ratspost"},
            "referendum": {"path": "/api/referendum"},
            "sitzung": {"path": "/api/sitzung"},
            "wahlkreis": {"path": "/api/wahlkreis"},
            "wohnkreis": {"path": "/api/wohnkreis"},
            "wortmeldung": {"path": "/api/wortmeldung"},
        },
    },
}
