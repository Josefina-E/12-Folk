"""Public GET /api/persons/<personal_id> behavior, independent of internals."""

from unittest.mock import Mock
from urllib.parse import quote

import pytest

from app.database import db
from app.models.address import Address
from app.models.person import Person


AKSTOVAN = "DEV/GOV/AKSTOVAN/API"
TAKS = "DEV/GOV/TAKS/API"
KNOWN_ID = "010100-002"
MISSING_FIELDS_ID = "020200-003"
UNKNOWN_ID = "020100-004"

AKSTOVAN_KEYS = {
    "first_name", "middle_name", "last_name", "date_of_birth", "place_of_birth"
}
TAKS_KEYS = {"first_name", "middle_name", "last_name", "address"}
ADDRESS = {
    "country": "Faroe Islands",
    "town": "Thorshavn",
    "street": "Example Street",
    "house_number": "12A",
    "postal_code": "010",
    "municipality": "Thorshavn",
}
EXPECTED_AKSTOVAN = {
    "first_name": "Anna",
    "middle_name": "Maria",
    "last_name": "Olsen",
    "date_of_birth": "01.01.2000",
    "place_of_birth": "Thorshavn",
}
EXPECTED_TAKS = {
    "first_name": "Anna",
    "middle_name": "Maria",
    "last_name": "Olsen",
    "address": ADDRESS,
}


def _get(lookup_client, personal_id=KNOWN_ID, *, identity=AKSTOVAN, remote=None,
         query_string=None, extra_headers=None):
    headers = dict(extra_headers or {})
    if identity is not None:
        headers["X-Road-Client"] = identity
    kwargs = {"headers": headers}
    if remote is not None:
        kwargs["environ_overrides"] = {"REMOTE_ADDR": remote}
    if query_string is not None:
        kwargs["query_string"] = query_string
    return lookup_client.get(
        "/api/persons/" + quote(personal_id, safe=""), **kwargs
    )


def _assert_json(response, status, payload):
    assert response.status_code == status
    assert response.is_json
    assert response.get_json() == payload


def _forbid_lookup(monkeypatch):
    lookup = Mock(side_effect=AssertionError("Lookup must not run"))
    monkeypatch.setattr("app.routes.person_routes.get_person_data", lookup)
    return lookup


@pytest.mark.parametrize(
    "identity, expected",
    [(AKSTOVAN, EXPECTED_AKSTOVAN), (TAKS, EXPECTED_TAKS)],
    ids=["akstovan", "taks"],
)
def test_known_person_has_exact_agency_whitelist(lookup_client, identity, expected):
    _assert_json(_get(lookup_client, identity=identity), 200, expected)


def test_leading_zeroes_are_preserved(lookup_client):
    # The identifier must not be converted to a number before lookup.
    response = _get(lookup_client, "010100-002", identity=TAKS)
    _assert_json(response, 200, EXPECTED_TAKS)
    assert response.get_json()["address"]["postal_code"] == "010"
    assert isinstance(response.get_json()["address"]["postal_code"], str)


@pytest.mark.parametrize(
    "query",
    [
        {"agency": "taks", "fields": "address"},
        {"agency": "taks"},
        {"fields": "address,occupation,personal_id,id"},
    ],
)
def test_query_parameters_cannot_expand_or_switch_akstovan_schema(lookup_client, query):
    _assert_json(
        _get(lookup_client, identity=AKSTOVAN, query_string=query),
        200,
        EXPECTED_AKSTOVAN,
    )


def test_query_parameters_cannot_expand_or_switch_taks_schema(lookup_client):
    _assert_json(
        _get(
            lookup_client,
            identity=TAKS,
            query_string={"agency": "akstovan", "fields": "date_of_birth,id"},
        ),
        200,
        EXPECTED_TAKS,
    )


@pytest.mark.parametrize("identity", [AKSTOVAN, TAKS])
def test_missing_optional_data_is_not_an_error(
    lookup_client, identity, lookup_mode
):
    response = _get(
        lookup_client, MISSING_FIELDS_ID, identity=identity
    )

    assert response.status_code == 200
    assert response.is_json

    payload = response.get_json()

    assert payload["middle_name"] == ""

    if identity == AKSTOVAN:
        assert set(payload) == AKSTOVAN_KEYS

        if lookup_mode == "database":
            assert payload["date_of_birth"] == "02.02.2000"
            assert payload["place_of_birth"] == "Thorshavn"
        else:
            assert payload["date_of_birth"] is None
            assert payload["place_of_birth"] is None

    else:
        assert set(payload) == TAKS_KEYS

        if lookup_mode == "database":
            assert payload["address"] == ADDRESS
        else:
            assert payload["address"] is None


@pytest.mark.parametrize("identity", [AKSTOVAN, TAKS])
@pytest.mark.parametrize("personal_id", [UNKNOWN_ID, "310499-002", "990000-001"])
def test_unknown_pattern_valid_id_is_404_without_calendar_validation(
    lookup_client, identity, personal_id
):
    _assert_json(
        _get(lookup_client, personal_id, identity=identity),
        404,
        {"404": "Person not found"},
    )


@pytest.mark.parametrize(
    "personal_id",
    [
        "010100002",                 # Missing separator.
        "01010-002",                 # Short first component.
        "0010100-002",               # Long first component.
        "010100-02",                 # Short last component.
        "010100-0002",               # Long last component.
        "abcdef-002",
        "010100-abc",
        "010100_002",
        "010100–002",                # Unicode dash is not ASCII '-'.
        "٠١٠١٠٠-٠٠٢",                # Arabic-Indic digits are not ASCII.
        "０１０１００-００２",         # Full-width digits are not ASCII.
        "prefix010100-002",
        "010100-002suffix",
        " 010100-002",
        "010100-002 ",
        "010100-002\n",              # Reject '$'-style trailing-newline match.
        "+010100-002",
    ],
)
def test_invalid_id_is_400_before_lookup(lookup_client, monkeypatch, personal_id):
    lookup = _forbid_lookup(monkeypatch)
    _assert_json(
        _get(lookup_client, personal_id), 400, {"400": "Invalid personal ID"}
    )
    lookup.assert_not_called()


@pytest.mark.parametrize(
    "identity",
    [
        None,
        "",
        "akstovan",
        "taks",
        "DEV/GOV/AKSTOVAN",
        "DEV/GOV/TAKS",
        "DEV.GOV.AKSTOVAN.API",
        "DEV.GOV.TAKS.API",
        "DEV/GOV/UNKNOWN/API",
        "dev/gov/akstovan/api",
        "DEV/GOV/AKSTOVAN/API/extra",
        AKSTOVAN + "," + TAKS,
    ],
)
@pytest.mark.parametrize("personal_id", [KNOWN_ID, "not-a-person-id"])
def test_missing_or_unknown_identity_is_denied_before_validation_and_lookup(
    lookup_client, monkeypatch, identity, personal_id
):
    lookup = _forbid_lookup(monkeypatch)
    _assert_json(
        _get(lookup_client, personal_id, identity=identity),
        403,
        {"403": "Access denied"},
    )
    lookup.assert_not_called()


@pytest.mark.parametrize("identity", [AKSTOVAN, TAKS])
@pytest.mark.parametrize("personal_id", [KNOWN_ID, "not-a-person-id"])
@pytest.mark.parametrize("remote", ["203.0.113.25", "127.0.0.10", "::1"])
def test_untrusted_peer_is_denied_before_validation_and_lookup(
    lookup_client, monkeypatch, identity, personal_id, remote
):
    lookup = _forbid_lookup(monkeypatch)
    _assert_json(
        _get(lookup_client, personal_id, identity=identity, remote=remote),
        403,
        {"403": "Access denied"},
    )
    lookup.assert_not_called()


@pytest.mark.parametrize(
    "trusted, remote, allowed",
    [
        (["192.0.2.25"], "192.0.2.25", True),
        (["192.0.2.25"], "192.0.2.26", False),
        (["192.0.2.0/24"], "192.0.2.42", True),
        (["192.0.2.0/24"], "192.0.3.42", False),
        (["::1"], "::1", True),
        (["::1"], "::2", False),
        (["2001:db8:1234::/48"], "2001:db8:1234::25", True),
        (["2001:db8:1234::/48"], "2001:db8:1235::25", False),
        (["192.0.2.25", "::1"], "::1", True),
        ([], "127.0.0.1", False),
    ],
)
def test_exact_ip_and_cidr_proxy_allowlists(
    make_app, lookup_mode, monkeypatch, trusted, remote, allowed
):
    application = make_app(
        lookup_mode, overrides={"XROAD_TRUSTED_PROXIES": trusted}
    )
    if allowed:
        _assert_json(
            _get(application.test_client(), remote=remote),
            200,
            EXPECTED_AKSTOVAN,
        )
    else:
        lookup = _forbid_lookup(monkeypatch)
        _assert_json(
            _get(application.test_client(), remote=remote),
            403,
            {"403": "Access denied"},
        )
        lookup.assert_not_called()


def test_forwarded_headers_cannot_make_an_untrusted_peer_authorized(
    lookup_client, monkeypatch
):
    lookup = _forbid_lookup(monkeypatch)
    _assert_json(
        _get(
            lookup_client,
            remote="203.0.113.25",
            extra_headers={
                "X-Forwarded-For": "127.0.0.1",
                "X-Real-IP": "127.0.0.1",
                "Forwarded": "for=127.0.0.1",
            },
        ),
        403,
        {"403": "Access denied"},
    )
    lookup.assert_not_called()


@pytest.mark.parametrize("identity", [AKSTOVAN, TAKS])
def test_unexpected_lookup_failure_returns_generic_500(
    lookup_client, monkeypatch, identity
):
    lookup = Mock(side_effect=RuntimeError(
        "private database credential details"))
    monkeypatch.setattr("app.routes.person_routes.get_person_data", lookup)
    _assert_json(
        _get(lookup_client, identity=identity),
        500,
        {"500": "Unable to retrieve person information"},
    )
    lookup.assert_called_once()


@pytest.mark.parametrize("identity", [AKSTOVAN, TAKS])
def test_valid_request_in_empty_database_returns_404(make_app, identity):
    application = make_app("database", seed=False)
    _assert_json(
        _get(application.test_client(), identity=identity),
        404,
        {"404": "Person not found"},
    )
    with application.app_context():
        assert db.session.query(Person).count() == 0
        assert db.session.query(Address).count() == 0


@pytest.mark.parametrize(
    "identity, expected",
    [(AKSTOVAN, EXPECTED_AKSTOVAN), (TAKS, EXPECTED_TAKS)],
)
def test_stub_lookup_never_needs_a_database_connection(make_app, identity, expected):
    application = make_app(
        "stub",
        overrides={
            "SQLALCHEMY_DATABASE_URI":
                "sqlite:////nonexistent/never-open-this/lookup.db"
        },
    )
    lookup_client = application.test_client()
    _assert_json(_get(lookup_client, identity=identity), 200, expected)
    _assert_json(
        _get(lookup_client, UNKNOWN_ID, identity=identity),
        404,
        {"404": "Person not found"},
    )


def _database_snapshot(application):
    """Capture every stored column, including private IDs and occupation."""
    with application.app_context():
        db.session.expire_all()
        snapshot = {}
        for model in (Person, Address):
            rows = db.session.execute(
                db.select(model).order_by(model.id)
            ).scalars().all()
            snapshot[model.__tablename__] = [
                {
                    column.name: getattr(row, column.name)
                    for column in model.__table__.columns
                }
                for row in rows
            ]
        return snapshot


def test_get_requests_do_not_change_record_counts_or_attributes(
    make_app, lookup_mode
):
    # Populate a memory database in stub mode too: even unused storage is read-only.
    application = make_app(lookup_mode, initialize_database=True)
    before = _database_snapshot(application)
    assert len(before["persons"]) == 2
    assert len(before["addresses"]) == 1
    assert before["persons"][0]["occupation"]
    assert before["persons"][0]["id"] == 947
    lookup_client = application.test_client()

    for identity in (AKSTOVAN, TAKS):
        _assert_json(
            _get(lookup_client, identity=identity),
            200,
            EXPECTED_AKSTOVAN if identity == AKSTOVAN else EXPECTED_TAKS,
        )
        assert _get(lookup_client, MISSING_FIELDS_ID,
                    identity=identity).status_code == 200
        _assert_json(
            _get(lookup_client, UNKNOWN_ID, identity=identity),
            404,
            {"404": "Person not found"},
        )
    _assert_json(
        _get(lookup_client, "invalid"), 400, {"400": "Invalid personal ID"}
    )
    _assert_json(
        _get(lookup_client, identity=None), 403, {"403": "Access denied"}
    )
    _assert_json(
        _get(lookup_client, identity="DEV/GOV/UNKNOWN/API"),
        403,
        {"403": "Access denied"},
    )
    _assert_json(
        _get(lookup_client, remote="203.0.113.25"),
        403,
        {"403": "Access denied"},
    )
    _assert_json(
        _get(lookup_client, query_string={
             "agency": "taks", "fields": "address"}),
        200,
        EXPECTED_AKSTOVAN,
    )
    assert _database_snapshot(application) == before
