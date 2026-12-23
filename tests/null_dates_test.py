"""Tests for the normalisation of placeholder dates (Issue #64)"""

import json
import re
from datetime import date, datetime, timedelta, timezone

import pytest
import responses

import swissparlpy as spp
from swissparlpy import errors
from swissparlpy.backends.gever import GeverBackend
from swissparlpy.backends.null_dates import DEFAULT_NULL_DATES, NullDates
from swissparlpy.backends.odata import ODataBackend

ODATA_URL = "https://ws.parlament.ch/odata.svc"
CITY_MANDAT_URL = "https://www.gemeinderat-zuerich.ch/api/behoerdenmandat"
SD_NS = "http://www.cmiag.ch/cdws/searchDetailResponse"

PLACEHOLDER_MIN = datetime(1753, 1, 1, tzinfo=timezone.utc)


def add_member_council(metadata, **values):
    # pyodata requests every column that is missing in the response
    entity = re.search(
        r'<EntityType Name="MemberCouncil".*?</EntityType>', metadata, re.DOTALL
    ).group()
    columns = re.findall(r'<Property Name="(\w+)"', entity)
    record = {**dict.fromkeys(columns), "ID": 1, "Language": "DE", **values}
    responses.add(
        responses.GET,
        f"{ODATA_URL}/$metadata",
        body=metadata,
        content_type="text/xml",
    )
    responses.add(
        responses.GET,
        f"{ODATA_URL}/MemberCouncil",
        body=json.dumps({"d": {"results": [record], "__count": "1"}}),
    )


def add_mandat(end, extra=""):
    responses.add(responses.GET, f"{CITY_MANDAT_URL}/schema", status=404)
    responses.add(
        responses.GET,
        f"{CITY_MANDAT_URL}/searchdetails",
        body=(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<SearchDetailResponse q="seq &gt; 0" l="de-CH" s="1" m="500" '
            f'numHits="1" indexName="Behoerdenmandat" xmlns="{SD_NS}" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<Hit Guid="1" SEQ="1"><Behoerdenmandat OBJ_GUID="1" SEQ="1" '
            'xmlns="http://www.cmiag.ch/cdws/Behoerdenmandat">'
            '<Dauer><Start xsi:nil="false">2022-05-04T00:00:00</Start>'
            f'<End xsi:nil="false">{end}</End></Dauer>{extra}'
            "</Behoerdenmandat></Hit></SearchDetailResponse>"
        ),
        content_type="text/xml",
    )


class TestNullDates:
    @pytest.mark.parametrize(
        "value",
        [
            datetime(1, 1, 1),
            datetime(1753, 1, 1),
            PLACEHOLDER_MIN,
            datetime(2900, 1, 1),
            datetime(2999, 12, 31),
            datetime(9999, 12, 31),
            datetime(9999, 12, 31, 23, 59, 59, 997000),
            datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone(timedelta(hours=-1))),
        ],
    )
    def test_placeholder(self, value):
        assert NullDates(DEFAULT_NULL_DATES).normalize(value) is None

    @pytest.mark.parametrize(
        "value",
        [
            datetime(1753, 1, 2),
            datetime(2899, 12, 31, 23, 59, 59),
            datetime(2024, 2, 29, tzinfo=timezone.utc),
            "9999-12-31",
            9999,
            False,
            None,
        ],
    )
    def test_other_value(self, value):
        assert NullDates(DEFAULT_NULL_DATES).normalize(value) is value

    def test_single_threshold(self):
        # an unquoted date in a YAML file is a date object already
        null_dates = NullDates({"max": date(2100, 1, 1)})
        assert null_dates.normalize(datetime(2100, 1, 1)) is None
        assert null_dates.normalize(datetime(1753, 1, 1)) == datetime(1753, 1, 1)


class TestODataNullDates:
    @responses.activate
    def test_null_is_none(self, metadata):
        # pyodata replaces a null by 1753-01-01
        add_member_council(
            metadata, DateLeaving=None, DateJoining="/Date(1701648000000)/"
        )
        data = spp.get_data("MemberCouncil")

        joining = datetime(2023, 12, 4, tzinfo=timezone.utc)
        assert data[0]["DateLeaving"] is None
        assert data[0]["DateJoining"] == joining
        assert data[:1][0]["DateLeaving"] is None
        assert list(data)[0]["DateLeaving"] is None
        assert data.to_dataframe()["DateLeaving"].isna().all()

    @responses.activate
    def test_open_end_is_none(self, metadata):
        # 9999-12-27, a value of MemberCommitteeHistory
        add_member_council(metadata, DateLeaving="/Date(253401868800000)/")
        assert spp.get_glimpse("MemberCouncil")[0]["DateLeaving"] is None

    @responses.activate
    def test_opt_out(self, metadata):
        add_member_council(metadata, DateLeaving=None)

        data = spp.get_data("MemberCouncil", normalize_null_dates=False)
        assert data[0]["DateLeaving"] == PLACEHOLDER_MIN
        data = spp.get_glimpse("MemberCouncil", normalize_null_dates=False)
        assert data[0]["DateLeaving"] == PLACEHOLDER_MIN
        backend = ODataBackend(normalize_null_dates=False)
        data = spp.SwissParlClient(backend=backend).get_data("MemberCouncil")
        assert data[0]["DateLeaving"] == PLACEHOLDER_MIN


class TestGeverNullDates:
    @responses.activate
    @pytest.mark.parametrize("end", ["9999-12-31T23:59:59", "9999-12-31 00:00:00"])
    def test_open_end_is_none(self, end):
        add_mandat(end)
        rec = spp.get_data("behoerdenmandat", backend="gever_city_zurich")[0]
        assert rec["dauer"]["end"] is None
        assert rec["dauer"]["start"] == datetime(2022, 5, 4)

    @responses.activate
    def test_opt_out(self):
        add_mandat("9999-12-31T23:59:59")
        data = spp.get_data(
            "behoerdenmandat", backend="gever_city_zurich", normalize_null_dates=False
        )
        assert data[0]["dauer"]["end"] == datetime(9999, 12, 31, 23, 59, 59)

    @responses.activate
    def test_id_with_8_digits_is_kept(self):
        add_mandat("9999-12-31", extra="<Nummer>45670101</Nummer>")
        rec = spp.get_data("behoerdenmandat", backend="gever_city_zurich")[0]
        assert rec["nummer"] == datetime(4567, 1, 1)

    @responses.activate
    @pytest.mark.parametrize(
        "config, expected",
        [
            ({}, None),
            ({"null_dates": {"max": "2900-01-01"}}, None),
            ({"null_dates": None}, datetime(9999, 12, 31)),
            ({"null_dates": {"min": "1753-01-01"}}, datetime(9999, 12, 31)),
        ],
    )
    def test_custom_instance(self, config, expected):
        add_mandat("9999-12-31")
        instance = {
            "api_base": "https://www.gemeinderat-zuerich.ch",
            "indexes": {"behoerdenmandat": {"path": "/api/behoerdenmandat"}},
            **config,
        }
        backend = GeverBackend(instance="custom", config={"custom": instance})
        assert backend.get_data("behoerdenmandat")[0]["dauer"]["end"] == expected


def test_backend_object_has_its_own_setting():
    with pytest.raises(errors.SwissParlError, match="constructor of the backend"):
        spp.SwissParlClient(backend=GeverBackend(), normalize_null_dates=False)
