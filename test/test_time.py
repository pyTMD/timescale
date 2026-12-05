#!/usr/bin/env python
u"""
test_time.py (09/2020)
Verify time conversion functions
"""
import pytest
import numpy as np
import timescale.time
import timescale.utilities

# parameterize calendar dates
@pytest.mark.parametrize("YEAR", np.random.randint(1992,2020,size=2))
@pytest.mark.parametrize("MONTH", np.random.randint(1,13,size=2))
# PURPOSE: verify forward and backwards time conversions
def test_julian(YEAR,MONTH):
    # days per month in a leap and a standard year
    # only difference is February (29 vs. 28)
    dpm_leap = np.array([31,29,31,30,31,30,31,31,30,31,30,31])
    dpm_stnd = np.array([31,28,31,30,31,30,31,31,30,31,30,31])
    DPM = dpm_stnd if np.mod(YEAR,4) else dpm_leap
    # calculate Modified Julian Day (MJD) from calendar date
    DAY = np.random.randint(1,DPM[MONTH-1]+1)
    HOUR = np.random.randint(0,23+1)
    MINUTE = np.random.randint(0,59+1)
    SECOND = 60.0*np.random.random_sample(1)
    MJD = timescale.time.convert_calendar_dates(YEAR, MONTH, DAY,
        hour=HOUR, minute=MINUTE, second=SECOND,
        epoch=timescale.time._mjd_epoch)
    # convert MJD to calendar date
    JD = np.squeeze(MJD) + 2400000.5
    YY,MM,DD,HH,MN,SS = timescale.time.convert_julian(JD,
        format='tuple', astype=np.float64)
    # assert dates
    assert (YY == YEAR)
    assert (MM == MONTH)
    assert (DD == DAY)
    assert (HH == HOUR)
    assert (MN == MINUTE)
    assert np.isclose(SS, SECOND, atol=1e-2)

# parameterize calendar dates
@pytest.mark.parametrize("YEAR", np.random.randint(1992,2020,size=2))
@pytest.mark.parametrize("MONTH", np.random.randint(1,13,size=2))
# PURPOSE: verify forward and backwards time conversions
def test_decimal_dates(YEAR,MONTH):
    # days per month in a leap and a standard year
    # only difference is February (29 vs. 28)
    dpm_leap = np.array([31,29,31,30,31,30,31,31,30,31,30,31])
    dpm_stnd = np.array([31,28,31,30,31,30,31,31,30,31,30,31])
    DPM = dpm_stnd if np.mod(YEAR,4) else dpm_leap
    assert (np.sum(DPM) == timescale.time.calendar_days(YEAR).sum())
    # calculate Modified Julian Day (MJD) from calendar date
    DAY = np.random.randint(1,DPM[MONTH-1]+1)
    HOUR = np.random.randint(0,23+1)
    MINUTE = np.random.randint(0,59+1)
    SECOND = 60.0*np.random.random_sample(1)
    # calculate year-decimal time
    tdec = timescale.time.convert_calendar_decimal(YEAR, MONTH, day=DAY,
        hour=HOUR, minute=MINUTE, second=SECOND)
    # day of the year 1 = Jan 1, 365 = Dec 31 (std)
    day_temp = np.mod(tdec, 1)*np.sum(DPM)
    DofY = np.floor(day_temp) + 1
    # cumulative sum of the calendar dates
    day_cumulative = np.cumsum(np.concatenate(([0],DPM))) + 1
    # finding which month date is in
    i = np.nonzero((DofY >= day_cumulative[0:-1]) & (DofY < day_cumulative[1:]))
    month_range = np.arange(1,13)
    month = month_range[i]
    # finding day of the month
    day = (DofY - day_cumulative[i]) + 1
    # convert residuals into time (hour, minute and second)
    hour_temp = np.mod(day_temp,1)*24.0
    minute_temp = np.mod(hour_temp,1)*60.0
    second = np.mod(minute_temp,1)*60.0
    # assert dates
    assert (np.floor(tdec) == YEAR)
    assert (month == MONTH)
    assert (day == DAY)
    assert (np.floor(hour_temp) == HOUR)
    assert (np.floor(minute_temp) == MINUTE)
    assert np.isclose(second, SECOND, atol=1e-5)

# PURPOSE: test UNIX time
def test_unix_time():
    # ATLAS Standard Data Epoch
    atlas_sdp_epoch = '2018-01-01 00:00:00'
    UNIX = timescale.utilities.get_unix_time(atlas_sdp_epoch)
    assert (UNIX == 1514764800)
    # check UNIX time conversion with delta times
    output_time = timescale.time.convert_delta_time(UNIX,
        epoch1=timescale.time._unix_epoch, epoch2=atlas_sdp_epoch,
        scale=1.0)
    assert (output_time == 0)

# PURPOSE: test parsing time strings
def test_parse_date_string():
    # time string for Modified Julian Days
    time_string = 'days since 1858-11-17T00:00:00'
    epoch,to_secs = timescale.time.parse_date_string(time_string)
    # check the epoch and the time unit conversion factors
    assert np.all(epoch == [1858,11,17,0,0,0])
    assert (to_secs == 86400.0)
    # time string for ATLAS Standard Data Epoch
    time_string = 'seconds since 2018-01-01T00:00:00'
    epoch,to_secs = timescale.time.parse_date_string(time_string)
    # check the epoch and the time unit conversion factors
    assert np.all(epoch == [2018,1,1,0,0,0])
    assert (to_secs == 1.0)
    # time string for unitless case
    time_string = '2000-01-01T12:00:00'
    epoch,to_secs = timescale.time.parse_date_string(time_string)
    # check the epoch and the time unit conversion factors
    assert np.all(epoch == [2000,1,1,12,0,0])
    assert (to_secs == 0.0)
    # time string for unitless case with a time zone
    time_string = '2000-01-01T12:00:00.000-06:00'
    epoch,to_secs = timescale.time.parse_date_string(time_string)
    # check the epoch and the time unit conversion factors
    assert np.all(epoch == [2000,1,1,18,0,0])
    assert (to_secs == 0.0)

# PURPOSE: test isoformat
def test_isoformat():
    time_string = '2000-01-01'
    output = timescale.utilities.isoformat(time_string)
    validation = '2000-01-01T00:00:00'
    assert output == validation

# PURPOSE: verify forward and backwards delta time conversions
@pytest.mark.parametrize("delta_time", np.random.randint(1,31536000,size=4))
def test_delta_time(delta_time, gps_epoch=1198800018.0):
    # convert to array if single value
    delta_time = np.atleast_1d(delta_time)
    # calculate gps time from delta_time
    gps_seconds = gps_epoch + delta_time
    time_leaps = timescale.time.count_leap_seconds(gps_seconds)
    # compare output delta times with original values
    output_time = timescale.time.convert_delta_time(gps_seconds - time_leaps,
        epoch1=timescale.time._gps_epoch, epoch2=timescale.time._atlas_sdp_epoch,
        scale=1.0)
    assert (delta_time == output_time)
    # compare with original values using string epochs
    output_time = timescale.time.convert_delta_time(gps_seconds - time_leaps,
        epoch1='1980-01-06T00:00:00', epoch2='2018-01-01T00:00:00',
        scale=1.0)
    assert (delta_time == output_time)
    # calculate and compare with timescale values
    GPS = timescale.time.Timescale().from_deltatime(gps_seconds,
        epoch=timescale.time._gps_epoch, standard='GPS')
    output_time = GPS.to_deltatime(timescale.time._atlas_sdp_epoch,
        scale=GPS.day)
    assert np.isclose(delta_time, output_time)

# PURPOSE: test timescale class conversions and constants
def test_timescale():
    # ATLAS Standard Data Epoch
    atlas_sdp_epoch = np.datetime64('2018-01-01T00:00:00')
    # from datetime
    ATLAS = timescale.time.Timescale().from_datetime(atlas_sdp_epoch)
    assert np.all(ATLAS.MJD == 58119)
    assert np.all(ATLAS.tide == 9497)
    assert np.all(ATLAS.gps_week == 1982)
    delta_time_epochs = (ATLAS.to_datetime(unit='us') - atlas_sdp_epoch)
    assert np.all(delta_time_epochs/np.timedelta64(1, 'ns') == 0)
    SHORTCUT = timescale.from_datetime(atlas_sdp_epoch)
    assert np.all(ATLAS.MJD == SHORTCUT.MJD)
    # check year calculations
    assert np.all(ATLAS.year == 2018.0)
    assert np.isclose(ATLAS.nominal_year, 2018.0 + 0.5/365.25)
    # from deltatime
    ATLAS = timescale.time.Timescale().from_deltatime(0, epoch=(2018,1,1))
    assert np.all(ATLAS.MJD == 58119)
    assert np.all(ATLAS.tide == 9497)
    delta_time_epochs = (ATLAS.to_datetime(unit='us') - atlas_sdp_epoch)
    assert np.all(delta_time_epochs/np.timedelta64(1, 'ns') == 0)
    SHORTCUT = timescale.from_deltatime(0, epoch=(2018,1,1))
    assert np.all(ATLAS.MJD == SHORTCUT.MJD)
    # from MJD
    ATLAS = timescale.time.Timescale(MJD=58119)
    assert np.all(ATLAS.utc == 2458119.5)
    assert np.all(ATLAS.tide == 9497)
    assert np.all((ATLAS.MJD - 51544.5) == (ATLAS.utc - 2451545.0))
    SHORTCUT = timescale.from_julian(2458119.5)
    assert np.all(ATLAS.MJD == SHORTCUT.MJD)
    # from MJD hourly array
    delta_time = np.arange(0, 365, 1.0/24.0)
    ATLAS = timescale.time.Timescale(MJD=58119 + delta_time)
    delta_time_epochs = (ATLAS.to_datetime(unit='us') - atlas_sdp_epoch)
    assert np.allclose(delta_time_epochs/np.timedelta64(1, 'D'), delta_time)
    assert np.allclose(ATLAS.to_deltatime(epoch=atlas_sdp_epoch), delta_time)
    assert np.allclose(ATLAS.to_deltatime(epoch='2018-01-01'), delta_time)
    SHORTCUT = timescale.from_julian(2458119.5 + delta_time)
    assert np.allclose(ATLAS.MJD, SHORTCUT.MJD)
    # check constants
    assert (ATLAS.century == 36525.0)
    assert (ATLAS.day == 86400.0)
    assert (ATLAS.turn == 1.0)
    assert (ATLAS.turndeg == 360.0)
    assert (ATLAS.turnasec == 1296000.0)
    assert (ATLAS.deg2asec == 3600.0)
    assert (ATLAS.deg2rad == np.pi/180.0)
    assert (ATLAS.asec2rad == np.pi/648000.0)
    assert (ATLAS.masec2rad == np.pi/0.648e12)

def test_string_formatting():
    """Test that the string representations match expected outputs
    """
    # J2000 epoch
    ts = timescale.from_calendar(2000, 1, 1, 12, 0, 0)
    # default units case is seconds
    exp = f'2000-01-01T12:00:00'
    assert ts.to_string().item() == exp
    # check all numpy datetime compatible units
    exp = {}
    exp['D'] = f'2000-01-01'
    exp['h'] = f'2000-01-01T12'
    exp['m'] = f'2000-01-01T12:00'
    exp['s'] = f'2000-01-01T12:00:00'
    exp['ms'] = f'2000-01-01T12:00:00.000'
    exp['us'] = f'2000-01-01T12:00:00.000000'
    for key, val in exp.items():
        assert ts.to_string(unit=key).item() == val
    # check strftime formatting
    exp = f'2000.01.01'
    assert ts.strftime(r'%Y.%m.%d').item() == exp
    exp = f'2000-01-01T12:00:00.000000'
    assert ts.strftime(r'%Y-%m-%dT%H:%M:%S.%f').item() == exp
    exp = f'Sat Jan 01 2000'
    assert ts.strftime(r'%a %b %d %Y').item() == exp
    
def test_earth_rotation_angle():
    """Test that the Earth rotation angle (ERA) matches expected outputs
    """
    # create timescale from modified Julian dates
    ts = timescale.time.Timescale(MJD=55414.0)
    # expected earth rotation angle as fraction of a turn
    expected = 0.8730204642501604
    assert np.isclose(360.0*expected, ts.era).all()

def test_from_range():
    """Test that from_range functions produce expected outputs
    """
    ts = timescale.from_range('2020-01-01','2020-02-01',1,'D')
    exp = 58849 + np.arange(32)
    assert np.all(ts.MJD == exp) 
    ts = timescale.from_range('2020-01-01','2020-02-01',1,'D',endpoint=False)
    exp = 58849 + np.arange(31)
    assert np.all(ts.MJD == exp) 

def test_gps_week():
    """Test that the GPS week matches expected outputs
    """
    ts = timescale.from_range('2006-01-01','2006-12-31',7)
    exp = np.arange(1356, 1408 + 1)
    assert np.all(ts.gps_week == exp) 
    ts = timescale.from_range('2017-01-01','2017-12-31',7)
    exp = np.arange(1930, 1982 + 1)
    assert np.all(ts.gps_week == exp) 
    ts = timescale.from_range('2018-01-01','2018-12-31',7)
    exp = np.arange(1982, 2034 + 1)
    assert np.all(ts.gps_week == exp) 
    ts = timescale.from_range('2019-01-01','2019-12-31',7)
    exp = np.arange(2034, 2086 + 1)
    assert np.all(ts.gps_week == exp) 

def test_greenwich():
    """Test approximations of Greenwich Hour Angle in degrees
    using Meeus approximation and calculation within timescale
    """
    # create timescale from modified Julian dates
    ts = timescale.time.Timescale(MJD=55414.0)
    # Meeus approximation
    hour_angle = 280.46061837504 + 360.9856473662862*(ts.T*36525.0)
    GHA = np.mod(hour_angle, 360.0)
    # compare with timescale calculation
    assert np.isclose(GHA, ts.gha)

def test_sidereal():
    """Test that the sidereal time matches expected outputs
    """
    # create timescale from modified Julian dates
    ts = timescale.time.Timescale(MJD=55414.0)
    # expected sidereal time in hours
    expected = 20.96154017401333
    assert np.isclose(expected, 24.0*ts.st).all()

def test_besselian():
    """Test that the Besselian year matches expected outputs
    """
    # Besselian years
    B = np.array([1900.0, 1950.0, 2000.0])
    # create timescale from Besselian year
    ts = timescale.from_besselian(B)
    # expected Julian date for Besselian year 1900
    # from table 1 of Lieske (1979)
    expected = np.array([2415020.31352, 2433282.42345905, 2451544.5333981])
    assert np.isclose(expected, ts.utc).all()
    # check Besselian year
    assert np.isclose(ts.B, B).all()
    # check inverse conversions
    JD = np.array([2415020.0, 2433282.5, 2451545.0])
    ts = timescale.from_julian(JD)
    # check Besselian year from Julian date
    # from table 1 of Lieske (1979)
    expected = np.array([1899.999142, 1950.00021, 2000.001278])
    assert np.isclose(expected, ts.B).all()

def test_epochs():
    """Test that the epoch conversions match expected outputs
    """
    # Modified Julian Day (MJD)
    assert np.isclose(timescale.time._jd_mjd, 2400000.5)
    # Network Time Protocol
    mjd_ntp = timescale.time.convert_calendar_dates(
        *timescale.time._ntp_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_ntp, timescale.time._mjd_ntp)
    # CNES Julian Days
    mjd_cnes = timescale.time.convert_calendar_dates(
        *timescale.time._cnes_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_cnes, timescale.time._mjd_cnes)
    # UNIX time
    mjd_unix = timescale.time.convert_calendar_dates(
        *timescale.time._unix_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_unix, timescale.time._mjd_unix)
    # GPS time
    mjd_gps = timescale.time.convert_calendar_dates(
        *timescale.time._gps_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_gps, timescale.time._mjd_gps)
    # Tide time (1992-01-01)
    mjd_tide = timescale.time.convert_calendar_dates(
        *timescale.time._tide_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_tide, timescale.time._mjd_tide)
    assert np.isclose(timescale.time._mjd_tide, 48622.0)
    # J2000 time
    mjd_j2000 = timescale.time.convert_calendar_dates(
        *timescale.time._j2000_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_j2000, timescale.time._mjd_j2000)
    _jd_j2000 = timescale.time._jd_mjd + timescale.time._mjd_j2000
    assert np.isclose(_jd_j2000, 2451545.0)
    # ICESat-2 ATLAS Standard Data Product (ATLAS-SDP) epoch
    mjd_atlas_sdp = timescale.time.convert_calendar_dates(
        *timescale.time._atlas_sdp_epoch,
        epoch=timescale.time._mjd_epoch)
    assert np.isclose(mjd_atlas_sdp, timescale.time._mjd_atlas_sdp)
    atlas_sdp_leaps = 18
    atlas_sdp_gps_epoch = 86400*(timescale.time._mjd_atlas_sdp -
        timescale.time._mjd_gps) + atlas_sdp_leaps
    assert np.isclose(atlas_sdp_gps_epoch, 1198800018)

# PURPOSE: update delta time files and values
def test_update_delta_time(username, password):
    timescale.time.merge_delta_time(username=username, password=password)
    # confirm delta time files
    delta_time_files = []
    delta_time_files.append('historic_deltat.data')
    delta_time_files.append('deltat.data')
    delta_time_files.append('iers_deltat.data')
    delta_time_files.append('merged_deltat.data')
    for FILE in delta_time_files:
        assert timescale.utilities.get_data_path(['data',FILE]).exists()

# PURPOSE: TAI and LORAN delta times with epochs prior to 1980
@pytest.mark.parametrize("standard", ["TAI", "LORAN"])
def test_tai_loran_epochs(standard):
    # UTC 2020-01-01T00:00:00 (TAI-UTC = 37 seconds)
    expected = timescale.from_calendar(2020, 1, 1)
    # elapsed seconds since 1958-01-01 (when TAI-UTC was 0)
    epoch = (1958, 1, 1, 0, 0, 0)
    days = expected.MJD - timescale.time.convert_calendar_dates(1958, 1, 1,
        epoch=timescale.time._mjd_epoch)
    delta_time = days*86400.0 + 37.0
    ts = timescale.from_deltatime(delta_time, epoch=epoch, standard=standard)
    assert np.isclose((ts.MJD - expected.MJD)*86400.0, 0.0, atol=1e-4)
    # epochs after 1980 are unchanged: 2000-01-01 to 2020-01-01 (5 leaps)
    epoch = (2000, 1, 1, 0, 0, 0)
    days = expected.MJD - timescale.time.convert_calendar_dates(2000, 1, 1,
        epoch=timescale.time._mjd_epoch)
    ts = timescale.from_deltatime(days*86400.0 + 5.0, epoch=epoch,
        standard=standard)
    assert np.isclose((ts.MJD - expected.MJD)*86400.0, 0.0, atol=1e-4)

# PURPOSE: GPS, TAI and LORAN delta times from epochs at leap seconds
@pytest.mark.parametrize("standard", ["GPS", "TAI", "LORAN"])
@pytest.mark.parametrize("year", [1972, 1973, 1981, 2017])
def test_leap_second_epochs(standard, year):
    # GPS time only counts leap seconds after 1980-01-06
    if (standard == "GPS") and (year < 1980):
        pytest.skip("no GPS leap seconds before 1980")
    # epochs at the start of a year with a leap second at the start
    # (or at the start of the leap second table for 1972)
    month = 7 if (year == 1981) else 1
    epoch = (year, month, 1, 0, 0, 0)
    start = timescale.from_calendar(year, month, 1)
    # no leap seconds occur within the next 60 seconds
    delta_time = np.array([0.0, 30.0, 40.0, 60.0])
    ts = timescale.from_deltatime(delta_time, epoch=epoch, standard=standard)
    elapsed = (ts.MJD - start.MJD)*86400.0
    assert np.allclose(elapsed, delta_time, atol=1e-4)
    # one leap second occurs within the six months before the epoch
    days = start.MJD - timescale.time.convert_calendar_dates(
        year - 1 if (month == 1) else year, 7 if (month == 1) else 1, 1,
        epoch=timescale.time._mjd_epoch)
    if (standard != "GPS") and (year == 1972):
        # the first table entry is not a leap second (TAI-UTC = 10 s)
        pytest.skip("start of the leap second table")
    ts = timescale.from_deltatime(-days*86400.0 - 1.0, epoch=epoch,
        standard=standard)
    expected = start.MJD - days
    assert np.isclose((ts.MJD - expected)*86400.0, 0.0, atol=1e-4)

# PURPOSE: TT, TAI-UTC, GPS-UTC and UT1-UTC from UTC
def test_terrestrial_time():
    day = 86400.0
    # 2020-01-01: TAI-UTC = 37 s, so TT-UTC = 69.184 s
    ts = timescale.from_calendar(np.array([2020.0]), 1, 1)
    assert np.allclose((ts.tt - ts.utc)*day, 69.184, atol=1e-4)
    assert np.all(ts.tai_utc == 37.0) and np.all(ts.gps_utc == 18.0)
    assert np.all(ts.loran_utc == 27.0)
    # UT1 is consistent with TT and the delta time (TT-UT1)
    assert np.allclose((ts.tt - ts.ut1)*day, ts.tt_ut1*day, atol=1e-4)
    assert np.all(np.abs(ts.ut1_utc) < 0.9)
    # one second before and after the 2016-12-31 leap second
    ts = timescale.from_calendar(np.array([2016.0, 2017.0]),
        np.array([12.0, 1.0]), np.array([31.0, 1.0]),
        hour=np.array([23.0, 0.0]), minute=np.array([59.0, 0.0]),
        second=np.array([59.0, 1.0]))
    assert np.all(ts.tai_utc == [36.0, 37.0])
    assert np.all(ts.gps_utc == [17.0, 18.0])
    assert np.allclose((ts.tt - ts.utc)*day, [68.184, 69.184], atol=1e-4)
    # UT1-UTC jumps by one second across the leap second
    assert np.allclose(np.diff(ts.ut1_utc), 1.0, atol=0.01)
    # before 1972: UT1 is approximated as UTC and TT as UTC + (TT-UT1)
    ts = timescale.from_calendar(np.array([1965.0, 1900.0]), 1, 1)
    assert np.all(ts.tai_utc == 0.0) and np.all(ts.gps_utc == 0.0)
    assert np.all(ts.ut1_utc == 0.0)
    assert np.allclose(ts.ut1, ts.utc)
    assert np.allclose(ts.tt - ts.utc, ts.tt_ut1)
    # scalar inputs keep their original output shapes
    ts = timescale.time.Timescale(MJD=58849.0)
    assert np.ndim(ts.tt) == 0
    assert np.shape(ts.tai_utc) == (1,) and np.shape(ts.ut1_utc) == (1,)
    assert np.shape(ts.gps_utc) == (1,)
