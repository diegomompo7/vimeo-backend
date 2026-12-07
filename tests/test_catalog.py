from typing import NoReturn

import pytest
from fastapi.testclient import TestClient

from vimeo_backend.catalog import service
from vimeo_backend.catalog.models import Artist, CatalogItem, Style
from vimeo_backend.catalog.schemas import CatalogKind


def raise_error(error: type[Exception]):
    async def fake(*args: object, **kwargs: object) -> NoReturn:
        raise error

    return fake


def test_get_catalog_returns_all_lists(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_list_items(session: object, kind: CatalogKind) -> list[CatalogItem]:
        if kind == CatalogKind.ARTIST:
            return [Artist(id=1, name="Jessica")]
        return []

    monkeypatch.setattr(service, "list_catalog_items", fake_list_items)

    response = client.get("/catalog")

    assert response.status_code == 200
    assert response.json() == {
        "artists": [{"id": 1, "name": "Jessica"}],
        "styles": [],
        "class_types": [],
        "brandings": [],
    }


def test_create_item_returns_201_with_trimmed_name(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[CatalogKind, str]] = []

    async def fake_create_item(session: object, kind: CatalogKind, name: str) -> Style:
        calls.append((kind, name))
        return Style(id=10, name=name)

    monkeypatch.setattr(service, "create_item", fake_create_item)

    response = client.post("/admin/catalog/style", json={"name": "  Tango  "})

    assert response.status_code == 201
    assert response.json() == {"id": 10, "name": "Tango"}
    assert calls == [(CatalogKind.STYLE, "Tango")]


def test_create_item_rejects_blank_name(client: TestClient) -> None:
    response = client.post("/admin/catalog/style", json={"name": "   "})

    assert response.status_code == 422


def test_create_item_rejects_unknown_kind(client: TestClient) -> None:
    response = client.post("/admin/catalog/colors", json={"name": "Red"})

    assert response.status_code == 422


def test_update_item_returns_200(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[CatalogKind, int, str]] = []

    async def fake_update_item(session: object, kind: CatalogKind, item_id: int, name: str) -> Style:
        calls.append((kind, item_id, name))
        return Style(id=item_id, name=name)

    monkeypatch.setattr(service, "update_item", fake_update_item)

    response = client.patch("/admin/catalog/style/3", json={"name": "Tango"})

    assert response.status_code == 200
    assert response.json() == {"id": 3, "name": "Tango"}
    assert calls == [(CatalogKind.STYLE, 3, "Tango")]


def test_delete_item_returns_204(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[CatalogKind, int]] = []

    async def fake_delete_item(session: object, kind: CatalogKind, item_id: int) -> None:
        calls.append((kind, item_id))

    monkeypatch.setattr(service, "delete_item", fake_delete_item)

    response = client.delete("/admin/catalog/artist/2")

    assert response.status_code == 204
    assert calls == [(CatalogKind.ARTIST, 2)]


@pytest.mark.parametrize(
    ("method", "url", "payload", "service_function", "error", "expected_status"),
    [
        ("POST", "/admin/catalog/style", {"name": "Salsa"}, "create_item", service.CatalogNameTakenError, 409),
        ("PATCH", "/admin/catalog/style/99", {"name": "Salsa"}, "update_item", service.CatalogItemNotFoundError, 404),
        ("PATCH", "/admin/catalog/style/1", {"name": "Salsa"}, "update_item", service.CatalogNameTakenError, 409),
        ("DELETE", "/admin/catalog/style/99", None, "delete_item", service.CatalogItemNotFoundError, 404),
        ("DELETE", "/admin/catalog/style/1", None, "delete_item", service.CatalogItemInUseError, 409),
    ],
)
def test_service_errors_are_translated_to_http_status(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    url: str,
    payload: dict[str, str] | None,
    service_function: str,
    error: type[Exception],
    expected_status: int,
) -> None:
    monkeypatch.setattr(service, service_function, raise_error(error))

    response = client.request(method, url, json=payload)
    assert response.status_code == expected_status
