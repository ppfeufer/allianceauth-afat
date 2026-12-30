"""
Test the statistics views for the AFAT application.
"""

# Standard Library
import csv
import datetime as dt
import io
from http import HTTPStatus
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# Third Party
from eve_sde.models import ItemType

# Django
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import reverse

# Alliance Auth
from allianceauth.eveonline.models import EveCharacter
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.models import Fat, FatLink
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id
from afat.views import statistics as statistics_module
from afat.views.statistics import _calculate_year_stats

MODULE_PATH = "afat.views.statistics"


def response_content_to_str(response) -> str:
    """
    Convert response content to string

    :param response:
    :type response:
    :return:
    :rtype:
    """

    return response.content.decode(response.charset)


class TestStatistics(NoSocketsTestCase):
    """
    Test the statistics views
    """

    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        self.user_without_access = AuthUtils.create_user(username="William_Riker")
        self.character_1101 = EveCharacter.objects.create(
            character_id=random_id(),
            character_name="Q",
            corporation_id=2101,
            corporation_name="Q Continuum",
            corporation_ticker="LXC",
            alliance_id=3101,
            alliance_name="Q Continuum",
        )
        self.character_1001 = AuthUtils.add_main_character_2(
            user=self.user_without_access,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_without_access, character=self.character_1001, is_main=True
        )

        self.user_with_basic_access = AuthUtils.create_user(username="Jean_Luc_Picard")
        self.character_1002 = AuthUtils.add_main_character_2(
            user=self.user_with_basic_access,
            name="Jean Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_basic_access,
            character=self.character_1002,
            is_main=True,
        )
        self.user_with_basic_access = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.basic_access"],
            user=self.user_with_basic_access,
            disconnect_signals=True,
        )

        add_character_to_user(
            user=self.user_with_basic_access, character=self.character_1101
        )

        self.user_with_manage_afat = AuthUtils.create_user(username="Benjamin_Sisko")
        self.character_1003 = AuthUtils.add_main_character_2(
            user=self.user_with_manage_afat,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2002,
            corp_name="Sisko's Creole Kitchen",
            corp_ticker="WYF",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_manage_afat, character=self.character_1003, is_main=True
        )
        self.user_with_manage_afat = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.basic_access", "afat.manage_afat"],
            user=self.user_with_manage_afat,
            disconnect_signals=True,
        )

        self.user_with_stats_corporation_other = AuthUtils.create_user(
            username="Beverly_Crusher"
        )
        self.character_1004 = AuthUtils.add_main_character_2(
            user=self.user_with_stats_corporation_other,
            name="Beverly Crusher",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_stats_corporation_other,
            character=self.character_1004,
            is_main=True,
        )
        self.user_with_stats_corporation_other = (
            AuthUtils.add_permissions_to_user_by_name(
                perms=["afat.basic_access", "afat.stats_corporation_other"],
                user=self.user_with_stats_corporation_other,
                disconnect_signals=True,
            )
        )

        self.user_with_stats_corporation_own = AuthUtils.create_user(
            username="Deanna_Troi"
        )
        self.character_1005 = AuthUtils.add_main_character_2(
            user=self.user_with_stats_corporation_own,
            name="Deanna Troi",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_stats_corporation_own,
            character=self.character_1005,
            is_main=True,
        )
        self.user_with_stats_corporation_own = (
            AuthUtils.add_permissions_to_user_by_name(
                perms=["afat.basic_access", "afat.stats_corporation_own"],
                user=self.user_with_stats_corporation_own,
                disconnect_signals=True,
            )
        )

        # Generate some FAT links and FATs
        afat_link_april_1 = FatLink.objects.create(
            fleet="April Fleet 1",
            hash="1231",
            creator=self.user_with_basic_access,
            character=self.character_1001,
            created=dt.datetime(year=2020, month=4, day=1, tzinfo=dt.timezone.utc),
        )
        afat_link_april_2 = FatLink.objects.create(
            fleet="April Fleet 2",
            hash="1232",
            creator=self.user_with_basic_access,
            character=self.character_1001,
            created=dt.datetime(year=2020, month=4, day=15, tzinfo=dt.timezone.utc),
        )
        afat_link_september = FatLink.objects.create(
            fleet="September Fleet",
            hash="1233",
            creator=self.user_with_basic_access,
            character=self.character_1001,
            created=dt.datetime(year=2020, month=9, day=1, tzinfo=dt.timezone.utc),
        )
        # Ensure SDE ItemType instances exist and assign them to the Fat.ship FK
        omen = ItemType.objects.get_or_create(
            id=7001, defaults={"name": "Omen", "published": 1}
        )[0]
        thorax = ItemType.objects.get_or_create(
            id=7002, defaults={"name": "Thorax", "published": 1}
        )[0]
        guardian = ItemType.objects.get_or_create(
            id=7003, defaults={"name": "Guardian", "published": 1}
        )[0]

        Fat.objects.create(
            character=self.character_1101,
            fatlink=afat_link_april_1,
            shiptype="Omen",
            ship=omen,
        )
        Fat.objects.create(
            character=self.character_1001,
            fatlink=afat_link_april_1,
            shiptype="Omen",
            ship=omen,
        )
        Fat.objects.create(
            character=self.character_1002,
            fatlink=afat_link_april_1,
            shiptype="Omen",
            ship=omen,
        )
        Fat.objects.create(
            character=self.character_1003,
            fatlink=afat_link_april_1,
            shiptype="Omen",
            ship=omen,
            corporation_eve_id=2002,
            alliance_eve_id=3001,
        )
        Fat.objects.create(
            character=self.character_1004,
            fatlink=afat_link_april_1,
            shiptype="Omen",
            ship=omen,
        )
        Fat.objects.create(
            character=self.character_1005,
            fatlink=afat_link_april_1,
            shiptype="Omen",
            ship=omen,
        )

        Fat.objects.create(
            character=self.character_1101,
            fatlink=afat_link_april_2,
            shiptype="Omen",
            ship=omen,
        )
        Fat.objects.create(
            character=self.character_1004,
            fatlink=afat_link_april_2,
            shiptype="Thorax",
            ship=thorax,
        )
        Fat.objects.create(
            character=self.character_1002,
            fatlink=afat_link_april_2,
            shiptype="Thorax",
            ship=thorax,
        )
        Fat.objects.create(
            character=self.character_1003,
            fatlink=afat_link_april_2,
            shiptype="Omen",
            ship=omen,
            corporation_eve_id=2002,
            alliance_eve_id=3001,
        )

        Fat.objects.create(
            character=self.character_1001,
            fatlink=afat_link_september,
            shiptype="Omen",
            ship=omen,
        )
        Fat.objects.create(
            character=self.character_1004,
            fatlink=afat_link_september,
            shiptype="Guardian",
            ship=guardian,
        )
        Fat.objects.create(
            character=self.character_1005,
            fatlink=afat_link_september,
            shiptype="Omen",
            ship=omen,
        )

    def test_should_only_show_my_chars_and_only_those_with_fat_links(self):
        """
        Test that the overview page only shows the characters of the user that have FAT links.

        :return:
        :rtype:
        """

        result = _calculate_year_stats(
            request=SimpleNamespace(user=self.user_with_basic_access), year=2020
        )

        self.assertDictEqual(
            d1=result,
            d2={
                "total": {4: 4},
                "characters": [
                    ("Jean Luc Picard", {4: 2}, self.character_1002.character_id),
                    ("Q", {4: 2}, self.character_1101.character_id),
                ],
            },
        )

    def test_should_show_statistics_dashboard(self):
        """
        Test should show statistics dashboard

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(viewname="afat:statistics_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_statistics_dashboard_for_year(self):
        """
        Test should show statistics dashboard for year

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(viewname="afat:statistics_overview", kwargs={"year": 2020})
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_statistics_dashboard_for_user_with_stats_corporation_other(
        self,
    ):
        """
        Test should show statistics dashboard for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(viewname="afat:statistics_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_statistics_dashboard_for_user_with_stats_corporation_own(self):
        """
        Test should show statistics dashboard for user with stats_corporation_own

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_own)

        url = reverse(viewname="afat:statistics_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_not_show_statistics_dashboard_for_user_without_access(self):
        """
        Test should not show statistics dashboard for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_without_access)

        url = reverse(viewname="afat:statistics_overview")
        res = self.client.get(path=url)

        self.assertNotEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(
            first=res.url,
            second="/account/login/?next=/fleet-activity-tracking/statistics/",
        )

    def test_should_show_own_character_stats(self):
        """
        Test should show own character stats

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(
            viewname="afat:statistics_character",
            kwargs={
                "charid": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_other_character_stats_for_user_with_stats_corporation_own(
        self,
    ):
        """
        Test should show other character stats for user with stats_corporation_own

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_own)

        url = reverse(
            viewname="afat:statistics_character",
            kwargs={
                "charid": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_other_character_stats_for_user_with_stats_corporation_other(
        self,
    ):
        """
        Test should show other character stats for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_character",
            kwargs={
                "charid": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_other_character_stats_for_user_with_manage_afat(self):
        """
        Test should show other character stats for user with manage_afat

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(
            viewname="afat:statistics_character",
            kwargs={
                "charid": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_not_show_other_character_stats_for_user(self):
        """
        Test should not show other character stats for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(
            viewname="afat:statistics_character",
            kwargs={
                "charid": self.user_with_stats_corporation_other.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)

    def test_should_show_own_corp_stats_for_user_with_stats_corporation_own(self):
        """
        Test should show own corp stats for user with stats_corporation_own

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_own)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={
                "corpid": self.user_with_stats_corporation_own.profile.main_character.corporation_id
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_other_corp_stats_for_user_with_stats_corporation_other(self):
        """
        Test should show other corp stats for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={
                "corpid": self.user_with_basic_access.profile.main_character.corporation_id
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_other_corp_stats_for_user_with_manage_afat(self):
        """
        Test should show other corp stats for user with manage_afat

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={
                "corpid": self.user_with_basic_access.profile.main_character.corporation_id
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_not_show_own_corp_stats_for_user(self):
        """
        Test should not show own corp stats for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={
                "corpid": self.user_with_basic_access.profile.main_character.corporation_id
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)

    def test_should_not_show_other_corp_stats_for_user(self):
        """
        Test should not show other corp stats for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={
                "corpid": self.user_with_stats_corporation_other.profile.main_character.corporation_id
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)

    def test_should_show_all_corp_stats_for_user_with_stats_corporation_other(self):
        """
        Test should show all corp stats for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={"corpid": 2002, "year": 2020},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_all_corp_stats_with_month_for_user_with_stats_corporation_other(
        self,
    ):
        """
        Test should show all corp stats with month for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={"corpid": 2002, "year": 2020, "month": 4},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

        data_stacked = res.context["data_stacked"]
        character_names = data_stacked[0]
        ship_counts = {
            ship_name: counts[0] for ship_name, _color, counts in data_stacked[1]
        }

        self.assertEqual(first=character_names, second=["Benjamin Sisko"])
        self.assertEqual(first=ship_counts, second={"Omen": 2})

    def test_should_not_show_all_corp_stats_for_user_with_stats_corporation_own(self):
        """
        Test should not show all corp stats for user with stats_corporation_own

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_own)

        url = reverse(viewname="afat:statistics_corporation", kwargs={"corpid": 2002})
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=res.url, second="/fleet-activity-tracking/")

    def test_should_show_all_alliance_stats_with_for_user_with_stats_corporation_other(
        self,
    ):
        """
        Test should show all alliance stats for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_all_alliance_stats_with_for_user_with_manage_afat(
        self,
    ):
        """
        Test should show all alliance stats for user with manage_afat

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_all_alliance_stats_with_year_for_user_with_stats_corporation_other(
        self,
    ):
        """
        Test should show all alliance stats with year for user with stats_corporation_other

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001, "year": 2020},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_all_alliance_stats_with_year_for_user_with_manage_afat(
        self,
    ):
        """
        Test should show all alliance stats with year for user with manage_afat

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001, "year": 2020},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_all_alliance_stats_with_month_for_user_with_stats_corporation_other(
        self,
    ):
        """
        Test should show all alliance stats with month for user with stats_corporation_other

        :return:
        """

        # given
        self.client.force_login(user=self.user_with_stats_corporation_other)

        # when
        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001, "year": 2020, "month": 4},
        )
        res = self.client.get(path=url)

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_all_alliance_stats_with_month_for_user_with_manage_afat(
        self,
    ):
        """
        Test should show all alliance stats with month for user with manage_afat

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001, "year": 2020, "month": 4},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_not_show_all_alliance_stats_for_user(
        self,
    ):
        """
        Test should not show all alliance stats for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(
            viewname="afat:statistics_alliance",
            kwargs={"allianceid": 3001},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)

    def test_should_show_main_details_for_user_with_manage_perms(self):
        """
        Test that a user with the required permissions can access the view

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(
            viewname="afat:statistics_ajax_get_monthly_fats_for_main_character",
            kwargs={
                "corporation_id": self.user_with_basic_access.profile.main_character.corporation_id,
                "character_id": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_main_details_for_user_with_corporation_other_perms(self):
        """
        Test that a user with the required permissions can access the view (corporation_other)

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_ajax_get_monthly_fats_for_main_character",
            kwargs={
                "corporation_id": self.user_with_basic_access.profile.main_character.corporation_id,
                "character_id": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_not_show_main_details_for_user_without_perms(self):
        """
        Test that a user without the required permissions cannot access the view

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(
            viewname="afat:statistics_ajax_get_monthly_fats_for_main_character",
            kwargs={
                "corporation_id": self.user_with_basic_access.profile.main_character.corporation_id,
                "character_id": self.user_with_basic_access.profile.main_character.character_id,
                "year": 2020,
                "month": 4,
            },
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(
            first=response_content_to_str(response=res),
            second="",
        )

    @patch(MODULE_PATH + ".user_has_any_perms", return_value=False)
    @patch(MODULE_PATH + ".EveCharacter.objects.get")
    def test_should_return_empty_json_when_corporation_differs_and_user_lacks_perms(
        self, mock_get_character, _mock_user_has_any_perms
    ):
        """
        Test that the view returns an empty JSON response when the requester is from
        another corporation and has no permission to view other corps.

        :return:
        :rtype:
        """

        request = RequestFactory().get(path="/dummy")
        request.user = self.user_with_basic_access

        mock_get_character.return_value = MagicMock(corporation_id=999999)

        response = statistics_module.ajax_get_monthly_fats_for_main_character.__wrapped__.__wrapped__(
            request=request,
            corporation_id=999999,
            character_id=123456,
            year=2020,
            month=4,
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response_content_to_str(response=response), second='""')

    @patch(MODULE_PATH + ".render")
    @patch(MODULE_PATH + ".Fat.objects.filter")
    @patch(MODULE_PATH + ".get_or_create_corporation_info")
    def test_should_set_month_average_to_zero_when_corporation_has_no_members(
        self, mock_get_corp, mock_fat_filter, mock_render
    ):
        """
        Test that the view sets the month average to zero when the corporation has no members.

        :param mock_get_corp:
        :param mock_fat_filter:
        :param mock_render:
        :return:
        """

        mock_get_corp.return_value = MagicMock(
            corporation_name="Zero Member Corp", member_count=0
        )

        mock_values = MagicMock()
        mock_values.annotate.return_value = [
            {"fatlink__created__month": 4, "fat_count": 3}
        ]
        mock_fat_filter.return_value.values.return_value = mock_values

        mock_render.return_value = HttpResponse("ok")

        self.client.force_login(user=self.user_with_stats_corporation_other)

        response = self.client.get(
            path=reverse(
                viewname="afat:statistics_corporation",
                kwargs={"corpid": 999999, "year": 2020},
            )
        )

        context = mock_render.call_args.kwargs["context"]

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=context["months"], second=[(4, 3, 0)])

    @patch(MODULE_PATH + ".get_main_character_from_evecharacter", return_value=None)
    def test_should_not_add_main_character_when_main_character_is_missing(
        self, _mock_get_main_character
    ):
        """
        Test that the view does not add a main character to the context when the main character is missing.

        :param _mock_get_main_character:
        :return:
        """

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={"corpid": 2002, "year": 2020, "month": 4},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=res.context["main_chars"], second={})

    @patch(MODULE_PATH + ".EveCharacter.objects.filter")
    @patch(MODULE_PATH + ".get_main_character_from_evecharacter")
    def test_should_accumulate_fats_for_existing_main_character(
        self, mock_get_main_character, mock_character_filter
    ):
        """
        Test that the view accumulates FATs for an existing main character.

        :param mock_get_main_character:
        :param mock_character_filter:
        :return:
        """

        main_character = MagicMock(
            character_id=9999,
            character_name="Main Character",
            corporation_id=2002,
            corporation_name="Sisko's Creole Kitchen",
        )
        mock_get_main_character.return_value = main_character
        mock_character_filter.return_value.select_related.return_value = [
            self.character_1003,
            self.character_1004,
        ]

        self.client.force_login(user=self.user_with_stats_corporation_other)

        url = reverse(
            viewname="afat:statistics_corporation",
            kwargs={"corpid": 2002, "year": 2020, "month": 4},
        )
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertEqual(
            first=res.context["main_chars"][9999]["fats"],
            second=2,
        )

    @patch(MODULE_PATH + ".EveCorporationInfo.objects.filter", return_value=[])
    @patch(MODULE_PATH + ".get_average_fats_by_corporations", return_value=[])
    @patch(MODULE_PATH + ".get_fats_per_hour", return_value=[])
    @patch(MODULE_PATH + ".get_fat_per_weekday", return_value=[])
    @patch(MODULE_PATH + ".render", return_value=HttpResponse("ok"))
    @patch(MODULE_PATH + ".get_or_create_alliance_info")
    @patch(MODULE_PATH + ".Fat.objects.filter")
    def test_should_replace_none_ship_with_unknown_in_alliance_statistics(
        self,
        mock_fat_filter,
        mock_get_alliance,
        _mock_render,
        _mock_weekday,
        _mock_hour,
        _mock_average,
        _mock_corporations,
    ):
        """
        Test that the view replaces None ship with "Unknown" in alliance statistics.

        :param mock_fat_filter:
        :param mock_get_alliance:
        :param _mock_render:
        :param _mock_weekday:
        :param _mock_hour:
        :param _mock_average:
        :param _mock_corporations:
        :return:
        """

        mock_get_alliance.return_value = MagicMock(alliance_name="Test Alliance")

        fake_fat = MagicMock()
        fake_fat.ship.name = None
        fake_fat.character.corporation_name = "Test Corporation"

        mock_queryset = MagicMock()
        mock_queryset.__iter__.return_value = iter([fake_fat])
        mock_queryset.values.return_value.annotate.return_value = []
        mock_fat_filter.return_value = mock_queryset

        self.client.force_login(user=self.user_with_stats_corporation_other)

        response = self.client.get(
            path=reverse(
                viewname="afat:statistics_alliance",
                kwargs={"allianceid": 3001, "year": 2020, "month": 4},
            )
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        context = _mock_render.call_args.kwargs["context"]
        self.assertEqual(first=context["data_stacked"][0], second=["Test Corporation"])
        self.assertEqual(first=context["data_stacked"][1][0][0], second="Unknown")

    def test_should_export_member_fats_as_csv_for_other_corporation(self):
        """
        Test that a user with the required permissions can export member FATs as CSV for another corporation.

        :return:
        """

        request = RequestFactory().get(path="/dummy")
        request.user = self.user_with_stats_corporation_other

        response = (
            statistics_module.corporation_member_fats_csv.__wrapped__.__wrapped__(
                request=request,
                corpid=2002,
                year=2020,
                month=4,
            )
        )

        rows = list(csv.reader(io.StringIO(response_content_to_str(response=response))))

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response["Content-Type"], second="text/csv")
        self.assertEqual(
            first=response["Content-Disposition"],
            second='attachment; filename="sisko-s-creole-kitchen-member-fats-2020-4.csv"',
        )
        self.assertEqual(
            first=[field.strip() for field in rows[0]],
            second=[
                "Main Character",
                "Main Corporation",
                "Alt",
                "Alt Corporation",
                "FAT Count",
            ],
        )
        self.assertEqual(
            first=[field.strip() for field in rows[1]],
            second=[
                "Benjamin Sisko",
                "Sisko's Creole Kitchen",
                "Benjamin Sisko",
                "Sisko's Creole Kitchen",
                "2",
            ],
        )

    def test_should_include_alternate_characters_owned_by_corporation_members(self):
        """
        Test that the CSV export includes alternate characters owned by corporation members.

        :return:
        """

        request = RequestFactory().get(path="/dummy")
        request.user = self.user_with_stats_corporation_other

        response = (
            statistics_module.corporation_member_fats_csv.__wrapped__.__wrapped__(
                request=request,
                corpid=2001,
                year=2020,
                month=4,
            )
        )

        rows = list(csv.reader(io.StringIO(response_content_to_str(response=response))))
        data_rows = [[field.strip() for field in row] for row in rows[1:]]

        self.assertIn(
            member=["Jean Luc Picard", "Starfleet Command", "Q", "Q Continuum", "2"],
            container=data_rows,
        )

    def test_should_allow_own_corporation_member_to_export_member_fats(self):
        """
        Test that a user with the required permissions can export member FATs as CSV for their own corporation.

        :return:
        """

        request = RequestFactory().get(path="/dummy")
        request.user = self.user_with_stats_corporation_own

        response = (
            statistics_module.corporation_member_fats_csv.__wrapped__.__wrapped__(
                request=request,
                corpid=2001,
                year=2020,
                month=4,
            )
        )

        rows = list(csv.reader(io.StringIO(response_content_to_str(response=response))))
        data_rows = [[field.strip() for field in row] for row in rows[1:]]

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertIn(
            member=[
                "Deanna Troi",
                "Starfleet Command",
                "Deanna Troi",
                "Starfleet Command",
                "1",
            ],
            container=data_rows,
        )

    @patch(MODULE_PATH + ".messages.warning")
    @patch(MODULE_PATH + ".user_has_any_perms", return_value=False)
    def test_should_redirect_when_exporting_another_corporation_without_permission(
        self, _mock_user_has_perms, _mock_warning
    ):
        """
        Test that a user without the required permissions is redirected when attempting to export member FATs for another corporation.

        :param _mock_user_has_perms:
        :param _mock_warning:
        :return:
        """

        request = RequestFactory().get(path="/dummy")
        request.user = self.user_with_basic_access

        response = (
            statistics_module.corporation_member_fats_csv.__wrapped__.__wrapped__(
                request=request, corpid=2002, year=2020, month=4
            )
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=response.url, second="/fleet-activity-tracking/")

    def test_should_export_only_the_header_when_no_fats_match_the_period(self):
        """
        Test that the CSV export only includes the header row when no FATs match the specified period.

        :return:
        """

        request = RequestFactory().get(path="/dummy")
        request.user = self.user_with_stats_corporation_other

        response = (
            statistics_module.corporation_member_fats_csv.__wrapped__.__wrapped__(
                request=request, corpid=2002, year=2020, month=9
            )
        )

        rows = list(csv.reader(io.StringIO(response_content_to_str(response=response))))

        self.assertEqual(first=len(rows), second=1)
        self.assertEqual(
            first=[field.strip() for field in rows[0]],
            second=[
                "Main Character",
                "Main Corporation",
                "Alt",
                "Alt Corporation",
                "FAT Count",
            ],
        )
