"""Run against the live API: needs POLIAS_API_KEY."""

from typing import Type

from langchain_tests.integration_tests import RetrieversIntegrationTests, ToolsIntegrationTests

from langchain_polias import PoliasAISearch, PoliasLegalSearch, PoliasRetriever, PoliasSearch


class TestPoliasSearchIntegration(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> Type[PoliasSearch]:
        return PoliasSearch

    @property
    def tool_constructor_params(self) -> dict:
        return {}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "VIII ZR 15/23", "areas": ["web", "legal"], "count": 3}


class TestPoliasAISearchIntegration(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> Type[PoliasAISearch]:
        return PoliasAISearch

    @property
    def tool_constructor_params(self) -> dict:
        return {}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "Mietminderung Schimmel", "areas": ["web", "legal"], "count": 2}


class TestPoliasLegalSearchIntegration(ToolsIntegrationTests):
    @property
    def tool_constructor(self) -> Type[PoliasLegalSearch]:
        return PoliasLegalSearch

    @property
    def tool_constructor_params(self) -> dict:
        return {}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "Mietminderung Schimmel", "country": "de", "count": 2}


class TestPoliasRetrieverIntegration(RetrieversIntegrationTests):
    @property
    def retriever_constructor(self) -> Type[PoliasRetriever]:
        return PoliasRetriever

    @property
    def retriever_constructor_params(self) -> dict:
        return {"k": 2}

    @property
    def retriever_query_example(self) -> str:
        return "Mietminderung Schimmel"
