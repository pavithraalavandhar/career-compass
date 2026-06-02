import pytest
from app.utils.parse_utils import (
    parse_json_response,
    extract_list_field,
    extract_int_field,
    extract_float_field
)

# ── parse_json_response ───────────────────────────────────

def test_parse_clean_json():
    raw = '{"role": "ML Engineer", "score": 0.75}'
    result = parse_json_response(raw)
    assert result["role"]  == "ML Engineer"
    assert result["score"] == 0.75

def test_parse_json_with_markdown_fence():
    raw = '```json\n{"role": "ML Engineer"}\n```'
    result = parse_json_response(raw)
    assert result["role"] == "ML Engineer"

def test_parse_json_with_plain_fence():
    raw = '```\n{"role": "ML Engineer"}\n```'
    result = parse_json_response(raw)
    assert result["role"] == "ML Engineer"

def test_parse_json_wrapped_in_prose():
    raw = 'Here is the result:\n{"role": "ML Engineer"}\nHope that helps!'
    result = parse_json_response(raw)
    assert result["role"] == "ML Engineer"

def test_parse_json_trailing_comma():
    raw = '{"role": "ML Engineer", "skills": ["Python", "SQL",],}'
    result = parse_json_response(raw)
    assert result["role"] == "ML Engineer"

def test_parse_json_single_quotes():
    raw = "{'role': 'ML Engineer', 'score': 0.75}"
    result = parse_json_response(raw)
    assert result["role"] == "ML Engineer"

def test_parse_json_with_js_comments():
    raw = '{\n// This is the role\n"role": "ML Engineer"\n}'
    result = parse_json_response(raw)
    assert result["role"] == "ML Engineer"

def test_parse_json_raises_on_invalid():
    with pytest.raises(ValueError) as exc_info:
        parse_json_response("This is not JSON at all.")
    assert "Could not parse AI response" in str(exc_info.value)

def test_parse_json_raises_includes_context():
    bad = "x" * 400
    with pytest.raises(ValueError) as exc_info:
        parse_json_response(bad)
    assert len(str(exc_info.value)) > 0

def test_parse_json_nested_structure():
    raw = '''
    {
        "recommendations": [
            {"role": "ML Engineer", "score": 0.75},
            {"role": "Data Scientist", "score": 0.60}
        ]
    }
    '''
    result = parse_json_response(raw)
    assert len(result["recommendations"]) == 2
    assert result["recommendations"][0]["role"] == "ML Engineer"


# ── extract_list_field ────────────────────────────────────

def test_extract_list_field_normal():
    data = {"skills": ["Python", "SQL", "Tableau"]}
    assert extract_list_field(data, "skills") == ["Python", "SQL", "Tableau"]

def test_extract_list_field_comma_string():
    data = {"skills": "Python, SQL, Tableau"}
    assert extract_list_field(data, "skills") == ["Python", "SQL", "Tableau"]

def test_extract_list_field_strips_whitespace():
    data = {"skills": ["  Python  ", " SQL "]}
    assert extract_list_field(data, "skills") == ["Python", "SQL"]

def test_extract_list_field_missing_key():
    data = {}
    assert extract_list_field(data, "skills") == []

def test_extract_list_field_empty_list():
    data = {"skills": []}
    assert extract_list_field(data, "skills") == []

def test_extract_list_field_empty_string():
    data = {"skills": ""}
    assert extract_list_field(data, "skills") == []

def test_extract_list_field_filters_empty_items():
    data = {"skills": ["Python", "", "SQL", " "]}
    assert extract_list_field(data, "skills") == ["Python", "SQL"]


# ── extract_int_field ─────────────────────────────────────

def test_extract_int_field_normal():
    data = {"months": 9}
    assert extract_int_field(data, "months") == 9

def test_extract_int_field_string_number():
    data = {"months": "9"}
    assert extract_int_field(data, "months") == 9

def test_extract_int_field_float_rounds():
    data = {"months": 9.7}
    assert extract_int_field(data, "months") == 9

def test_extract_int_field_missing_key():
    data = {}
    assert extract_int_field(data, "months", default=6) == 6

def test_extract_int_field_invalid_value():
    data = {"months": "not-a-number"}
    assert extract_int_field(data, "months", default=6) == 6

def test_extract_int_field_none_value():
    data = {"months": None}
    assert extract_int_field(data, "months", default=0) == 0


# ── extract_float_field ───────────────────────────────────

def test_extract_float_field_normal():
    data = {"score": 0.75}
    assert extract_float_field(data, "score") == 0.75

def test_extract_float_field_string_float():
    data = {"score": "0.75"}
    assert extract_float_field(data, "score") == 0.75

def test_extract_float_field_percentage_normalised():
    data = {"score": 75}
    assert extract_float_field(data, "score") == 0.75

def test_extract_float_field_string_percentage():
    data = {"score": "75"}
    assert extract_float_field(data, "score") == 0.75

def test_extract_float_field_missing_key():
    data = {}
    assert extract_float_field(data, "score", default=0.0) == 0.0

def test_extract_float_field_invalid_value():
    data = {"score": "not-a-float"}
    assert extract_float_field(data, "score", default=0.0) == 0.0

def test_extract_float_field_is_rounded():
    data = {"score": 0.3333333}
    result = extract_float_field(data, "score")
    assert result == round(result, 2)

def test_extract_float_field_boundary_one():
    data = {"score": 1.0}
    assert extract_float_field(data, "score") == 1.0

def test_extract_float_field_boundary_zero():
    data = {"score": 0.0}
    assert extract_float_field(data, "score") == 0.0