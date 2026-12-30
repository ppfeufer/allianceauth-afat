"""
Test logs view
"""

# Standard Library
import datetime as dt
from http import HTTPStatus

# Django
from django.urls import reverse

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.models import FatLink
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id

MODULE_PATH = "afat.views.logs"


class TestLogsView(NoSocketsTestCase):
    """
    Test the logs view
    """

    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        self.user_without_access = AuthUtils.create_user(username="William_Riker")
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

        self.user_with_log_view = AuthUtils.create_user(username="Beverly_Crusher")
        self.character_1004 = AuthUtils.add_main_character_2(
            user=self.user_with_log_view,
            name="Beverly Crusher",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_log_view, character=self.character_1004, is_main=True
        )
        self.user_with_log_view = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.basic_access", "afat.log_view"],
            user=self.user_with_log_view,
            disconnect_signals=True,
        )

        # Generate some FAT links and FATs
        self.afat_link_april_1 = FatLink.objects.create(
            fleet="April Fleet 1",
            hash="1231",
            creator=self.user_with_manage_afat,
            character=self.character_1001,
            created=dt.datetime(year=2020, month=4, day=1, tzinfo=dt.timezone.utc),
        )
        self.afat_link_april_2 = FatLink.objects.create(
            fleet="April Fleet 2",
            hash="1232",
            creator=self.user_with_manage_afat,
            character=self.character_1001,
            created=dt.datetime(year=2020, month=4, day=15, tzinfo=dt.timezone.utc),
        )

    def test_should_not_show_log_view_for_user_without_access(self):
        """
        Test should not show log view for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_without_access)

        url = reverse(viewname="afat:logs_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)

    def test_should_not_show_log_view_for_user_with_basic_access(self):
        """
        Test should not show log view for user with basic access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(viewname="afat:logs_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)

    def test_should_show_log_view_for_user_with_manage_afat_permission(self):
        """
        Test should show log view for user with manage afat permission

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)

        url = reverse(viewname="afat:logs_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_log_view_for_user_with_log_view_permission(self):
        """
        Test should show log view for user with log view permission

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_log_view)

        url = reverse(viewname="afat:logs_overview")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
