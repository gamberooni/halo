from __future__ import annotations

from halo.domain.customers.suggestions import MergeSuggestion


class TestMergeSuggestion:
    def test_new_suggestion(self):
        s = MergeSuggestion.new("c1", "c2", "agent-conversation")
        assert s.customer_id == "c1"
        assert s.suspected_customer_id == "c2"
        assert s.source == "agent-conversation"
        assert s.id != ""

    def test_new_suggestion_default_dismissed_fields(self):
        s = MergeSuggestion.new("c1", "c2", "manual")
        assert s.dismissed_at is None
        assert s.dismissed_permanently is False
