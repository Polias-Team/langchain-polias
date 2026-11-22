from importlib import metadata

from langchain_polias.retrievers import PoliasRetriever
from langchain_polias.tools import PoliasAISearch, PoliasLegalSearch, PoliasSearch

try:
    __version__ = metadata.version(__package__)
except metadata.PackageNotFoundError:
    __version__ = ""

__all__ = [
    "PoliasAISearch",
    "PoliasLegalSearch",
    "PoliasRetriever",
    "PoliasSearch",
    "__version__",
]
