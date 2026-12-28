"""
Tests for afat/helper/time.py.
"""

# Standard Library
from datetime import timedelta

# Django
from django.utils import timezone

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.helper.time import get_time_delta


class TestGetTimeDelta(NoSocketsTestCase):
    """
    Test case for the get_time_delta helper function.
    """

    def test_get_time_delta(self):
        """
        Test helper get_time_delta

        :return:
        :rtype:
        """

        duration = 1812345
        now = timezone.now()
        expires = timedelta(minutes=duration) + now

        total = get_time_delta(then=now, now=expires)
        years = get_time_delta(then=now, now=expires, interval="years")
        days = get_time_delta(then=now, now=expires, interval="days")
        hours = get_time_delta(then=now, now=expires, interval="hours")
        minutes = get_time_delta(then=now, now=expires, interval="minutes")
        seconds = get_time_delta(then=now, now=expires, interval="seconds")

        self.assertEqual(
            first=total, second="3 years, 163 days, 13 hours, 45 minutes and 0 seconds"
        )
        self.assertEqual(first=years, second=3)
        self.assertEqual(first=days, second=1258)
        self.assertEqual(first=hours, second=30205)
        self.assertEqual(first=minutes, second=1812345)
        self.assertEqual(first=seconds, second=108740700)
