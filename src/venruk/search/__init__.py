"""Code Search foundation — indexes EngineeringWorkspace (Wave C)."""
from venruk.search.api import search_workspace
from venruk.search.index import SearchCategory, SearchIndex, SearchResult

__all__ = ["SearchCategory", "SearchIndex", "SearchResult", "search_workspace"]
