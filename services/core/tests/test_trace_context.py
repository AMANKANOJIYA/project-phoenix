import pytest
from opentelemetry import trace
from phoenix_core.modules.intake.consumer import trace_context

TRACE_ID = "2678a7f034611671385d86045b686e8e"
SPAN_ID = "b00684dc9b758aec"


class FakeMessage:
    def __init__(self, headers) -> None:
        self._headers = headers

    def headers(self):
        return self._headers


def test_continues_the_trace_from_the_header():
    message = FakeMessage([("traceparent", f"00-{TRACE_ID}-{SPAN_ID}-01".encode())])

    parent = trace.get_current_span(trace_context(message)).get_span_context()

    assert format(parent.trace_id, "032x") == TRACE_ID
    assert format(parent.span_id, "016x") == SPAN_ID


@pytest.mark.parametrize("headers", [None, [], [("traceparent", None)], [("traceparent", b"junk")]])
def test_missing_or_broken_header_is_not_an_error(headers):
    parent = trace.get_current_span(trace_context(FakeMessage(headers))).get_span_context()

    assert not parent.is_valid
