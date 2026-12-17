#!/usr/bin/env python
u"""
test_leap_seconds.py (08/2020)
"""
import re
import pytest
import timescale.time
import timescale.utilities

# PURPOSE: Define GPS leap seconds
def get_leaps():
    """
    Gets a list of GPS times for when leap seconds occurred
    """
    leaps = [46828800, 78364801, 109900802, 173059203, 252028804, 315187205,
        346723206, 393984007, 425520008, 457056009, 504489610, 551750411,
        599184012, 820108813, 914803214, 1025136015, 1119744016, 1167264017]
    return leaps

# PURPOSE: Count number of leap seconds that have passed for each GPS time
def test_leap_seconds():
    valid_gps_leaps = get_leaps()
    test_gps_leaps = timescale.time.get_leap_seconds()
    assert all((v==t) for v,t in zip(valid_gps_leaps,test_gps_leaps))

# PURPOSE: update leap second file
def test_update_leap_seconds():
    timescale.time.update_leap_seconds(verbose=False, mode=0o775)
    FILE = timescale.utilities.get_data_path(['data','leap-seconds.list'])
    assert FILE.exists()

# PURPOSE: count leap seconds for scalar and array inputs
def test_count_leap_seconds_scalar():
    import numpy as np
    leaps = get_leaps()
    # scalar inputs return scalars
    assert timescale.time.count_leap_seconds(0.0) == 0.0
    assert timescale.time.count_leap_seconds(1.3e9) == 18.0
    assert timescale.time.count_leap_seconds(float(leaps[0])) == 1.0
    assert timescale.time.count_leap_seconds(leaps[0] - 1.0) == 0.0
    # array inputs keep their shape and match scalar outputs
    gps = np.array([[0.0, 1.3e9], [leaps[0], np.nan]])
    output = timescale.time.count_leap_seconds(gps)
    assert output.shape == gps.shape
    assert np.all(output == [[0.0, 18.0], [1.0, 0.0]])

# PURPOSE: TAI-UTC from the full leap second table
def test_tai_utc():
    import numpy as np
    # GPS epoch (1980-01-06) and 2020-01-01
    assert timescale.time._tai_utc_from_gps(0.0) == 19.0
    assert timescale.time._tai_utc_from_gps(1.2621888e9) == 37.0
    # before the start of the leap second table (1972-01-01)
    assert timescale.time._tai_utc_from_gps(-3.0e8) == 0.0
    # consistent with the count of leap seconds since the GPS epoch
    gps = np.linspace(0, 1.3e9, 101)
    assert np.all(timescale.time._tai_utc_from_gps(gps) ==
        19.0 + timescale.time.count_leap_seconds(gps))

# PURPOSE: reject leap second tables with non-finite values
@pytest.mark.parametrize("value", ["nan", "inf"])
def test_leap_seconds_nonfinite(value):
    FILE = timescale.utilities.get_data_path(['data','leap-seconds.list'])
    contents = FILE.read_text(encoding="utf8")
    # bundled table is valid
    timescale.time._leap_seconds_expiry(contents)
    # replace the last TAI-UTC value (37 seconds)
    corrupt = re.sub(r"^(\d+\s+)37(\s)", rf"\g<1>{value}\g<2>",
        contents, flags=re.MULTILINE)
    assert corrupt != contents
    with pytest.raises(ValueError, match="non-finite"):
        timescale.time._leap_seconds_expiry(corrupt)
