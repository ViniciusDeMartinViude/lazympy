import pytest

from lazympy.app import COMPARISON_COLORS, comparison_line


@pytest.mark.parametrize("state", ["=", "!", "L", "R", "?", "X", "/"])
def test_comparison_color(state):
    line = comparison_line(state, " file[1].py")
    assert line.plain == state + " file[1].py"
    assert len(line.spans) == 1
    span = line.spans[0]
    assert (span.start, span.end, span.style) == (0, 1, COMPARISON_COLORS[state])
