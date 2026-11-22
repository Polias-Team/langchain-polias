from typing import Type

from langchain_tests.unit_tests import ToolsUnitTests

from langchain_polias import PoliasAISearch, PoliasLegalSearch, PoliasSearch


class TestPoliasSearchUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> Type[PoliasSearch]:
        return PoliasSearch

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "pol_test"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "wetter berlin", "areas": ["web"], "count": 3}


class TestPoliasAISearchUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> Type[PoliasAISearch]:
        return PoliasAISearch

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "pol_test"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "Mietminderung Schimmel", "areas": ["legal"], "count": 2}


class TestPoliasLegalSearchUnit(ToolsUnitTests):
    @property
    def tool_constructor(self) -> Type[PoliasLegalSearch]:
        return PoliasLegalSearch

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "pol_test"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "Mietminderung Schimmel", "country": "de", "count": 2}
