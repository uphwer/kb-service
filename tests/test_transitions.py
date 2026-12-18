import pytest

from app.errors import AppError
from app.services.pages import check_transition


def test_transitions():
    check_transition("draft", "published")
    with pytest.raises(AppError):
        check_transition("archived", "published")
