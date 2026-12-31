"""Polias retriever."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Literal, Optional

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from pydantic import SecretStr, model_validator

from langchain_polias._client import DEFAULT_BASE_URL, get_json, resolve_api_key
from langchain_polias.tools import _country_params


class PoliasRetriever(BaseRetriever):
    """Retrieve documents from Polias for AI answers.

    Each document carries licence details; where the licence allows, the text is a
    longer excerpt, and for legal results the full text.

    Setup:
        .. code-block:: bash

            pip install -U langchain-polias
            export POLIAS_API_KEY="pol_..."

    Instantiate:
        .. code-block:: python

            from langchain_polias import PoliasRetriever

            retriever = PoliasRetriever(k=3, areas=["web", "legal"])

    Usage:
        .. code-block:: python

            docs = retriever.invoke("Mietminderung Schimmel")
    """

    api_key: Optional[SecretStr] = None
    """Polias API key (starts with "pol_"). Falls back to POLIAS_API_KEY."""
    k: int = 3
    """Number of documents to return, 1 to 10."""
    areas: Optional[List[Literal["web", "news", "legal"]]] = None
    """Areas: "web", "news" and "legal". Default: web and news."""
    lang: Optional[str] = None
    """Older option that still works ("de" or "en"). If both are given, country is used."""
    country: Optional[str] = None
    """Search in a country: "de", "at", "ch" (pages from the given country are preferred), "nl", "se",
    "dk", "no", "fi", "ee", "lv", "lt", "bg", "pl" or "ie"."""
    base_url: str = DEFAULT_BASE_URL

    @model_validator(mode="before")
    @classmethod
    def _validate_key(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        key = values.get("api_key")
        if isinstance(key, SecretStr):
            key = key.get_secret_value()
        values["api_key"] = SecretStr(resolve_api_key(key))
        return values

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
        k: Optional[int] = None,
    ) -> List[Document]:
        assert self.api_key is not None
        k = k or self.k
        data = get_json(
            "/ki",
            {
                "q": query,
                "scope": ",".join(self.areas or []),
                "count": k,
                "lang": self.lang,
                **_country_params(self.country),
            },
            self.api_key.get_secret_value(),
            self.base_url,
        )
        docs: List[Document] = []
        for area in ("web", "news", "official", "legal"):
            for r in data.get(area) or []:
                attribution = r.get("attribution")
                metadata = {
                    "area": area,
                    "title": r.get("title") or r.get("titel"),
                    "url": r.get("url"),
                    "date": r.get("as_of") or r.get("date"),
                    "license": r.get("license") or r.get("lizenz"),
                    # JSON text, because many vector stores only take flat metadata
                    "attribution": json.dumps(attribution, ensure_ascii=False) if attribution else None,
                    "notice": r.get("notice") or r.get("hinweis"),
                    "court": r.get("court"),
                    "case_number": r.get("case_number"),
                    "ecli": r.get("ecli"),
                    "full_text": bool(r.get("volltext")),
                }
                docs.append(
                    Document(
                        page_content=r.get("volltext") or r.get("excerpt") or r.get("snippet") or "",
                        metadata={key: val for key, val in metadata.items() if val not in (None, "")},
                    )
                )
        return docs[:k]
