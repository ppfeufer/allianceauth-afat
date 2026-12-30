"""
Test cases for the dashboard view in afat.views.dashboard.
"""

# Standard Library
from datetime import timedelta
from http import HTTPStatus
from unittest.mock import Mock

# Third Party
# Eve SDE
from eve_sde.models import ItemType, SolarSystem

# Django
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

# Alliance Auth
from allianceauth.eveonline.models import EveCharacter
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.models import Fat, FatLink
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id
from afat.views.dashboard import overview

MODULE_PATH = "afat.views.dashboard"


def response_content_to_str(response) -> str:
    """
    Convert the content of a Django HttpResponse to a string.

    :param response:
    :return:
    """

    return response.content.decode(response.charset)


class TestDashboard(NoSocketsTestCase):
    """
    Test the dashboard view
    """

    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        self.factory = RequestFactory()

        self.user = AuthUtils.create_user(username="William_Riker")
        self.character_1001 = AuthUtils.add_main_character_2(
            user=self.user,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user, character=self.character_1001, is_main=True
        )
        self.user = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.basic_access"], user=self.user, disconnect_signals=True
        )

        self.character_1101 = EveCharacter.objects.create(
            character_id=random_id(),
            character_name="Q",
            corporation_id=2101,
            corporation_name="Q Continuum",
            corporation_ticker="LXC",
            alliance_id=3101,
            alliance_name="Q Continuum",
        )
        add_character_to_user(user=self.user, character=self.character_1101)

        standalone_user = AuthUtils.create_user(username="Jean_Luc_Picard")
        self.character_1002 = AuthUtils.add_main_character_2(
            user=standalone_user,
            name="Jean Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=standalone_user, character=self.character_1002, is_main=True
        )

        self.afat_link = FatLink.objects.create(
            fleet="Demo Fleet",
            hash="123",
            creator=self.user,
            character=self.character_1001,
        )
        # Ensure we have at least one SDE SolarSystem and ItemType available for FAT records
        solar_system, _ = SolarSystem.objects.get_or_create(
            id=30000142, defaults={"name": "Test System"}
        )
        ship, _ = ItemType.objects.get_or_create(
            id=1, defaults={"name": "Test Ship", "published": 1}
        )

        self.default_solar_system = solar_system
        self.default_ship = ship

    def _page_overview_request(self, user):
        """
        Make a request to the overview page as the given user.

        :param user:
        :type user:
        :return:
        :rtype:
        """

        request = self.factory.get(path=reverse(viewname="afat:dashboard"))
        request.user = user

        middleware = SessionMiddleware(get_response=Mock())
        middleware.process_request(request=request)

        return overview(request)

    def test_should_only_show_my_chars_and_only_those_with_fat_links(self):
        """
        Test that the overview page only shows the characters of the user that have FAT links.

        :return:
        :rtype:
        """

        Fat.objects.create(
            character=self.character_1101,
            fatlink=self.afat_link,
            solar_system=self.default_solar_system,
            ship=self.default_ship,
        )
        Fat.objects.create(
            character=self.character_1002,
            fatlink=self.afat_link,
            solar_system=self.default_solar_system,
            ship=self.default_ship,
        )

        response = self._page_overview_request(user=self.user)

        content = response_content_to_str(response=response)

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertIn(
            member=f'<span class="d-block" id="afat-eve-character-id-{self.character_1101.character_id}">{self.character_1101.character_name}</span>',
            container=content,
        )
        self.assertNotIn(
            member=f'<span class="d-block" id="afat-eve-character-id-{self.character_1001.character_id}">{self.character_1001.character_name}</span>',
            container=content,
        )
        self.assertNotIn(
            member=f'<span class="d-block" id="afat-eve-character-id-{self.character_1002.character_id}">{self.character_1002.character_name}</span>',
            container=content,
        )

    def test_ajax_recent_get_fats_by_character_should_only_show_my_fatlinks(self):
        """
        Test that the ajax call only returns the FATs for the given character if the user has access to the character.

        :return:
        :rtype:
        """

        Fat.objects.create(
            character=self.character_1101,
            fatlink=self.afat_link,
            solar_system=self.default_solar_system,
            ship=self.default_ship,
        )
        Fat.objects.create(
            character=self.character_1002,
            fatlink=self.afat_link,
            solar_system=self.default_solar_system,
            ship=self.default_ship,
        )

        self.client.force_login(user=self.user)

        response_correct_char = self.client.get(
            path=reverse(
                viewname="afat:dashboard_ajax_get_recent_fats_by_character",
                kwargs={"charid": self.character_1101.character_id},
            )
        )

        response_wrong_char = self.client.get(
            path=reverse(
                viewname="afat:dashboard_ajax_get_recent_fats_by_character",
                kwargs={"charid": self.character_1002.character_id},
            )
        )

        self.assertEqual(first=response_correct_char.status_code, second=HTTPStatus.OK)
        self.assertNotEqual(first=response_correct_char.json(), second=[])

        self.assertEqual(first=response_wrong_char.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response_wrong_char.json(), second=[])

    def test_recent_fatlinks_ajax_returns_empty_list_when_no_fatlinks_exist(self):
        """
        Test that the ajax call returns an empty list when no FAT links exist.

        :return:
        """

        FatLink.objects.all().delete()

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="afat:dashboard_ajax_get_recent_fatlinks")
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response.json(), second=[])

    def test_recent_fatlinks_ajax_returns_ten_most_recent_fatlinks_in_newest_first_order(
        self,
    ):
        """
        Test that the ajax call returns the ten most recent FAT links in newest first order.

        :return:
        """

        FatLink.objects.all().delete()

        base_time = timezone.now()
        expected_hashes = []

        for index in range(12):
            fatlink = FatLink.objects.create(
                fleet=f"Fleet {index}",
                hash=f"hash-{index}",
                creator=self.user,
                character=self.character_1001,
            )
            fatlink.created = base_time - timedelta(minutes=index)
            fatlink.save(update_fields=["created"])

            if index < 10:
                expected_hashes.append(f"hash-{index}")

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="afat:dashboard_ajax_get_recent_fatlinks")
        )

        payload = response.json()
        returned_hashes = [entry["hash"] for entry in payload]

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=len(payload), second=10)
        self.assertEqual(first=returned_hashes, second=expected_hashes)
