#!/usr/bin/env python
u"""
test_leap_seconds.py (08/2020)
"""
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
    assert timescale.time.get_tai_utc(0.0) == 19.0
    assert timescale.time.get_tai_utc(1.2621888e9) == 37.0
    # before the start of the leap second table (1972-01-01)
    assert timescale.time.get_tai_utc(-3.0e8) == 0.0
    # consistent with the count of leap seconds since the GPS epoch
    gps = np.linspace(0, 1.3e9, 101)
    assert np.all(timescale.time.get_tai_utc(gps) ==
        19.0 + timescale.time.count_leap_seconds(gps))

# PURPOSE: create a copy of the leap second file with a new expiration date
def _leap_file(path, expiry_ntp):
    import re
    source = timescale.utilities.get_data_path(['data','leap-seconds.list'])
    contents = source.read_text(encoding='utf8')
    contents = re.sub(r'(?m)^#@\s+\d+', f'#@\t{expiry_ntp:d}', contents)
    path.write_text(contents, encoding='utf8')
    return contents

# NTP seconds for an expired (1995) and a future (2100) expiration date
_expired, _future = 3_000_000_000, 6_311_433_600

# PURPOSE: expired leap second files are only checked once per session
def test_expired_leap_seconds_warns_once(tmp_path, monkeypatch):
    import warnings
    leap_file = tmp_path.joinpath('leap-seconds.list')
    _leap_file(leap_file, _expired)
    monkeypatch.setattr(timescale.time, '_leap_seconds_file', leap_file)
    monkeypatch.setattr(timescale.time, '_leap_seconds_checked', False)
    calls = []
    def unreachable(**kwargs):
        calls.append(kwargs)
        return False
    monkeypatch.setattr(timescale.time, 'update_leap_seconds', unreachable)
    # first call tries to update once and warns
    with pytest.warns(UserWarning, match='expired on 1995'):
        leaps = timescale.time.get_leap_seconds()
    assert len(calls) == 1 and calls[0]['local'] == leap_file
    assert all((v==t) for v,t in zip(get_leaps(), leaps))
    # later calls neither try to update nor warn
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        timescale.time.get_leap_seconds()
        timescale.time.count_leap_seconds(1.3e9)
        timescale.time.get_tai_utc(1.3e9)
    assert len(calls) == 1

# PURPOSE: valid leap second files do not try to update
def test_valid_leap_seconds(tmp_path, monkeypatch):
    import warnings
    leap_file = tmp_path.joinpath('leap-seconds.list')
    _leap_file(leap_file, _future)
    monkeypatch.setattr(timescale.time, '_leap_seconds_file', leap_file)
    monkeypatch.setattr(timescale.time, '_leap_seconds_checked', False)
    def fail(**kwargs):
        raise AssertionError('should not update')
    monkeypatch.setattr(timescale.time, 'update_leap_seconds', fail)
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        timescale.time.get_leap_seconds()

# PURPOSE: mock remote servers for updating leap second files
def _mock_servers(monkeypatch, contents=None):
    import io
    def unreachable(*args, **kwargs):
        raise RuntimeError('unreachable')
    def from_http(*args, **kwargs):
        if contents is None:
            raise RuntimeError('unreachable')
        return io.BytesIO(contents.encode('utf8'))
    monkeypatch.setattr(timescale.utilities, 'check_ftp_connection', unreachable)
    monkeypatch.setattr(timescale.utilities, 'from_ftp', unreachable)
    monkeypatch.setattr(timescale.utilities, 'from_http', from_http)

# PURPOSE: update leap second files only with valid and newer versions
def test_update_leap_seconds_mirrors(tmp_path, monkeypatch):
    leap_file = tmp_path.joinpath('leap-seconds.list')
    original = _leap_file(leap_file, _expired)
    # all servers unreachable: report failure and keep the local file
    _mock_servers(monkeypatch)
    assert not timescale.time.update_leap_seconds(local=leap_file)
    assert leap_file.read_text(encoding='utf8') == original
    # invalid remote file (e.g. an HTML error page): keep the local file
    _mock_servers(monkeypatch, '<html>Service Unavailable</html>')
    assert not timescale.time.update_leap_seconds(local=leap_file)
    assert leap_file.read_text(encoding='utf8') == original
    # newer remote file: replace the local file
    newer = _leap_file(tmp_path.joinpath('newer.list'), _future)
    _mock_servers(monkeypatch, newer)
    assert timescale.time.update_leap_seconds(local=leap_file)
    assert leap_file.read_text(encoding='utf8') == newer
    assert not list(tmp_path.glob('.*.tmp'))
    # older remote file: up to date and keep the local file
    _mock_servers(monkeypatch, original)
    assert timescale.time.update_leap_seconds(local=leap_file)
    assert leap_file.read_text(encoding='utf8') == newer
