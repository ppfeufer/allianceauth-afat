"""
Test our template tags
"""

# Standard Library
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# Django
from django.template import Context, Template
from django.test import override_settings

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# Alliance Auth AFAT
from afat.templatetags.afat import afat_sri


class TestAfatSri(NoSocketsTestCase):
    """
    Test the afat_sri template tag
    """

    @patch("afat.templatetags.afat.sri")
    def test_uses_sri_attrs_when_available(self, mock_sri):
        """
        Test that the afat_sri template tag uses sri.sri_attrs when available.
        This tests django-sri >= 1.

        :param mock_sri:
        :return:
        """

        mock_sri.sri_attrs.return_value = (
            'integrity="sha384-test" crossorigin="anonymous"'
        )

        result = afat_sri(path="js/app.js")

        self.assertEqual(
            first=result,
            second='integrity="sha384-test" crossorigin="anonymous"',
        )
        mock_sri.sri_attrs.assert_called_once_with("js/app.js")

    @override_settings(USE_SRI=False)
    @patch("afat.templatetags.afat.sri", new=SimpleNamespace())
    def test_returns_empty_when_sri_disabled(self):
        """
        Test the legacy branch with SRI disabled.

        :return:
        """

        result = afat_sri(path="js/app.js")

        self.assertEqual(first=result, second="")

    @override_settings(USE_SRI=True)
    @patch("afat.templatetags.afat.flatatt")
    def test_returns_integrity_attributes_when_sri_enabled(self, mock_flatatt):
        """
        Test the legacy branch with SRI enabled.

        :return:
        """

        mock_flatatt.return_value = 'integrity="sha384-test" crossorigin="anonymous"'
        mock_sri_integrity_static = MagicMock(return_value="sha384-test")
        legacy_sri = SimpleNamespace(sri_integrity_static=mock_sri_integrity_static)

        with patch("afat.templatetags.afat.sri", new=legacy_sri):
            result = afat_sri(path="js/app.js")

        self.assertEqual(
            first=result,
            second='integrity="sha384-test" crossorigin="anonymous"',
        )
        mock_sri_integrity_static.assert_called_once_with("js/app.js")
        mock_flatatt.assert_called_once_with(
            {"integrity": "sha384-test", "crossorigin": "anonymous"}
        )


class TestAfatFilters(NoSocketsTestCase):
    """
    Test template filters
    """

    def test_month_name_filter(self):
        """
        Test month_name

        :return:
        """

        context = Context(dict_={"month": 5})
        template_to_render = Template(
            template_string="{% load afat %} {{ month|month_name }}"
        )

        rendered_template = template_to_render.render(context=context)

        self.assertInHTML(needle="May", haystack=rendered_template)


class TestSumValuesFilter(NoSocketsTestCase):
    """
    Test the sum_values filter
    """

    def test_sum_values(self):
        """
        Test sum_values

        :return:
        :rtype:
        """

        context = Context(dict_={"test_dict": {"a": 1, "b": 2, "c": 3}})
        template_to_render = Template(
            template_string="{% load afat %} {{ test_dict|sum_values }}"
        )

        rendered_template = template_to_render.render(context=context)

        self.assertInHTML(needle="6", haystack=rendered_template)
