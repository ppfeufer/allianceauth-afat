"""
Tests for afat/helper/fatlinks.py.
"""

# Standard Library
from unittest.mock import MagicMock, patch

# Django
from django.test import RequestFactory
from django.utils import timezone

# Alliance Auth
from allianceauth.eveonline.models import EveCharacter
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.helper.fatlinks import (
    get_doctrines,
    get_esi_fleet_information_by_user,
)
from afat.models import FatLink, get_hash_on_save
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id


class TestGetEsiFleetInformationByUser(NoSocketsTestCase):
    """
    Tests for the get_esi_fleet_information_by_user helper function.
    """

    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        self.factory = RequestFactory()

        # given
        self.character_1101 = EveCharacter.objects.create(
            character_id=random_id(),
            character_name="Q",
            corporation_id=2101,
            corporation_name="Q Continuum",
            corporation_ticker="LXC",
            alliance_id=3101,
            alliance_name="Q Continuum",
        )
        self.character_1003 = EveCharacter.objects.create(
            character_id=random_id(),
            character_name="Benjamin Sisko",
            corporation_id=2002,
            corporation_name="Sisko's Creole Kitchen",
            corporation_ticker="WYF",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )

        self.user_with_add_fatlink = AuthUtils.create_user(username="William_Riker")
        self.character_1001 = AuthUtils.add_main_character_2(
            user=self.user_with_add_fatlink,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_add_fatlink, character=self.character_1001, is_main=True
        )
        self.user_with_add_fatlink = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.basic_access", "afat.add_fatlink"],
            user=self.user_with_add_fatlink,
            disconnect_signals=True,
        )

        add_character_to_user(
            user=self.user_with_add_fatlink, character=self.character_1101
        )

        self.user_with_manage_afat = AuthUtils.create_user(username="Jean_Luc_Picard")
        self.character_1002 = AuthUtils.add_main_character_2(
            user=self.user_with_manage_afat,
            name="Jean Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_manage_afat, character=self.character_1002, is_main=True
        )
        self.user_with_manage_afat = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.basic_access", "afat.manage_afat"],
            user=self.user_with_manage_afat,
            disconnect_signals=True,
        )

        add_character_to_user(
            user=self.user_with_add_fatlink, character=self.character_1003
        )

    def test_helper_get_esi_fleet_information_by_user(self):
        """
        Test helper get_esi_fleet_information_by_user

        :return:
        :rtype:
        """

        fatlink_hash_fleet_1 = get_hash_on_save()
        fatlink_1 = FatLink.objects.create(
            created=timezone.now(),
            fleet="April Fleet 1",
            creator=self.user_with_add_fatlink,
            character=self.character_1001,
            hash=fatlink_hash_fleet_1,
            is_esilink=True,
            is_registered_on_esi=True,
            esi_fleet_id="3726458287",
        )

        fatlink_hash_fleet_2 = get_hash_on_save()
        fatlink_2 = FatLink.objects.create(
            created=timezone.now(),
            fleet="April Fleet 2",
            creator=self.user_with_add_fatlink,
            character=self.character_1101,
            hash=fatlink_hash_fleet_2,
            is_esilink=True,
            is_registered_on_esi=True,
            esi_fleet_id="372645827",
        )

        self.client.force_login(user=self.user_with_add_fatlink)

        response = get_esi_fleet_information_by_user(user=self.user_with_add_fatlink)

        self.assertTrue(expr=response["has_open_esi_fleets"])
        self.assertCountEqual(
            first=response["open_esi_fleets_list"],
            second=[fatlink_1, fatlink_2],
        )


class TestGetDoctrines(NoSocketsTestCase):
    """
    Test get_doctrines function
    """

    @patch("afat.helper.fatlinks.use_fittings_module_for_doctrines", return_value=True)
    @patch("fittings.models.Doctrine.objects")
    @patch("fittings.models.Fitting.objects")
    @patch("afat.helper.fatlinks.Prefetch", return_value=MagicMock())
    def test_returns_doctrines_with_fittings_module_enabled(
        self,
        mock_prefetch,
        mock_fitting_objects,
        mock_doctrine_objects,
        mock_use_fittings,
    ):
        """
        Test returns doctrines with fittings module enabled

        :param mock_prefetch:
        :type mock_prefetch:
        :param mock_fitting_objects:
        :type mock_fitting_objects:
        :param mock_doctrine_objects:
        :type mock_doctrine_objects:
        :param mock_use_fittings:
        :type mock_use_fittings:
        :return:
        :rtype:
        """

        mock_fitting_objects.select_related.return_value = MagicMock()

        # Ensure all common queryset chain methods return the same mock queryset
        mock_doctrine_objects.prefetch_related.return_value = mock_doctrine_objects
        mock_doctrine_objects.filter.return_value = mock_doctrine_objects
        mock_doctrine_objects.distinct.return_value = mock_doctrine_objects
        mock_doctrine_objects.values_list.return_value = mock_doctrine_objects
        mock_doctrine_objects.union.return_value = mock_doctrine_objects
        mock_doctrine_objects.order_by.return_value = mock_doctrine_objects

        # Make iterating the final queryset yield the expected doctrines
        mock_doctrine_objects.__iter__.return_value = iter(["Doctrine1", "Doctrine2"])

        result = get_doctrines()
        self.assertEqual(list(result), ["Doctrine1", "Doctrine2"])

    @patch("afat.helper.fatlinks.use_fittings_module_for_doctrines", return_value=True)
    @patch("afat.models.Doctrine.objects")
    @patch("fittings.models.Fitting.objects")
    @patch("afat.helper.fatlinks.Prefetch", return_value=MagicMock())
    def test_handles_empty_doctrines_with_fittings_module_enabled(
        self,
        mock_prefetch,
        mock_fitting_objects,
        mock_doctrine_objects,
        mock_use_fittings,
    ):
        """
        Test handles empty doctrines with fittings module enabled

        :param mock_prefetch:
        :param mock_fitting_objects:
        :param mock_doctrine_objects:
        :param mock_use_fittings:
        :return:
        """

        mock_fitting_objects.select_related.return_value = MagicMock()
        mock_doctrine_objects.prefetch_related.return_value = mock_doctrine_objects
        mock_doctrine_objects.union.return_value.order_by.return_value = (
            mock_doctrine_objects
        )
        mock_doctrine_objects.__iter__.return_value = iter([])

        result = get_doctrines()

        self.assertEqual(list(result), [])

    @patch("afat.helper.fatlinks.use_fittings_module_for_doctrines", return_value=False)
    @patch("afat.models.Doctrine.objects")
    def test_handles_empty_doctrines_with_fittings_module_disabled(
        self, mock_doctrine_objects, mock_use_fittings
    ):
        """
        Test handles empty doctrines with fittings module disabled

        :param mock_doctrine_objects:
        :param mock_use_fittings:
        :return:
        """

        mock_doctrine_objects.filter.return_value = mock_doctrine_objects
        mock_doctrine_objects.distinct.return_value = mock_doctrine_objects
        mock_doctrine_objects.order_by.return_value = mock_doctrine_objects
        mock_doctrine_objects.values_list.return_value = []

        result = get_doctrines()

        self.assertEqual(list(result), [])
