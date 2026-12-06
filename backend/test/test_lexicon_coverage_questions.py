from app import lexicon, coverage, brief, questions
from app.models import Item


def hits(text):
    return [(h.quote, h.topic) for h in lexicon.scan(text)]


def test_lexicon_case_and_whole_word():
    assert hits("Do it ASAP") == [("ASAP", "deadline")]
    assert hits("Build it Quickly") == [("Quickly", "deadline")]
    assert hits("a good breakfast app, fasten the lid") == [("good", "definition_of_done")]
    assert hits("somewhere in someone's place") == []


def test_lexicon_multiword_hyphen_and_reference():
    assert ("User-Friendly", "definition_of_done") in hits("a User-Friendly tool")
    assert ("next   friday", "deadline") in hits("due next   friday")
    assert ("like Amazon", "core_features") in hits("an e-commerce site like Amazon but cheaper")
    assert hits("I like it") == []                      # lowercase word after 'like' is not a reference
    assert ("etc", "core_features") in hits("pages, forms, etc. please")


def test_lexicon_offsets_are_utf16():
    text = "\U0001F600 need it asap"
    h = lexicon.scan(text)[0]
    assert text.encode("utf-16-le")[2 * h.start:2 * h.end].decode("utf-16-le") == "asap"


def mk(topic, status, id="x", quote=None, category="deliverable", start=0):
    return Item(id=id, category=category, topic=topic, status=status, label="L", quote=quote,
                start=start if quote else None, end=start + 1 if quote else None, source="llm")


def test_coverage_is_checklist_minus_covered():
    items = [mk("deliverable_type", "confirmed", quote="a"), mk("deadline", "unclear", quote="b")]
    got = coverage.uncovered_topics("website", items)
    expect = [t for t in coverage.checklist_for("website") if t not in ("deliverable_type", "deadline")]
    assert got == expect
    assert [m.id for m in coverage.build_missing_items("website", items)] == [f"m{n}" for n in range(1, len(expect) + 1)]


def test_unknown_project_type_uses_other():
    assert coverage.checklist_for("weird") == coverage.checklist_for("other")


def test_question_scores_and_order():
    items = [mk("deadline", "unclear", "i1", "asap", "vague_term"),
             mk("design_style", "unclear", "i2", "modern", "vague_term", start=5),
             mk("budget", "missing", "m1"), mk("audience", "missing", "m2"),
             mk("core_features", "missing", "m3")]
    qs = questions.build_questions("website", items)
    assert [(q.topic, q.priority) for q in qs] == [
        ("deadline", "high"), ("core_features", "high"),
        ("design_style", "medium"), ("budget", "medium"), ("audience", "low")]
    assert [q.id for q in qs] == ["q1", "q2", "q3", "q4", "q5"]
    assert qs[0].text == 'You wrote "asap". What does that mean for this project? (Give a calendar date)'


def test_checklist_order_breaks_ties():
    items = [mk("responsibilities", "missing", "m1"), mk("deliverable_type", "missing", "m2")]
    assert [q.topic for q in questions.build_questions("website", items)] == ["deliverable_type", "responsibilities"]


def test_brief_sections_and_empty_markers():
    items = [Item(id="i1", category="deliverable", topic="deliverable_type", status="confirmed",
                  label="A website", quote="website", start=0, end=7, source="llm"),
             mk("deadline", "unclear", "i2", "asap", "vague_term"), mk("budget", "missing", "m1")]
    md = brief.build_brief(items)
    assert md.startswith("# Project brief (draft)\n> Built only from details stated")
    assert '## Deliverables\n- A website \u2014 "website"' in md
    assert "## Features\n- To be confirmed" in md
    assert 'Deadline: To be confirmed (client wrote "asap")' in md and "- Budget: To be confirmed" in md
    cl = brief.build_checklist(items)
    assert [(c.text, c.state, c.item_ids) for c in cl] == [
        ("A website", "confirmed", ["i1"]), ("Deadline: To be confirmed", "tbc", ["i2"]),
        ("Budget: To be confirmed", "tbc", ["m1"])]