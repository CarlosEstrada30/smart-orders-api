"""
Tests de paginación y búsqueda del listado de clientes (GET /api/v1/clients/).

Cubren el modo paginado (paginated=true) y la compatibilidad con el modo
lista que usa el front actual.
"""

from tests.factories import ClientFactory

CLIENTS_URL = "/api/v1/clients/"


class TestListClientsPaginated:
    """Modo paginado: items + pagination con total."""

    def test_get_clients_paginated_returns_total(
            self, authenticated_client, setup_factories):
        """Devuelve la página pedida y el total real de clientes."""
        for i in range(25):
            ClientFactory.create(name=f"Cliente {i:02d}")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "skip": 0, "limit": 10})

        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) == 10
        assert body["pagination"]["total"] == 25
        assert body["pagination"]["pages"] == 3
        assert body["pagination"]["page"] == 1
        assert body["pagination"]["has_next"] is True

    def test_get_clients_paginated_last_page(
            self, authenticated_client, setup_factories):
        """La última página trae el resto y no tiene siguiente."""
        for i in range(25):
            ClientFactory.create(name=f"Cliente {i:02d}")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "skip": 20, "limit": 10})

        body = response.json()
        assert len(body["items"]) == 5
        assert body["pagination"]["page"] == 3
        assert body["pagination"]["has_next"] is False

    def test_pages_do_not_repeat_or_skip_clients(
            self, authenticated_client, setup_factories):
        """Recorrer todas las páginas devuelve cada cliente una sola vez."""
        created_ids = {ClientFactory.create().id for _ in range(23)}

        seen_ids = []
        for skip in range(0, 30, 10):
            response = authenticated_client.get(
                CLIENTS_URL,
                params={"paginated": True, "skip": skip, "limit": 10})
            seen_ids.extend(item["id"] for item in response.json()["items"])

        assert len(seen_ids) == len(set(seen_ids))
        assert set(seen_ids) == created_ids

    def test_clients_are_ordered_by_name(
            self, authenticated_client, setup_factories):
        """El orden es estable por nombre."""
        ClientFactory.create(name="Carlos")
        ClientFactory.create(name="Ana")
        ClientFactory.create(name="Beatriz")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True})

        names = [item["name"] for item in response.json()["items"]]
        assert names == ["Ana", "Beatriz", "Carlos"]

    def test_paginated_limit_is_capped(
            self, authenticated_client, setup_factories):
        """En modo paginado no se devuelven más de 100 por página."""
        for _ in range(105):
            ClientFactory.create()

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "limit": 1000})

        body = response.json()
        assert len(body["items"]) == 100
        assert body["pagination"]["per_page"] == 100
        assert body["pagination"]["total"] == 105

    def test_paginated_active_only_excludes_inactive(
            self, authenticated_client, setup_factories):
        """active_only filtra también el total."""
        ClientFactory.create(name="Activo")
        ClientFactory.create(name="Inactivo", is_active=False)

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "active_only": True})

        body = response.json()
        assert [item["name"] for item in body["items"]] == ["Activo"]
        assert body["pagination"]["total"] == 1


class TestSearchClients:
    """Búsqueda en el servidor por nombre, teléfono, NIT, email o dirección."""

    def test_search_clients_by_name_is_case_insensitive(
            self, authenticated_client, setup_factories):
        ClientFactory.create(name="Tienda La Esperanza")
        ClientFactory.create(name="Abarrotería Central")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "search": "esperanza"})

        body = response.json()
        assert [item["name"] for item in body["items"]] == [
            "Tienda La Esperanza"]
        assert body["pagination"]["total"] == 1

    def test_search_clients_by_phone(
            self, authenticated_client, setup_factories):
        ClientFactory.create(name="Por teléfono", phone="5555-1234")
        ClientFactory.create(name="Otro", phone="4444-0000")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "search": "1234"})

        names = [item["name"] for item in response.json()["items"]]
        assert names == ["Por teléfono"]

    def test_search_clients_by_nit(
            self, authenticated_client, setup_factories):
        ClientFactory.create(name="Por NIT", nit="1234567-8")
        ClientFactory.create(name="Otro", nit="9999999-9")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "search": "4567"})

        names = [item["name"] for item in response.json()["items"]]
        assert names == ["Por NIT"]

    def test_search_clients_ignores_surrounding_spaces(
            self, authenticated_client, setup_factories):
        ClientFactory.create(name="Ferretería El Martillo")

        response = authenticated_client.get(
            CLIENTS_URL, params={"paginated": True, "search": "  martillo  "})

        assert response.json()["pagination"]["total"] == 1

    def test_search_finds_client_beyond_old_limit(
            self, authenticated_client, setup_factories):
        """Un cliente creado después de muchos otros se encuentra al buscar."""
        for _ in range(30):
            ClientFactory.create()
        ClientFactory.create(name="Cliente Recién Creado")

        response = authenticated_client.get(
            CLIENTS_URL,
            params={"paginated": True, "limit": 5, "search": "recién"})

        names = [item["name"] for item in response.json()["items"]]
        assert names == ["Cliente Recién Creado"]


class TestListClientsLegacy:
    """Sin paginated, la respuesta sigue siendo una lista."""

    def test_legacy_list_still_returns_array(
            self, authenticated_client, setup_factories):
        ClientFactory.create(name="Beta")
        ClientFactory.create(name="Alfa")

        response = authenticated_client.get(
            CLIENTS_URL, params={"limit": 1000, "active_only": True})

        assert response.status_code == 200
        body = response.json()
        assert isinstance(body, list)
        assert [item["name"] for item in body] == ["Alfa", "Beta"]

    def test_legacy_list_accepts_search(
            self, authenticated_client, setup_factories):
        ClientFactory.create(name="Alfa")
        ClientFactory.create(name="Beta")

        response = authenticated_client.get(
            CLIENTS_URL, params={"search": "bet"})

        assert [item["name"] for item in response.json()] == ["Beta"]
