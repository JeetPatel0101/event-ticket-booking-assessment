import pytest

from tests.conftest import bearer, event_payload


@pytest.fixture
def admin(t): return t.admin()


@pytest.fixture
def user(t): return t.register()


class TestCreate:
    def test_admin_creates_event(self, t, admin):
        res = t.client.post("/api/events", json=event_payload(), headers=bearer(admin))
        assert res.status_code == 201
        body = res.json()
        assert body["id"] >= 1
        assert (body["code"], body["name"], body["venue"], body["category"], body["price"], body["seatsAvailable"]) == \
               ("EVT-1", "Rock Night", "Main Arena", "concert", 50, 10)
        assert body["venueMapUrl"] is None
        assert body["dateTime"] == "2030-01-08T19:00:00.000Z"

    def test_non_admin_forbidden(self, t, user):
        assert t.client.post("/api/events", json=event_payload(), headers=bearer(user)).status_code == 403

    def test_duplicate_code_case_insensitive_409(self, t, admin):
        t.create_event(admin)
        res = t.client.post("/api/events", json=event_payload(code="evt-1", name="Other"), headers=bearer(admin))
        assert res.status_code == 409
        assert "already in use" in res.json()["error"].lower()

    @pytest.mark.parametrize("field,over", [
        ("code", {"code": ""}), ("name", {"name": " "}), ("venue", {"venue": None}),
        ("category", {"category": "circus"}), ("dateTime", {"dateTime": "not a date"}),
        ("venueMapUrl", {"venueMapUrl": "javascript:alert(1)"}),
        ("dateTime", {"dateTime": 12345}), ("price", {"price": -1}), ("price", {"price": "10"}),
        ("price", {"price": True}), ("seatsAvailable", {"seatsAvailable": 1.5}),
        ("seatsAvailable", {"seatsAvailable": -3}),
    ])
    def test_invalid_fields_400(self, t, admin, field, over):
        res = t.client.post("/api/events", json=event_payload(**over), headers=bearer(admin))
        assert res.status_code == 400
        assert field.lower() in res.json()["error"].lower()


def test_list_only_upcoming_soonest_first(t, admin, user):
    t.create_event(admin, code="LATE", dateTime="2030-03-01T10:00:00Z")
    t.create_event(admin, code="PAST", dateTime="2029-12-31T10:00:00Z")
    t.create_event(admin, code="SOON", dateTime="2030-01-02T10:00:00Z")
    res = t.client.get("/api/events", headers=bearer(user))
    assert [e["code"] for e in res.json()] == ["SOON", "LATE"]


class TestSearch:
    @pytest.fixture(autouse=True)
    def _events(self, t, admin):
        t.create_event(admin, code="A", name="Jazz Evening", venue="Blue Hall", category="concert", price=20, dateTime="2030-02-01T18:00:00Z")
        t.create_event(admin, code="B", name="Tech Expo", venue="Convention Center", category="conference", price=100, dateTime="2030-02-15T09:00:00Z")
        t.create_event(admin, code="C", name="Cup Final", venue="Blue Stadium", category="sports", price=60, dateTime="2030-03-10T15:00:00Z")
        t.create_event(admin, code="OLD", name="Old Jazz", venue="Blue Hall", category="concert", price=5, dateTime="2029-06-01T15:00:00Z")

    def codes(self, t, user, query):
        res = t.client.get(f"/api/events/search?{query}", headers=bearer(user))
        return [e["code"] for e in res.json()]

    def test_by_name(self, t, user): assert self.codes(t, user, "name=jazz") == ["A"]
    def test_by_venue(self, t, user): assert self.codes(t, user, "venue=blue") == ["A", "C"]
    def test_by_category(self, t, user): assert self.codes(t, user, "category=sports") == ["C"]
    def test_by_date_range_whole_day(self, t, user): assert self.codes(t, user, "dateFrom=2030-02-15&dateTo=2030-02-15") == ["B"]
    def test_by_price_range(self, t, user): assert self.codes(t, user, "minPrice=50&maxPrice=100") == ["B", "C"]
    def test_combined(self, t, user): assert self.codes(t, user, "venue=blue&maxPrice=30") == ["A"]

    def test_include_past(self, t, user):
        assert self.codes(t, user, "name=old") == []
        assert self.codes(t, user, "name=old&includePast=true") == ["OLD"]

    @pytest.mark.parametrize("q", ["minPrice=abc", "maxPrice=nan", "dateFrom=nonsense", "dateTo=2030-13-45"])
    def test_invalid_filters_400(self, t, user, q):
        assert t.client.get(f"/api/events/search?{q}", headers=bearer(user)).status_code == 400


class TestUpdate:
    def test_partial_update(self, t, admin):
        ev = t.create_event(admin)
        res = t.client.put(f"/api/events/{ev['id']}", json={"name": "Renamed", "price": 75}, headers=bearer(admin))
        assert res.status_code == 200
        body = res.json()
        assert (body["name"], body["price"], body["venue"], body["code"]) == ("Renamed", 75, "Main Arena", "EVT-1")

    def test_venue_map_url_create_and_update(self, t, admin):
        url = "https://maps.google.com/?q=Main+Arena"
        ev = t.create_event(admin, venueMapUrl=url)
        assert ev["venueMapUrl"] == url
        res = t.client.put(
            f"/api/events/{ev['id']}",
            json={"venueMapUrl": "https://maps.app.goo.gl/example"},
            headers=bearer(admin),
        )
        assert res.status_code == 200
        assert res.json()["venueMapUrl"] == "https://maps.app.goo.gl/example"

    def test_same_code_allowed(self, t, admin):
        ev = t.create_event(admin)
        assert t.client.put(f"/api/events/{ev['id']}", json={"code": "EVT-1"}, headers=bearer(admin)).status_code == 200

    def test_code_of_other_event_409(self, t, admin):
        t.create_event(admin, code="ONE")
        two = t.create_event(admin, code="TWO")
        assert t.client.put(f"/api/events/{two['id']}", json={"code": "ONE"}, headers=bearer(admin)).status_code == 409

    def test_forbidden_notfound_invalid(self, t, admin, user):
        ev = t.create_event(admin)
        assert t.client.put(f"/api/events/{ev['id']}", json={"name": "x"}, headers=bearer(user)).status_code == 403
        assert t.client.put("/api/events/999", json={"name": "x"}, headers=bearer(admin)).status_code == 404
        assert t.client.put(f"/api/events/{ev['id']}", json={"price": -5}, headers=bearer(admin)).status_code == 400
        assert t.client.put("/api/events/abc", json={}, headers=bearer(admin)).status_code == 400


class TestDelete:
    def test_admin_deletes(self, t, admin, user):
        ev = t.create_event(admin)
        assert t.client.delete(f"/api/events/{ev['id']}", headers=bearer(admin)).status_code == 204
        assert t.client.get("/api/events", headers=bearer(user)).json() == []

    def test_forbidden_and_notfound(self, t, admin, user):
        ev = t.create_event(admin)
        assert t.client.delete(f"/api/events/{ev['id']}", headers=bearer(user)).status_code == 403
        assert t.client.delete("/api/events/999", headers=bearer(admin)).status_code == 404


class TestAddSeats:
    def test_admin_adds_seats(self, t, admin):
        ev = t.create_event(admin)
        res = t.client.post(f"/api/events/{ev['id']}/add-seats", json={"seats": 50}, headers=bearer(admin))
        assert res.status_code == 200 and res.json()["seatsAvailable"] == 60

    def test_non_admin_forbidden(self, t, admin, user):
        ev = t.create_event(admin)
        assert t.client.post(f"/api/events/{ev['id']}/add-seats", json={"seats": 5}, headers=bearer(user)).status_code == 403

    @pytest.mark.parametrize("body", [{"seats": 0}, {"seats": -5}, {"seats": 2.5}, {"seats": "10"}, {}])
    def test_invalid_seats_400(self, t, admin, body):
        ev = t.create_event(admin)
        assert t.client.post(f"/api/events/{ev['id']}/add-seats", json=body, headers=bearer(admin)).status_code == 400

    def test_unknown_event_404(self, t, admin):
        assert t.client.post("/api/events/999/add-seats", json={"seats": 5}, headers=bearer(admin)).status_code == 404
