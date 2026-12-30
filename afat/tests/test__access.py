"""
Test access to the AFAT module
"""

# Standard Library
from http import HTTPStatus

# Django
from django.urls import reverse

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id

MODULE_PATH = "afat.views.statistics"


class TestAccess(NoSocketsTestCase):
    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        # given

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

    def test_should_show_afat_dashboard_for_user_with_basic_access(self):
        """
        Test should show afat dashboard for user with basic access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_basic_access)

        url = reverse(viewname="afat:dashboard")
        res = self.client.get(path=url)

        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_not_show_afat_dashboard_for_user_without_access(self):
        """
        Test should not show afat dashboard for user without access

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_without_access)

        url = reverse(viewname="afat:dashboard")
        res = self.client.get(path=url)

        self.assertNotEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(
            first=res.url,
            second="/account/login/?next=/fleet-activity-tracking/",
        )
