import pytest

from app.core.trace import set_trace_id


@pytest.fixture(autouse=True)
def reset_trace_id() -> None:
    set_trace_id("test-trace")
