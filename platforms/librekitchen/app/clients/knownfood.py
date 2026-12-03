from collections.abc import Mapping
from typing import Annotated, Any, Literal, Protocol
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field

from openfood_schemas.offer import SupplierOfferV1
from openfood_schemas.product import IngredientConcept, ProductV1
from openfood_schemas.traceability import TraceabilityEventV1


class IngredientProfile(BaseModel):
    """Optional registry evidence for dimensions outside IngredientConcept v1."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    concept_uri: str
    additives: list[str] | None = None
    upf_score: Annotated[int, Field(ge=1, le=4)] | None = None
    cultural_laws: list[str] | None = None
    form: Literal["solid_protein", "vegetable", "solid", "liquid"] | None = None
    omega3_mg_per_100g: Annotated[float, Field(ge=0)] | None = None
    glycemic_load_per_100g: Annotated[float, Field(ge=0)] | None = None


class ConceptClient(Protocol):
    async def get_ingredient_concept(self, concept_uri: str) -> IngredientConcept | None: ...

    async def get_ingredient_profile(self, concept_uri: str) -> IngredientProfile | None: ...


class OpsClient(ConceptClient, Protocol):
    async def search_offers(self, query: Mapping[str, Any]) -> dict[str, Any]: ...
    async def create_traceability_event(
        self, event: TraceabilityEventV1
    ) -> TraceabilityEventV1: ...


class KnownFoodClient:
    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        concept_path: str = "/v1/concepts/{concept_uri}",
        transport: httpx.AsyncBaseTransport | None = None,
        profile_path: str | None = None,
    ) -> None:
        self._client = httpx.AsyncClient(base_url=base_url, timeout=10, transport=transport)
        self._api_key = api_key
        self._concept_path = concept_path
        self._profile_path = profile_path

    async def aclose(self) -> None:
        await self._client.aclose()

    async def get_ingredient_concept(self, concept_uri: str) -> IngredientConcept | None:
        path = self._concept_path.format(
            concept_uri=quote(concept_uri, safe=""),
            slug=quote(concept_uri.removeprefix("kf:concept:"), safe=""),
        )
        response = await self._client.get(path)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        result = ProductV1.model_validate_json(response.content).root
        if not isinstance(result, IngredientConcept) or result.concept_uri != concept_uri:
            raise ValueError("KnownFood returned a different ingredient concept")
        return result

    async def get_ingredient_profile(self, concept_uri: str) -> IngredientProfile | None:
        if self._profile_path is None:
            return None
        path = self._profile_path.format(
            concept_uri=quote(concept_uri, safe=""),
            slug=quote(concept_uri.removeprefix("kf:concept:"), safe=""),
        )
        response = await self._client.get(path)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        profile = IngredientProfile.model_validate_json(response.content)
        if profile.concept_uri != concept_uri:
            raise ValueError("KnownFood returned a different ingredient profile")
        return profile

    def _auth_headers(self) -> dict[str, str]:
        if not self._api_key:
            raise ValueError("KNOWNFOOD_API_KEY is required for this operation")
        return {"X-API-Key": self._api_key}

    async def search_offers(self, query: Mapping[str, Any]) -> dict[str, Any]:
        response = await self._client.post("/v1/offers/search", json=dict(query))
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        return payload

    async def create_offer(self, offer: SupplierOfferV1) -> SupplierOfferV1:
        response = await self._client.post(
            "/v1/offers",
            json=offer.model_dump(mode="json", by_alias=True, exclude_unset=True),
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        return SupplierOfferV1.model_validate_json(response.content)

    async def create_traceability_event(self, event: TraceabilityEventV1) -> TraceabilityEventV1:
        response = await self._client.post(
            "/v1/traceability/events",
            json=event.model_dump(mode="json", by_alias=True, exclude_unset=True),
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        return TraceabilityEventV1.model_validate_json(response.content)

    async def get_traceability_lot(
        self, tlc: str, tlc_source_uri: str | None = None
    ) -> dict[str, Any]:
        if tlc in {"", ".", ".."}:
            raise ValueError("Invalid traceability lot code")
        response = await self._client.get(
            f"/v1/traceability/lots/{quote(tlc, safe='')}",
            params={"tlc_source_uri": tlc_source_uri} if tlc_source_uri else None,
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        return payload


class MockKnownFoodClient:
    def __init__(self, concepts: Mapping[str, IngredientConcept] | None = None) -> None:
        self.concepts = dict(concepts or {})
        self.offers: list[SupplierOfferV1] = []
        self.trace_events: dict[str, TraceabilityEventV1] = {}
        self.profiles: dict[str, IngredientProfile] = {}

    async def get_ingredient_profile(self, concept_uri: str) -> IngredientProfile | None:
        return self.profiles.get(concept_uri)

    async def get_ingredient_concept(self, concept_uri: str) -> IngredientConcept | None:
        return self.concepts.get(concept_uri)

    async def search_offers(self, query: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "results": [
                o.model_dump(mode="json", exclude_none=True)
                for o in self.offers
                if o.ingredient_concept_uri == query.get("ingredient_concept_uri")
                and o.channel_type == query.get("channel_type")
            ]
        }

    async def create_traceability_event(self, event: TraceabilityEventV1) -> TraceabilityEventV1:
        previous = self.trace_events.setdefault(str(event.event_id), event)
        if previous != event:
            raise ValueError("Receiving event identity reused")
        return previous
