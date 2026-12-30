"""
Tests for afat/helper/views.py.
"""

# Standard Library
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# Django
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

# Alliance Auth
from allianceauth.eveonline.models import EveCharacter
from allianceauth.framework.api.user import get_main_character_name_from_user
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.helper.views import (
    AFATUI,
    _cached_main_character_name,
    _get_request_cache,
    _perm_flags,
    convert_fatlinks_to_dict,
    convert_fats_to_dict,
    user_has_any_perms,
)
from afat.models import Fat, FatLink, get_hash_on_save
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id


class TestConvertFatlinksToDict(NoSocketsTestCase):
    """
    Test case for the convert_fatlinks_to_dict helper function.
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

    def test_helper_convert_fatlinks_to_dict(self):
        """
        Test helper convert_fatlinks_to_dict

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user_with_manage_afat)
        request = self.factory.get(path=reverse(viewname="afat:dashboard"))
        request.user = self.user_with_manage_afat

        fatlink_hash_fleet_1 = get_hash_on_save()
        fatlink_1_created = FatLink.objects.create(
            created=timezone.now(),
            fleet="April Fleet 1",
            creator=self.user_with_manage_afat,
            character=self.character_1001,
            hash=fatlink_hash_fleet_1,
            is_esilink=True,
            is_registered_on_esi=True,
            esi_fleet_id="3726458287",
            doctrine="Ships",
        )
        Fat.objects.create(
            character=self.character_1101, fatlink=fatlink_1_created, shiptype="Omen"
        )

        fatlink_hash_fleet_2 = get_hash_on_save()
        fatlink_2_created = FatLink.objects.create(
            created=timezone.now(),
            fleet="April Fleet 2",
            creator=self.user_with_add_fatlink,
            character=self.character_1101,
            hash=fatlink_hash_fleet_2,
            fleet_type="CTA",
            doctrine="Ships",
        )
        Fat.objects.create(
            character=self.character_1001, fatlink=fatlink_2_created, shiptype="Omen"
        )

        fatlink_1 = FatLink.objects.select_related_default().get(
            hash=fatlink_hash_fleet_1
        )
        close_esi_tracking_url = reverse(
            viewname="afat:fatlinks_close_esi_fatlink", args=[fatlink_1.hash]
        )
        edit_url_1 = reverse(
            viewname="afat:fatlinks_details_fatlink", args=[fatlink_1.hash]
        )
        delete_url_1 = reverse(
            viewname="afat:fatlinks_delete_fatlink", args=[fatlink_1.hash]
        )

        fatlink_2 = FatLink.objects.select_related_default().get(
            hash=fatlink_hash_fleet_2
        )
        edit_url_2 = reverse(
            viewname="afat:fatlinks_details_fatlink", args=[fatlink_2.hash]
        )
        delete_url_2 = reverse(
            viewname="afat:fatlinks_delete_fatlink", args=[fatlink_2.hash]
        )

        result_1 = convert_fatlinks_to_dict(request=request, fatlink=fatlink_1)
        result_2 = convert_fatlinks_to_dict(request=request, fatlink=fatlink_2)

        fleet_time_1 = fatlink_1.created
        fleet_time_timestamp_1 = fleet_time_1.timestamp()
        creator_main_character_1 = get_main_character_name_from_user(
            user=fatlink_1.creator
        )

        self.maxDiff = None

        self.assertDictEqual(
            d1=result_1,
            d2={
                "pk": fatlink_1.pk,
                "fleet_name": (
                    'April Fleet 1<span class="badge text-bg-success afat-label ms-2">ESI</span>'
                ),
                "creator_name": creator_main_character_1,
                "fleet_type": "",
                "doctrine": "Ships",
                "fleet_time": {
                    "time": fleet_time_1,
                    "timestamp": fleet_time_timestamp_1,
                },
                "fats_number": fatlink_1.number_of_fats,
                "hash": fatlink_1.hash,
                "is_esilink": True,
                "esi_fleet_id": 3726458287,
                "is_registered_on_esi": True,
                "actions": (
                    '<a class="btn btn-afat-action btn-primary btn-sm m-1" '
                    'title="Stop automatic tracking '
                    'through ESI for this fleet and close the associated FAT link." '
                    'data-bs-toggle="modal" '
                    'data-bs-target="#cancelEsiFleetModal" '
                    'data-bs-tooltip="afat" '
                    f'data-url="{close_esi_tracking_url}" '
                    'data-body-text="<p>Are you sure you want to close ESI '
                    'fleet with ID 3726458287 from William Riker?</p>" '
                    'data-confirm-text="Stop tracking"><i class="fa-solid '
                    'fa-times"></i></a><a class="btn btn-info btn-sm m-1" '
                    f'href="{edit_url_1}"><span class="fa-solid '
                    'fa-eye"></span></a><a class="btn btn-danger btn-sm" '
                    'data-bs-toggle="modal" data-bs-target="#deleteFatLinkModal" '
                    f'data-url="{delete_url_1}" '
                    'data-confirm-text="Delete" data-body-text="<p>Are you '
                    "sure you want to delete FAT link April Fleet "
                    '1?</p>"><i class="fa-solid fa-trash-can fa-fw"></i></a>'
                ),
                "via_esi": "Yes",
            },
        )

        fleet_time_2 = fatlink_2.created
        fleet_time_timestamp_2 = fleet_time_2.timestamp()
        creator_main_character_2 = get_main_character_name_from_user(
            user=fatlink_2.creator
        )

        self.assertDictEqual(
            d1=result_2,
            d2={
                "pk": fatlink_2.pk,
                "fleet_name": "April Fleet 2",
                "creator_name": creator_main_character_2,
                "fleet_type": "CTA",
                "doctrine": "Ships",
                "fleet_time": {
                    "time": fleet_time_2,
                    "timestamp": fleet_time_timestamp_2,
                },
                "fats_number": fatlink_2.number_of_fats,
                "hash": fatlink_2.hash,
                "is_esilink": False,
                "esi_fleet_id": None,
                "is_registered_on_esi": False,
                "actions": (
                    '<a class="btn btn-info btn-sm m-1" '
                    f'href="{edit_url_2}"><span '
                    'class="fa-solid fa-eye"></span></a><a class="btn btn-danger '
                    'btn-sm" data-bs-toggle="modal" '
                    'data-bs-target="#deleteFatLinkModal" '
                    f'data-url="{delete_url_2}" '
                    'data-confirm-text="Delete" data-body-text="<p>Are you sure you '
                    'want to delete FAT link April Fleet 2?</p>"><i class="fa-solid '
                    'fa-trash-can fa-fw"></i></a>'
                ),
                "via_esi": "No",
            },
        )

    def test_includes_view_action_when_user_has_add_permission_only(self):
        """
        Test that the view button is included when the user has add permission
        but not manage permission (covers the `if has_manage or has_add` branch).

        :return:
        """

        self.client.force_login(user=self.user_with_add_fatlink)
        request = self.factory.get(path=reverse(viewname="afat:dashboard"))
        request.user = self.user_with_add_fatlink

        fatlink_hash = get_hash_on_save()
        fatlink = FatLink.objects.create(
            created=timezone.now(),
            fleet="Add Only Fleet",
            creator=self.user_with_add_fatlink,
            character=self.character_1001,
            hash=fatlink_hash,
        )

        edit_url = reverse(
            viewname="afat:fatlinks_details_fatlink", args=[fatlink.hash]
        )
        delete_url = reverse(
            viewname="afat:fatlinks_delete_fatlink", args=[fatlink.hash]
        )

        result = convert_fatlinks_to_dict(request=request, fatlink=fatlink)

        self.assertIn(edit_url, result["actions"])
        self.assertNotIn(delete_url, result["actions"])

    def test_excludes_view_and_delete_actions_when_user_has_no_permissions(self):
        """
        Test that neither view nor delete actions are included when the user has
        neither add nor manage permissions.

        :return:
        """

        anon_user = SimpleNamespace()
        anon_user.has_perm = lambda perm: False
        request = self.factory.get(path=reverse(viewname="afat:dashboard"))
        request.user = anon_user

        fatlink_hash = get_hash_on_save()
        fatlink = FatLink.objects.create(
            created=timezone.now(),
            fleet="NoPerm Fleet",
            creator=self.user_with_add_fatlink,
            character=self.character_1001,
            hash=fatlink_hash,
        )

        result = convert_fatlinks_to_dict(request=request, fatlink=fatlink)

        # No actions should be present when user lacks both permissions
        self.assertEqual(result["actions"], "")


class TestConvertFatsToDict(NoSocketsTestCase):
    """
    Test helper to convert fats to dict
    """

    def test_returns_expected_fields_and_esi_marker_when_user_has_no_manage_permission(
        self,
    ):
        """
        Test returns expected fields and esi marker when user has no manage permission

        :return:
        :rtype:
        """

        user = SimpleNamespace()
        user.has_perm = lambda perm, obj=None: False
        request = SimpleNamespace(user=user)

        created_time = timezone.now()
        fatlink = SimpleNamespace(
            fleet="FleetName",
            hash="deadbeef",
            is_esilink=True,
            is_registered_on_esi=True,
            doctrine="MyDoctrine",
            created=created_time,
            fleet_type="MyFleetType",
        )

        solar_system = SimpleNamespace(name="SolSystem")
        ship = SimpleNamespace(name="Raven")
        character = SimpleNamespace(character_name="PilotOne")

        fat = SimpleNamespace(
            solar_system=solar_system,
            ship=ship,
            character=character,
            fatlink=fatlink,
            id=1,
        )

        result = convert_fats_to_dict(request=request, fat=fat)

        self.assertEqual(result["system"], "SolSystem")
        self.assertEqual(result["ship_type"], "Raven")
        self.assertEqual(result["character_name"], "PilotOne")

        # ESI marker present and via_esi set to Yes
        self.assertEqual(result["via_esi"], "Yes")

        expected_badge = f'<span class="{AFATUI.BADGE_ESI_TRACKING_ACTIVE.value}">{AFATUI.BADGE_ESI_TRACKING_TEXT.value}</span>'
        self.assertIn(expected_badge, result["fleet_name"])

        # doctrine and fleet_type preserved
        self.assertEqual(result["doctrine"], "MyDoctrine")
        self.assertEqual(result["fleet_type"], "MyFleetType")

        # actions empty when user has no manage permission
        self.assertEqual(result["actions"], "")

    @patch("afat.helper.views.reverse", return_value="/delete-url/")
    def test_includes_delete_action_when_user_has_manage_permission(self, mock_reverse):
        """
        Test includes delete action when user has manage permission

        :param mock_reverse:
        :type mock_reverse:
        :return:
        :rtype:
        """

        user = SimpleNamespace()
        user.has_perm = lambda perm, obj=None: True
        request = SimpleNamespace(user=user)

        created_time = timezone.now()
        # Set fleet to None to ensure hash fallback is used in fleet_name
        fatlink = SimpleNamespace(
            fleet=None,
            hash="feedface",
            is_esilink=False,
            is_registered_on_esi=False,
            doctrine="AnotherDoctrine",
            created=created_time,
            fleet_type="AnotherType",
        )

        solar_system = SimpleNamespace(name="Alpha")
        ship = SimpleNamespace(name="Megathron")
        character = SimpleNamespace(character_name="PilotTwo")

        fat = SimpleNamespace(
            solar_system=solar_system,
            ship=ship,
            character=character,
            fatlink=fatlink,
            pk=42,
        )

        result = convert_fats_to_dict(request=request, fat=fat)

        # via_esi should be No for non-ESI fatlink
        self.assertEqual(result["via_esi"], "No")
        # actions should contain the mocked reverse URL
        self.assertIn("/delete-url/", result["actions"])
        # confirm fleet_name uses hash fallback when fleet is None
        expected_fleet_name_prefix = "feedface"
        self.assertTrue(result["fleet_name"].startswith(expected_fleet_name_prefix))


class TestCachedMainCharacterName(NoSocketsTestCase):
    """
    Test _cached_main_character_name function
    """

    def test_returns_cached_name_if_present(self):
        """
        Test that the function returns the cached name if present.

        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {"main_char_names": {1: "Cached Character"}}
        user = MagicMock(pk=1)

        with patch("afat.helper.views.get_main_character_name_from_user") as mock_get:
            result = _cached_main_character_name(request, user)

            self.assertEqual(result, "Cached Character")
            mock_get.assert_not_called()

    @patch("afat.helper.views.get_main_character_name_from_user")
    def test_fetches_and_caches_name_if_not_present(self, mock_get):
        """
        Test that the function fetches and caches the name if not present.

        :param mock_get:
        :type mock_get:
        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {"main_char_names": {}}
        user = MagicMock(pk=2)
        mock_get.return_value = "New Character"

        result = _cached_main_character_name(request, user)

        self.assertEqual(result, "New Character")
        self.assertEqual(request._afat_cache["main_char_names"][2], "New Character")
        mock_get.assert_called_once_with(user=user)

    @patch("afat.helper.views.get_main_character_name_from_user")
    def test_handles_user_without_pk(self, mock_get):
        """
        Test that the function handles users without a primary key.

        :param mock_get:
        :type mock_get:
        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {"main_char_names": {}}
        user = MagicMock(pk=None)
        mock_get.return_value = "Anonymous"

        result = _cached_main_character_name(request, user)

        self.assertEqual(result, "Anonymous")
        self.assertIn(None, request._afat_cache["main_char_names"])
        self.assertEqual(request._afat_cache["main_char_names"][None], "Anonymous")


class TestPermFlags(NoSocketsTestCase):
    """
    Test _perm_flags function
    """

    def test_returns_cached_flags_if_present(self):
        """
        Test that the function returns the cached flags if present.

        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {"perm_flags": {"manage": True, "add": False}}

        result = _perm_flags(request)

        self.assertEqual(result, {"manage": True, "add": False})

    def test_fetches_and_caches_flags_if_not_present(self):
        """
        Test that the function fetches and caches the flags if not present.

        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {}
        user = MagicMock()
        user.has_perm.side_effect = lambda perm: perm == "afat.manage_afat"
        request.user = user

        result = _perm_flags(request)

        self.assertEqual(result, {"manage": True, "add": False})
        self.assertEqual(
            request._afat_cache["perm_flags"], {"manage": True, "add": False}
        )

    def test_handles_request_without_user(self):
        """
        Test that the function handles requests without a user.

        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {}
        request.user = None

        result = _perm_flags(request)

        self.assertEqual(result, {"manage": False, "add": False})
        self.assertEqual(
            request._afat_cache["perm_flags"], {"manage": False, "add": False}
        )


class TestGetRequestCache(NoSocketsTestCase):
    """
    Test _get_request_cache function
    """

    def test_returns_existing_cache_if_present(self):
        """
        Test that the function returns the existing cache if present.

        :return:
        :rtype:
        """

        request = MagicMock()
        request._afat_cache = {"key": "value"}

        result = _get_request_cache(request)

        self.assertEqual(result, {"key": "value"})

    def test_creates_new_cache_if_not_present(self):
        """
        Test that the function creates a new cache if not present.

        :return:
        :rtype:
        """

        request = MagicMock()
        delattr(request, "_afat_cache")

        result = _get_request_cache(request)

        self.assertEqual(result, {})
        self.assertTrue(hasattr(request, "_afat_cache"))
        self.assertEqual(request._afat_cache, {})


class TestUserHasAnyPerms(NoSocketsTestCase):
    """
    Test user_has_any_perms function
    """

    def test_returns_true_for_active_superuser(self):
        """
        Active superusers should always have permissions.

        :return:
        """

        user = SimpleNamespace()
        user.is_active = True
        user.is_superuser = True
        user.has_perm = lambda perm, obj=None: False

        result = user_has_any_perms(user=user, perm_list=["afat.any_perm"])

        self.assertTrue(result)

    def test_returns_based_on_has_perm_for_non_superuser(self):
        """
        Non-superusers should be evaluated by their has_perm results.

        :return:
        """

        user = SimpleNamespace()
        user.is_active = True
        user.is_superuser = False

        def has_perm(perm, obj=None):
            """
            Check if the permission is allowed.

            :param perm:
            :param obj:
            :return:
            """

            return perm == "allow.me"

        user.has_perm = has_perm

        self.assertTrue(user_has_any_perms(user=user, perm_list=["allow.me"]))
        self.assertFalse(user_has_any_perms(user=user, perm_list=["deny.me"]))
