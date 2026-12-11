import pytest

from app.services.submissions import InvalidSubmission, clean_data

FIELDS = [
    {"name": "email", "label": "Email", "type": "email", "required": True},
    {"name": "message", "label": "Message", "type": "textarea", "required": False},
]


def test_valid_data_is_cleaned():
    assert clean_data(FIELDS, {"email": " a@b.co ", "message": ""}) == {"email": "a@b.co"}


@pytest.mark.parametrize("data", [
    {},
    {"email": "not-an-email"},
    {"email": "a@b.co", "evil": "x"},
    {"email": "a@b.co", "message": "x" * 2001},
])
def test_invalid_data_is_rejected(data):
    with pytest.raises(InvalidSubmission):
        clean_data(FIELDS, data)