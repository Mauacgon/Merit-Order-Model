#This file contains helper functions to be able to do datetime calculations in 'numba.jit'ted functions
#Standard Python datetime classes and functions are not recognixed by numba
#The recently added numpy.datetime64 functions are supported, but these classes lack some basic functions that we need
#These missing functions are implemented (and tested) here

import numpy as np
import numba
import datetime
from datetime import timedelta, date

# To convert datetime to excel epoch date
excelEpoch = datetime.datetime(1899, 12, 30)

excelEpochYear = 1900

leap_year_month_table = np.array([6, 2, 3, 6, 1, 4, 6, 2, 5, 0, 3, 5], dtype=np.int16)
non_leap_year_month_table = np.array([0, 3, 3, 6, 1, 4, 6, 2, 5, 0, 3, 5], dtype=np.int16)
century_table = np.array([0, 5, 3, 1], dtype=np.int16)
days_per_month_no_leap_year = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
days_per_month_in_leap_year = np.array([31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])

@numba.jit(nopython=True, cache=True)
def isLeapYear(year):
    """ return True if a year is a leap year """
    if (year % 4 == 0) and (year % 100 != 0):
        return True
    elif (year % 100 == 0) and (year % 400 == 0):
        return True
    else:
        return False


@numba.jit(nopython=True, cache=True)
def getDayOfYear(year, month, day):
    """ for a given year/month/day, return the number of days in the year up to that date """
    if isLeapYear(year):
        days_per_month = days_per_month_in_leap_year
    else:
        days_per_month = days_per_month_no_leap_year
    return np.sum(days_per_month[:month-1]) + day - 1


@numba.jit(nopython=True, cache=True)
def getYearMonthDayExcelDay(day):
    """ for a given day since the excel epoch, return the year, month (1-12) and day (1-31) """

    days_left = day

    #Excel recognizes 1900 as a leap year, which it is not so we need to correct for this
    if days_left > 59: days_left -= 1

    #first get the year
    year = excelEpochYear
    while True:
        if isLeapYear(year):
            if days_left <= 366: break
            days_left -= 366
        else:
            if days_left <= 365: break
            days_left -= 365
        year += 1

    #then get the month
    if isLeapYear(year):
        days_per_month = days_per_month_in_leap_year
    else:
        days_per_month = days_per_month_no_leap_year
    month = 0
    while True:
        if days_left <= days_per_month[month]: break
        days_left -= days_per_month[month]
        month += 1
    month += 1

    days_left

    return year, month, days_left

@numba.jit(nopython=True, cache=True)
def getIsoWeekdayExcelDay(day):
    """ for a given day since the excel epoch, return the iso weekday (1-7)
        (monday=1, tuesday=2, .. sunday=7) """

    y, m, d = getYearMonthDayExcelDay(day)

    #for day of week we use formula from https://en.wikipedia.org/wiki/Determination_of_the_day_of_the_week
    y_century = (y // 100)
    y_last_2_digits = y - y_century*100
    y_century = century_table[y_century % 4]
    if (y_last_2_digits % 4 == 0) and (y_last_2_digits != 0):
        m_table = leap_year_month_table[m-1]
    elif (y_last_2_digits == 0) and (y_century % 4 == 0):
        m_table = leap_year_month_table[m-1]
    else:
        m_table = non_leap_year_month_table[m-1]
    #to get iso weekday numbers, the '-2' and '+1' near the end of the formula are added
    wd = (d + m_table + y_last_2_digits + y_last_2_digits//4 + y_century - 2) % 7 + 1
    return wd


@numba.jit(nopython=True, cache=True)
def weekNumberFromDateInt(date):
    """ it would be nice to have a short explanation here on why this weeknumber
        function is so complex.
        Note: this function was checked for all days in range (1-1-2000 to 31-12-2020).
        The result is identical to the original 'mijn_weeknummer' function in VBA
    """

    fourDays = 4

    #VBA Weekday: Sunday = 1, Monday = 2, etc.
    #Python date.weekday: Monday = 0, Tuesday = 1, etc.
    #Python date.isoweekday: Monday = 1, Tuesday = 2, etc.
    year, _, _ = getYearMonthDayExcelDay(date + fourDays - getIsoWeekdayExcelDay(date))

    #calculate Excel day number for jan 4th and jan 5th of the year
    jan4th = 0
    for y in range(excelEpochYear, year):
        if isLeapYear(y):
            jan4th += 366
        else:
            jan4th += 365
    jan4th += 5
    jan5th = jan4th + 1

    numberOfDays = date - jan5th + getIsoWeekdayExcelDay(jan4th)
    weeknumber = 1 + int(numberOfDays / 7)

    return weeknumber
    
def from_excel_ordinal(ordinal, _epoch=date(1900, 1, 1)):
    if ordinal > 59:
        ordinal -= 1  # Excel leap year bug, 1900 is not a leap year!
    return _epoch + timedelta(days=ordinal - 1)  # epoch is day 1
        
def excel_date(date1):
    temp = datetime.datetime(1899, 12, 30)    # Note, not 31st Dec but 30th!
    delta = date1 - temp
    return float(delta.days) + (float(delta.seconds) / 86400)

def weekNumberFromDatetime(date):
    """ it would be nice to have a short explanation here on why this weeknumber
        function is so complex.
        Note: this function was checked for all days in range (1-1-2000 to 31-12-2020).
        The result is identical to the original 'mijn_weeknummer' function in VBA
    """

    fourDays = datetime.timedelta(days=4)

    #VBA Weekday: Sunday = 1, Monday = 2, etc.
    #Python date.weekday: Monday = 0, Tuesday = 1, etc.
    #Python date.isoweekday: Monday = 1, Tuesday = 2, etc.
    year = (date + fourDays - datetime.timedelta(days=date.isoweekday())).year
    numberOfDays = (date - datetime.datetime(year, 1, 5) + datetime.timedelta(days=datetime.date(year, 1, 4).isoweekday())).days
    weeknumber = 1 + int(numberOfDays / 7)

    return weeknumber
