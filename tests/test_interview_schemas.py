import pytest
from pydantic import ValidationError

# Assuming your models are in app.schemas.interview
from app.schemas.interview import InterviewRequest, ScoreDimension, InterviewResponse

# ==========================================
# Tests for InterviewRequest
# ==========================================

def test_interview_request_valid_data():
    """Verifies that a valid payload parses successfully and applies defaults."""
    valid_data = {
        "role": "Backend Engineer",
        "question": "What is the difference between a process and a thread?",
        "user_answer": "Processes have separate memory spaces, while threads share memory.",
    }
    
    request = InterviewRequest(**valid_data)
    
    assert request.role == valid_data["role"]
    assert request.question == valid_data["question"]
    assert request.user_answer == valid_data["user_answer"]
    assert request.difficulty == "medium"  # Verifying the default value


def test_interview_request_explicit_difficulty():
    """Verifies that explicit difficulty values are accepted correctly."""
    request = InterviewRequest(
        role="Data Scientist",
        question="Explain cross-validation in detail.",
        user_answer="It splits data into k folds to evaluate model performance.",
        difficulty="hard"
    )
    assert request.difficulty == "hard"


@pytest.mark.parametrize("field, invalid_value, error_type", [
    ("role", "A", "string_too_short"),                  # min_length=2
    ("question", "Short q", "string_too_short"),        # min_length=10
    ("user_answer", "Short ans", "string_too_short"),   # min_length=10
    ("difficulty", "expert", "literal_error"),          # Must be easy, medium, hard
])
def test_interview_request_validation_errors(field, invalid_value, error_type):
    """Verifies constraint violations raise a ValidationError with correct error types."""
    base_data = {
        "role": "Machine Learning Engineer",
        "question": "How would you handle class imbalance in a dataset?",
        "user_answer": "I would use SMOTE or adjust class weights in the model.",
        "difficulty": "medium"
    }
    
    # Inject the invalid value into the target field
    base_data[field] = invalid_value
    
    with pytest.raises(ValidationError) as exc_info:
        InterviewRequest(**base_data)
        
    # Check that the specific field broke for the expected reason
    errors = exc_info.value.errors()
    assert any(err["loc"][0] == field and err["type"] == error_type for err in errors)


# ==========================================
# Tests for ScoreDimension
# ==========================================

@pytest.mark.parametrize("score", [0, 5, 10])
def test_score_dimension_valid_bounds(score):
    """Ensures boundaries (0, 10, and inside) are accepted for the dimension score."""
    dim = ScoreDimension(dimension="Technical Accuracy", score=score, feedback="Good job")
    assert dim.score == score


@pytest.mark.parametrize("invalid_score", [-1, 11])
def test_score_dimension_invalid_bounds(invalid_score):
    """Ensures values outside [0, 10] trigger a value_error."""
    with pytest.raises(ValidationError) as exc_info:
        ScoreDimension(dimension="Communication", score=invalid_score, feedback="Impacted")
        
    errors = exc_info.value.errors()
    assert errors[0]["loc"][0] == "score"
    assert "less_than_equal" in errors[0]["type"] or "greater_than_equal" in errors[0]["type"]


# ==========================================
# Tests for InterviewResponse
# ==========================================

def test_interview_response_success():
    """Verifies complex nested structured outputs map correctly."""
    valid_response_data = {
        "role": "Frontend Developer",
        "question": "What is the virtual DOM?",
        "difficulty": "easy",
        "overall_score": 8,
        "score_breakdown": [
            {"dimension": "Accuracy", "score": 8, "feedback": "Solid answer."},
            {"dimension": "Clarity", "score": 9, "feedback": "Very articulate."}
        ],
        "strengths": ["Clear definitions", "Good examples"],
        "improvements": ["Mention reconciliation"],
        "model_answer": "The virtual DOM is a lightweight representation...",
        "follow_up_questions": ["What is fiber?"],
        "verdict": "strong"
    }
    
    response = InterviewResponse(**valid_response_data)
    
    assert response.overall_score == 8
    assert len(response.score_breakdown) == 2
    assert response.score_breakdown[0].dimension == "Accuracy"
    assert response.verdict == "strong"


@pytest.mark.parametrize("invalid_verdict", ["pass", "fail", "excellent"])
def test_interview_response_invalid_verdict(invalid_verdict):
    """Ensures invalid verdict literal string outputs are rejected."""
    valid_response_data = {
        "role": "Frontend Developer",
        "question": "What is the virtual DOM?",
        "difficulty": "easy",
        "overall_score": 8,
        "score_breakdown": [],
        "strengths": [],
        "improvements": [],
        "model_answer": "Model answer context",
        "follow_up_questions": [],
        "verdict": invalid_verdict  # Injecting bad literal
    }
    
    with pytest.raises(ValidationError) as exc_info:
        InterviewResponse(**valid_response_data)
        
    assert exc_info.value.errors()[0]["loc"][0] == "verdict"
    assert exc_info.value.errors()[0]["type"] == "literal_error"