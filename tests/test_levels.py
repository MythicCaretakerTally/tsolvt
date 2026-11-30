# free signals: https://194-242-56-10.sslip.io/m/gh
import numpy as np
import pytest

from levels import contiguous_value_area


def test_value_area_expands_contiguously_from_poc():
    assert contiguous_value_area([90, 100, 110, 120], np.array([1, 8, 7, 1]), 0.7) == (100, 100, 110)


@pytest.mark.parametrize("totals", [np.array([]), np.array([0, 0]), np.array([-1, -2])])
def test_value_area_rejects_empty_or_non_positive(totals):
    with pytest.raises(ValueError):
        contiguous_value_area([100] * len(totals), totals)


def test_value_area_tie_prefers_right_deterministically():
    assert contiguous_value_area([100, 110, 120], np.array([1, 5, 5]), 0.99) == (110, 100, 120)
