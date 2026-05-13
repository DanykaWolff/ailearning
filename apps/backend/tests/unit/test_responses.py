from app.core.responses import error_response, success_response


def test_success_response_uses_current_trace_id() -> None:
    response = success_response({"ok": True})

    assert response.code == 0
    assert response.msg == "success"
    assert response.data == {"ok": True}
    assert response.trace_id == "test-trace"


def test_error_response_uses_current_trace_id() -> None:
    response = error_response(code=40000, msg="failed")

    assert response.code == 40000
    assert response.msg == "failed"
    assert response.trace_id == "test-trace"
