"""Helpers shared by the tests of tests/opt_modes (no LLM)."""


def raw_empty():
    """The JSON form of design_modes.SCHEMA with nothing filled in: every value is then read by Python from the
    text (the checks of the form do not depend on an LLM)."""
    return {"fibre_words": "", "material_name": "", "material": "NONE", "loads": [], "safety_factor": 0,
            "ply_thickness": {"value": 0, "unit": "mm"}, "plate_a": {"value": 0, "unit": "m"},
            "plate_b": {"value": 0, "unit": "m"}, "ply_count": 0, "ply_count_min": 0, "ply_count_max": 0,
            "objective_words": "", "shear_direction": "", "angles": [], "mode": "", "bending_direction": "",
            "pareto_objectives": [], "material_names": [], "material_filter": "", "exclude_datasheet": False}
