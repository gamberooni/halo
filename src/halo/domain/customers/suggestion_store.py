from __future__ import annotations


from halo.domain.customers.suggestions import MergeSuggestion


class SuggestionStore:
    _store: dict[str, MergeSuggestion] = {}

    @classmethod
    def add(cls, suggestion: MergeSuggestion) -> MergeSuggestion:
        cls._store[suggestion.id] = suggestion
        return suggestion

    @classmethod
    def list_all(cls) -> list[MergeSuggestion]:
        return sorted(cls._store.values(), key=lambda s: s.created_at, reverse=True)

    @classmethod
    def remove(cls, suggestion_id: str) -> bool:
        if suggestion_id in cls._store:
            del cls._store[suggestion_id]
            return True
        return False

    @classmethod
    def reset(cls) -> None:
        cls._store.clear()
