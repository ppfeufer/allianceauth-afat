"""
Tests for DataTables views.
"""

# Standard Library
from unittest.mock import MagicMock

# Django
from django.http import HttpRequest
from django.test import RequestFactory
from django.utils import timezone

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.models import FatLink, Log
from afat.tests.fixtures.characters import add_character_to_user
from afat.tests.fixtures.randomise import random_id
from afat.views.datatables import FatLinksTableView, LogsTableView


class TestDataTableBase(NoSocketsTestCase):
    """
    Base test setup for DataTable tests.
    """

    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        super().setUp()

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
            perms=["afat.manage_afat"],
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
            perms=["afat.log_view"],
            user=self.user_with_log_view,
            disconnect_signals=True,
        )

        self.user_with_manage_and_log = AuthUtils.create_user(username="Deanna_Troi")
        self.character_1005 = AuthUtils.add_main_character_2(
            user=self.user_with_manage_and_log,
            name="Deanna Troi",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="WYT",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
        )
        add_character_to_user(
            user=self.user_with_manage_and_log,
            character=self.character_1005,
            is_main=True,
        )
        self.user_with_manage_and_log = AuthUtils.add_permissions_to_user_by_name(
            perms=["afat.manage_afat", "afat.log_view"],
            user=self.user_with_manage_and_log,
            disconnect_signals=True,
        )


class TestFatLinksTableView(TestDataTableBase):
    """
    Tests for FatLinksTableView.
    """

    def setUp(self) -> None:
        """
        Setup the test class

        :return:
        :rtype:
        """

        super().setUp()

        # Setup some FAT links
        self.fatlink1 = FatLink.objects.create(
            created="2023-03-15",
            fleet="Fleet Alpha",
            creator=self.user_with_basic_access,
            hash="abc123",
        )
        self.fatlink2 = FatLink.objects.create(
            created="2022-11-20",
            fleet="Fleet Beta",
            creator=self.user_with_basic_access,
            hash="def456",
        )
        self.fatlink3 = FatLink.objects.create(
            created="2023-07-05",
            fleet="Fleet Gamma",
            creator=self.user_with_basic_access,
            hash="ghi789",
        )
        self.fatlink_current_year1 = FatLink.objects.create(
            created=timezone.now(),
            fleet="Fleet Delta",
            creator=self.user_with_basic_access,
            hash="jkl012",
        )
        self.fatlink_current_year2 = FatLink.objects.create(
            created=timezone.now(),
            fleet="Fleet Epsilon",
            creator=self.user_with_basic_access,
            hash="mno345",
        )

    def test_returns_correct_queryset_for_current_year(self):
        """
        Test returns correct queryset for current year

        :return:
        :rtype:
        """

        request = RequestFactory().get("/")
        view = FatLinksTableView()
        qs = view.get_model_qs(request)

        self.assertEqual(qs.count(), 2)

    def test_returns_correct_queryset_for_specific_year(self):
        """
        Test returns correct queryset for specific year

        :return:
        :rtype:
        """

        request = RequestFactory().get("/")
        view = FatLinksTableView()
        qs = view.get_model_qs(request, year=2022)

        self.assertEqual(qs.count(), 1)


class TestLogsTableView(TestDataTableBase):
    """
    Tests for LogsTableView.
    """

    def setUp(self):
        """
        Setup the test class for LogsTableView.

        :return:
        """

        super().setUp()

        self.request = HttpRequest()
        self.view = LogsTableView()
        self.view.request = self.request

    def test_grants_access_with_manage_afat_permission(self):
        """
        Test grants access with manage afat permission

        :return:
        :rtype:
        """

        self.request.user = self.user_with_manage_afat
        self.assertTrue(self.view.has_permission())

    def test_grants_access_with_log_view_permission(self):
        """
        Test grants access with log view permission

        :return:
        :rtype:
        """

        self.request.user = self.user_with_log_view
        self.assertTrue(self.view.has_permission())

    def test_grants_access_with_both_permissions(self):
        """
        Test grants access with both permissions

        :return:
        :rtype:
        """

        self.request.user = self.user_with_manage_and_log
        self.assertTrue(self.view.has_permission())

    def test_denies_access_with_basic_access_permission(self):
        """
        Test denies access with basic access permission

        :return:
        :rtype:
        """

        self.request.user = self.user_with_basic_access
        self.assertFalse(self.view.has_permission())

    def test_denies_access_without_permissions(self):
        """
        Test denies access without permissions

        :return:
        :rtype:
        """

        self.request.user = self.user_without_access
        self.assertFalse(self.view.has_permission())

    def test_returns_queryset_with_fatlink_exists_annotation(self):
        """
        Test returns queryset with fatlink_exists annotation

        :return:
        :rtype:
        """

        Log.objects.create(log_time="2023-01-01 00:00:00", log_text="Test log")

        queryset = self.view.get_model_qs(self.request)

        self.assertEqual(queryset.count(), 1)
        self.assertTrue(hasattr(queryset.first(), "fatlink_exists"))

    def test_grants_access_for_single_required_permission_string(self):
        """
        Test grants access for single required permission string

        :return:
        """

        self.view.get_permission_required = MagicMock(return_value="afat.log_view")
        self.request.user = MagicMock()
        self.request.user.has_perm.return_value = True

        result = self.view.has_permission()

        self.assertTrue(result)
        self.view.get_permission_required.assert_called_once_with()
        self.request.user.has_perm.assert_called_once_with("afat.log_view")

    def test_denies_access_for_single_required_permission_string(self):
        """
        Test denies access for single required permission string

        :return:
        """

        self.view.get_permission_required = MagicMock(return_value="afat.log_view")
        self.request.user = MagicMock()
        self.request.user.has_perm.return_value = False

        result = self.view.has_permission()

        self.assertFalse(result)
        self.view.get_permission_required.assert_called_once_with()
        self.request.user.has_perm.assert_called_once_with("afat.log_view")
