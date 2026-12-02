"""Tests for escalation bookkeeping and follow-up JSONL persistence."""
import json

from src.conversation_manager import ConversationManager
from src.persistence import append_jsonl


def test_escalation_is_recorded_in_conversation_context(tmp_path):
    conversation = ConversationManager("presale", tmp_path)

    conversation.record_escalation("complaint")

    assert conversation.ctx.entities_extracted["escalation_requested"] is True
    assert conversation.ctx.entities_extracted["escalation_category"] == "complaint"
    summary = conversation.finalize()
    assert summary["entities_extracted"]["escalation_requested"] is True
    assert summary["entities_extracted"]["escalation_category"] == "complaint"


def test_append_jsonl_creates_file_and_preserves_record(tmp_path):
    log_file = tmp_path / "nested" / "followups.jsonl"
    record = {"conversation_id": "test-call-123", "name": "Demo Caller",
              "preferred_date": "next Tuesday", "preferred_time": "11:00 AM",
              "contact": "demo@example.com"}

    append_jsonl(log_file, record)

    saved_lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(saved_lines) == 1
    assert json.loads(saved_lines[0]) == record


def test_append_jsonl_appends_multiple_records(tmp_path):
    log_file = tmp_path / "followups.jsonl"
    append_jsonl(log_file, {"name": "First"})
    append_jsonl(log_file, {"name": "Second"})

    records = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert records == [{"name": "First"}, {"name": "Second"}]
