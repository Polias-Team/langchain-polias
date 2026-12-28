"""Polias tools."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field, SecretStr, model_validator

from langchain_polias._client import DEFAULT_BASE_URL, get_json, resolve_api_key

Area = Literal["web", "news", "legal", "official"]
_AREA_PARAM = {"legal": "recht", "official": "amtlich"}
_AREA_NAME = {"recht": "legal", "amtlich": "official"}
_COUNT_PARAM = {"recht": "recht_count", "news": "news_count"}


def _clean(d: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if v not in (None, "")}


def _area_counts(areas: List[str], count: int) -> Dict[str, int]:
    """Share the results between web and the other areas.

    Without explicit shares, the API adds news and legal results to a web search only when they match the query
    well. Each other area gets count // len(areas) results, web gets the rest.
    """
    others = [a for a in areas if a in _COUNT_PARAM]
    if "web" not in areas or not others:
        return {}
    share = count // len(areas)
    if share < 1:
        return {}
    return {_COUNT_PARAM[a]: share for a in others}


def _country_params(country: Optional[str]) -> Dict[str, str]:
    """Turn a country code into API parameters.

    `country` selects the index of that country. Germany, Austria and Switzerland share one index; there, `land`
    additionally prefers results from the given country.
    """
    codes = [c.strip().upper() for c in (country or "").split(",") if c.strip()]
    if not codes:
        return {}
    params = {"country": ",".join(codes)}
    if all(c in ("DE", "AT", "CH") for c in codes):
        params["land"] = ",".join(codes).lower()
    return params


class _PoliasBase(BaseTool):
    api_key: Optional[SecretStr] = None
    """Polias API key (starts with "pol_"). Falls back to POLIAS_API_KEY."""
    lang: Optional[str] = None
    """Older option that still works ("de" or "en"). If both are given, lang wins over country."""
    country: Optional[str] = None
    """Search the index of a country: "de", "at", "ch" (one shared index, results from the given country are
    preferred), "nl", "be", "se", "dk", "no", "fi", "ee", "lv" or "us"."""
    base_url: str = DEFAULT_BASE_URL

    @model_validator(mode="before")
    @classmethod
    def _validate_key(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        values["api_key"] = SecretStr(resolve_api_key(_plain(values.get("api_key"))))
        return values

    def _get(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        assert self.api_key is not None
        return get_json(path, params, self.api_key.get_secret_value(), self.base_url)


def _plain(value: Any) -> Optional[str]:
    if isinstance(value, SecretStr):
        return value.get_secret_value()
    return value


class PoliasSearchInput(BaseModel):
    """Input for PoliasSearch."""

    query: str = Field(description="Search query, up to 200 characters. Case numbers and ECLI work too.")
    areas: Optional[List[Area]] = Field(
        default=None,
        description=(
            'Areas to search: "web", "news" (last 30 days), "legal" (court decisions '
            'and legislation), "official" (websites of public authorities; not together '
            'with "web"). Default: web.'
        ),
    )
    count: int = Field(
        default=5,
        ge=1,
        le=10,
        description=(
            "Number of results, 1 to 10. With web and other areas, the results are shared: "
            "count=5 with web and legal gives 3 web and 2 legal results."
        ),
    )
    town: Optional[str] = Field(
        default=None,
        description="Optional municipality in Germany, Austria or Switzerland for local results.",
    )


class PoliasSearch(_PoliasBase):
    """Search the web, news, law and official sources with Polias.

    Setup:
        .. code-block:: bash

            pip install -U langchain-polias
            export POLIAS_API_KEY="pol_..."

    Invocation:
        .. code-block:: python

            from langchain_polias import PoliasSearch

            tool = PoliasSearch()
            tool.invoke({"query": "Kündigung Eigenbedarf", "areas": ["web", "legal"]})
    """

    name: str = "polias_search"
    description: str = (
        "Search an EU-hosted index for web pages, news, official sources and law. "
        "Returns title, URL and a short snippet per result."
    )
    args_schema: Type[BaseModel] = PoliasSearchInput

    def _run(
        self,
        query: str,
        areas: Optional[List[str]] = None,
        count: int = 5,
        town: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> List[Dict[str, Any]]:
        area_params = [_AREA_PARAM.get(a, a) for a in (areas or [])]
        data = self._get(
            "/search",
            {
                "q": query,
                "result_filter": ",".join(area_params),
                "count": count,
                "lang": self.lang,
                "ort": town,
                **_country_params(self.country),
                **_area_counts(area_params, count),
            },
        )
        if "results" in data:
            blocks = {"web": data["results"]}
        else:
            blocks = {a: data.get(a, {}).get("results", []) for a in data.get("result_filter", [])}
        return [
            _clean(
                {
                    "area": _AREA_NAME.get(area, area),
                    "title": r.get("title"),
                    "url": r.get("url"),
                    "snippet": r.get("snippet"),
                    "published": r.get("page_age"),
                    "notice": r.get("hinweis"),
                }
            )
            for area, results in blocks.items()
            for r in results
        ]


class PoliasAISearchInput(BaseModel):
    """Input for PoliasAISearch."""

    query: str = Field(description="Search query, up to 200 characters.")
    areas: Optional[List[Literal["web", "news", "legal"]]] = Field(
        default=None,
        description='Areas: "web", "news" and "legal". Default: web and news.',
    )
    count: int = Field(default=3, ge=1, le=10, description="Results per area, 1 to 10.")


class PoliasAISearch(_PoliasBase):
    """Search for AI answers: licence details per result and, where the licence
    allows, a longer excerpt or the full legal text.

    Invocation:
        .. code-block:: python

            from langchain_polias import PoliasAISearch

            PoliasAISearch().invoke({"query": "Mietminderung Schimmel", "areas": ["legal"]})
    """

    name: str = "polias_ai_search"
    description: str = (
        "Search an EU-hosted index for use in AI answers. Each result carries licence "
        "details and, where the licence allows, a longer excerpt; legal results include "
        "the full text where allowed. Cite the source notice."
    )
    args_schema: Type[BaseModel] = PoliasAISearchInput

    def _run(
        self,
        query: str,
        areas: Optional[List[str]] = None,
        count: int = 3,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> List[Dict[str, Any]]:
        data = self._get(
            "/ki",
            {
                "q": query,
                "scope": ",".join(areas or []),
                "count": count,
                "lang": self.lang,
                **_country_params(self.country),
            },
        )
        return [
            _clean(
                {
                    "area": area,
                    "title": r.get("title") or r.get("titel"),
                    "url": r.get("url"),
                    "text": r.get("volltext") or r.get("excerpt") or r.get("snippet"),
                    "full_text": bool(r.get("volltext")),
                    "date": r.get("as_of") or r.get("date"),
                    "license": r.get("license") or r.get("lizenz"),
                    "notice": r.get("notice") or r.get("hinweis"),
                    "court": r.get("court"),
                    "case_number": r.get("case_number"),
                    "ecli": r.get("ecli"),
                }
            )
            for area in ("web", "news", "official", "legal")
            for r in (data.get(area) or [])
        ]


class PoliasLegalSearchInput(BaseModel):
    """Input for PoliasLegalSearch."""

    query: str = Field(description='Topic, case number, ECLI or citation such as "§ 536 BGB".')
    country: Optional[str] = Field(
        default=None,
        description='Country codes, comma-separated: "de", "at", "ch", "eu", "fr", "nl", "es".',
    )
    court: Optional[str] = Field(default=None, description='Court, e.g. "BGH" or "CJEU".')
    count: int = Field(default=5, ge=1, le=10, description="Number of results, 1 to 10.")


class PoliasLegalSearch(_PoliasBase):
    """Search court decisions and legislation from the EU and European countries.

    Invocation:
        .. code-block:: python

            from langchain_polias import PoliasLegalSearch

            PoliasLegalSearch().invoke({"query": "Mietminderung Schimmel", "country": "de"})
    """

    name: str = "polias_legal_search"
    description: str = (
        "Search court decisions and legislation from the EU and European countries. "
        "Returns court, case number, date, ECLI, an excerpt and a source notice to show."
    )
    args_schema: Type[BaseModel] = PoliasLegalSearchInput

    def _run(
        self,
        query: str,
        country: Optional[str] = None,
        court: Optional[str] = None,
        count: int = 5,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> List[Dict[str, Any]]:
        data = self._get("/legal", {"q": query, "country": country, "court": court, "count": count})
        return [
            _clean(
                {
                    "title": r.get("title"),
                    "url": r.get("url"),
                    "court": r.get("court"),
                    "case_number": r.get("case_number"),
                    "date": r.get("date"),
                    "ecli": r.get("ecli"),
                    "country": r.get("country"),
                    "excerpt": r.get("excerpt") or r.get("ausschnitt"),
                    "license": r.get("license"),
                    "notice": r.get("notice"),
                }
            )
            for r in data.get("results", [])
        ]
