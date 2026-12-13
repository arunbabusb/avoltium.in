"""Tests for tools_subjects: what gets filed under which subject."""
import tools_subjects as ts


def test_title_mention_files_post():
    cats, tags = ts.subjects_for("SolidWorks vs Autodesk Inventor for pump casings", "")
    assert tags == ["SolidWorks", "Autodesk Inventor"]
    assert cats[0] == "tools-standards" and "cad-design-software" in cats


def test_single_body_mention_is_not_enough():
    assert ts.subjects_for("Pump selection basics", "<p>We used SolidWorks once.</p>") == ([], [])


def test_two_body_mentions_file_post():
    body = "<p>API 520 sets the sizing.</p><p>Under API 520 Part I, the relief load...</p>"
    cats, tags = ts.subjects_for("Relief valve sizing", body)
    assert tags == ["API 520"] and cats == ["tools-standards", "codes-standards"]


def test_acronyms_are_case_sensitive():
    body = "<p>Reply asap. We will sap the energy. Visit /cfd/ and /cfd/ again.</p>"
    assert ts.subjects_for("A note", body) == ([], [])


def test_spelled_out_names_match_any_case():
    cats, tags = ts.subjects_for("Finite element analysis of a valve body", "")
    assert tags == ["FEA"] and "simulation-calculations" in cats


def test_ai_subjects_sit_under_ai_not_tools():
    cats, tags = ts.subjects_for("RLHF and model evaluation explained for engineers", "")
    assert "RLHF" in tags and cats == ["ai-model-evaluation"]
    cats, tags = ts.subjects_for("What generative AI can do for valve engineers", "")
    assert tags == ["Generative AI"] and cats == ["generative-ai"]


def test_html_entities_and_gdt():
    cats, tags = ts.subjects_for("GD&amp;T basics for valve drawings", "")
    assert tags == ["GD&T"] and "drawings-gdt" in cats


def test_iso_and_cmmi():
    cats, tags = ts.subjects_for("ISO 9001 and CMMI Level 3 for an engineering team", "")
    assert tags == ["ISO 9001", "CMMI Level 3"]


def test_every_tool_category_is_defined():
    for _, cat, _, _ in ts.TOOLS:
        assert cat in ts.CATEGORIES


def test_ai_article_ignores_standards_used_as_examples():
    body = "<p>Ask about API 520 sizing.</p><p>API 520 again. ASME B16.34 and ASME again.</p><p>LLMs and LLMs.</p>"
    cats, tags = ts.subjects_for("Prompt Engineering for Engineers: A Practical Guide", body)
    assert "API 520" not in tags and "ASME" not in tags
    assert "Prompt design" in tags and "generative-ai" in cats
