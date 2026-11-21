"""Further reading must match the article's subject (18 Nov 2026: pump guides listed hydrogen sites).

Run: python -m pytest -q test_editorial_provenance.py
"""
import editorial_provenance as e


def _labels(title):
    return " | ".join(label for label, _ in e.further_reading(title))


def test_pump_guide_gets_pump_links_not_hydrogen():
    got = _labels("NPSH Explained: How to Avoid Pump Cavitation")
    assert "Hydraulic Institute" in got and "Hydrogen" not in got


def test_water_guide_gets_water_links():
    got = _labels("Effluent Treatment Plant (ETP) Design Basics")
    assert "AWWA" in got and "Hydrogen" not in got


def test_hydrogen_guide_unchanged():
    assert "US DOE Hydrogen Program" in _labels("How to Size an Electrolyzer for an Industrial Plant")
    assert "US DOE Hydrogen Program" in _labels("Balance of Plant Testing and Maintenance: Critical Best Practices")


def test_unrelated_title_gets_no_list_and_block_stays_valid():
    assert e.further_reading("Notes on Writing a Good Engineering Report") == []
    block = e.build_block("Notes on Writing a Good Engineering Report", "Arun", "Chief Engineer, Avoltium",
                          "19 November 2026")
    assert block.startswith(e.START) and block.endswith(e.END) and "Further reading" not in block


def test_new_clusters_get_their_own_reading():
    assert "ASME — The American Society of Mechanical Engineers" in _labels(
        "DFMEA for Mechanical Engineers: A Practical Guide")
    assert "NIST AI Risk Management Framework" in _labels("Large Language Models Explained for Engineers")
    assert "ICC — Incoterms rules" in _labels("Incoterms 2020 for Engineering Equipment Buyers")
    lesson = _labels("AI for Engineers, Lesson 1: What AI, Machine Learning and LLMs Really Are")
    assert "ASME — The American Society of Mechanical Engineers" not in lesson
