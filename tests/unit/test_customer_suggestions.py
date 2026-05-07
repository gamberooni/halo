from __future__ import annotations

from halo.domain.customers.suggestions import MergeSuggestion
from halo.domain.customers.suggestion_store import SuggestionStore


class TestMergeSuggestion:
    def test_new_suggestion(self):
        s = MergeSuggestion.new("c1", "c2", "agent-conversation")
        assert s.customer_id == "c1"
        assert s.suspected_customer_id == "c2"
        assert s.source == "agent-conversation"
        assert s.id != ""


class TestSuggestionStore:
    def setup_method(self):
        SuggestionStore.reset()

    def test_add_and_list(self):
        s1 = MergeSuggestion.new("c1", "c2", "agent")
        s2 = MergeSuggestion.new("c3", "c4", "admin")

        SuggestionStore.add(s1)
        SuggestionStore.add(s2)

        all_suggestions = SuggestionStore.list_all()
        assert len(all_suggestions) == 2

    def test_remove_existing(self):
        s = MergeSuggestion.new("c1", "c2", "agent")
        SuggestionStore.add(s)

        result = SuggestionStore.remove(s.id)
        assert result is True
        assert SuggestionStore.list_all() == []

    def test_remove_nonexistent(self):
        result = SuggestionStore.remove("nonexistent")
        assert result is False

    def test_list_empty(self):
        assert SuggestionStore.list_all() == []
