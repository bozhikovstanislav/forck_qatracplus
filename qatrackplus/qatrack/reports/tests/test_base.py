import io
import json
import time
from datetime import datetime, timezone
from unittest import mock
from zoneinfo import ZoneInfo

from django.contrib.admin.sites import AdminSite
from django.contrib.sites.models import Site
from django.core import mail
from django.http import Http404
from django.test import RequestFactory, TestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone as dt_timezone

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox import webdriver
from selenium.webdriver.support import expected_conditions as e_c
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options as FirefoxOptions
# Create your tests here.
from selenium import webdriver
from qatrack.qa.models import Group, TestInstance, User, UnitTestCollection
from qatrack.qa.tests import utils
from qatrack.qa.tests.test_selenium import BaseQATests
from qatrack.reports import (
    admin,
    filters,
    forms,
    models,
    qc,
    reports,
    tasks,
    views,
)
from qatrack.service_log.models import ServiceEventSchedule

from qatrack.service_log.tests import utils as sl_utils

from unittest.mock import patch, MagicMock

class TestReportForm:

    def test_report_type_title_attrs_created(self):
        """ensure title attribute added to each choice"""
        form = forms.ReportForm()
        widget = form.fields['report_type'].widget
        assert 'title="%s"' % qc.TestListInstanceSummaryReport.description in widget.render("name", [])


class TestSelectReport(TestCase):

    def setUp(self):

        self.url = reverse("reports")
        user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_initial_get(self):
        resp = self.client.get(self.url)
        assert isinstance(resp.context['report_form'], forms.ReportForm)

    def test_invalid_report_no_report_type(self):
        data = {
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        resp = self.client.post(self.url, data)
        assert 'report_format' in resp.context['report_form'].errors
        assert resp.context['filter_form'] is None

    def test_invalid_report_valid_filter(self):
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-report_format': "",
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        resp = self.client.post(self.url, data)
        assert 'report_format' in resp.context['report_form'].errors
        assert len(resp.context['filter_form'].errors) == 0

    def test_invalid_report_invalid_filter(self):
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-report_format': "",
            'work_completed': '',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        resp = self.client.post(self.url, data)
        assert 'report_format' in resp.context['report_form'].errors
        assert 'work_completed' in resp.context['filter_form'].errors

    def test_valid_report_valid_filter(self):
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 1,
            'reportnote_set-0-report': "",
            'reportnote_set-0-id': "",
        }
        resp = self.client.post(self.url, data)
        # everything valid, so this should be report rendering context now, rather than forms
        assert 'report_details' in resp.context

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {})
        assert resp.status_code == 403


class TestReportPreview(TestCase):

    def setUp(self):
        self.url = reverse("reports-preview")
        user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_form_invalid_with_report_type(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        payload = self.client.post(self.url, data).json()
        assert payload['errors']
        assert 'report_format' in payload['base_errors']
        assert payload['preview'] == ''

    def test_form_valid_with_invalid_report_form(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        payload = self.client.post(self.url, data).json()
        assert payload['errors']
        assert payload['base_errors'] == {}
        assert 'work_completed' in payload['report_errors']

    def test_form_valid_with_valid_report_form(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        payload = self.client.post(self.url, data).json()
        assert not payload['errors']
        assert '<div' in payload['preview']

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {})
        assert resp.status_code == 403


class TestSaveReport(TestCase):

    def setUp(self):
        self.url = reverse("reports-save")
        user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_form_invalid_with_report_type(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        payload = self.client.post(self.url, data).json()
        assert payload['errors']
        assert 'report_format' in payload['base_errors']

    def test_form_valid_with_invalid_report_form(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        payload = self.client.post(self.url, data).json()
        assert payload['errors']
        assert payload['base_errors'] == {}
        assert 'work_completed' in payload['report_errors']

    def test_form_valid_with_valid_report_form(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        assert models.SavedReport.objects.count() == 0
        payload = self.client.post(self.url, data).json()
        assert models.SavedReport.objects.count() == 1
        assert not payload['errors']
        assert 'report_id' in payload
        assert 'success_message' in payload

    def test_update_report(self):
        """Invalid base form so should get errors"""
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        self.client.post(self.url, data).json()
        sr = models.SavedReport.objects.first()
        assert sr.report_format == "pdf"
        data['report_id'] = sr.id
        data['root-report_format'] = "csv"
        self.client.post(self.url, data).json()
        sr.refresh_from_db()
        assert models.SavedReport.objects.count() == 1
        assert sr.report_format == "csv"

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {})
        assert resp.status_code == 403

    def test_no_edit_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        data = {
            'root-report_type': 'testlistinstance_summary',
            'root-title': 'Title',
            'root-report_format': 'pdf',
            'root-include_signature': True,
            'work_completed': '01 Jan 2000 - 01 Feb 2000',
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        self.client.post(self.url, data).json()
        sr = models.SavedReport.objects.first()
        sr.created_by = user
        sr.save()
        data = {
            'root-title': 'Title 2',
            'report_id': sr.id,
            'reportnote_set-INITIAL_FORMS': 0,
            'reportnote_set-TOTAL_FORMS': 0,
        }
        resp = self.client.post(self.url, data)
        assert resp.status_code == 403


class TestLoadReport(TestCase):

    def setUp(self):
        self.url = reverse("reports-load")
        self.user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(self.user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_report_not_found(self):
        """Invalid base form so should get errors"""
        payload = self.client.get(self.url, {'report_id': 1}).json()
        assert payload['errors']

    def test_report_loaded(self):
        """Invalid base form so should get errors"""
        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={},
            created_by=self.user,
            modified_by=self.user,
        )
        payload = self.client.get(self.url, {'report_id': sr.id}).json()
        assert not payload['errors']
        assert payload['id'] == str(sr.id)
        assert 'fields' in payload

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {})
        assert resp.status_code == 403


class TestDeleteReport(TestCase):

    def setUp(self):
        self.url = reverse("reports-delete")
        self.user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(self.user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_report_not_found(self):
        """Invalid base form so should get errors"""
        payload = self.client.post(self.url, {'report_id': 1}).json()
        assert payload['errors']
        assert not payload['deleted']

    def test_report_deleted(self):
        """Invalid base form so should get errors"""
        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={},
            created_by=self.user,
            modified_by=self.user,
        )
        payload = self.client.post(self.url, {'report_id': sr.id}).json()
        assert not payload['errors']
        assert payload['deleted']

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {})
        assert resp.status_code == 403


class TestScheduleReport(TestCase):

    def setUp(self):
        self.url = reverse("reports-schedule")
        self.user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(self.user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_report_scheduled(self):
        """Report scheduled"""
        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={},
            created_by=self.user,
            modified_by=self.user,
        )
        self.user.first_name = "First"
        self.user.last_name = "Last"
        self.user.save()

        rec = "RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE"
        data = {
            'schedule-report': sr.id,
            'schedule-schedule': rec,
            'schedule-time': '00:00:00',
            'schedule-emails': 'b@c.com',
            'schedule-users': [self.user.pk],
        }
        payload = self.client.post(self.url, data).json()
        assert not payload['error']
        assert payload['message'] == "Schedule updated successfully!"
        assert set(models.ReportSchedule.objects.first().recipients()) == set(['"First Last"<a@b.com>', "b@c.com"])

    def test_missing_recipients(self):
        """Report scheduled"""
        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={},
            created_by=self.user,
            modified_by=self.user,
        )
        rec = "RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE"
        data = {
            'schedule-report': sr.id,
            'schedule-schedule': rec,
            'schedule-time': '00:00:00',
        }
        payload = self.client.post(self.url, data).json()
        assert payload['error']
        assert payload['message'] == ""

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {})
        assert resp.status_code == 403

    def test_not_editable(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={},
            created_by=user,
            modified_by=user,
        )
        rec = "RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE"
        data = {
            'schedule-report': sr.id,
            'schedule-schedule': rec,
            'schedule-time': '00:00:00',
        }
        resp = self.client.post(self.url, data)
        assert resp.status_code == 403


class TestDeleteSchedule(TestCase):

    def setUp(self):
        self.url = reverse("reports-schedule-delete")
        self.user = User.objects.create_superuser("user", "a@b.com", "password")
        self.client.force_login(self.user)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)
        self.sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={},
            created_by=self.user,
            modified_by=self.user,
        )
        rec = "RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE"
        models.ReportSchedule.objects.create(
            report=self.sr,
            time="00:00:00",
            schedule=rec,
            created_by=self.user,
            modified_by=self.user,
        )

    def test_report_schedule_cleared(self):

        payload = self.client.post(self.url, {'schedule-report': self.sr.id}).json()
        assert not payload['error']
        assert payload['message'] == "Schedule cleared"
        assert models.ReportSchedule.objects.count() == 0

    def test_no_schedule(self):
        self.sr.schedule.delete()
        payload = self.client.post(self.url, {'schedule-report': self.sr.id}).json()
        assert not payload['error']
        assert payload['message'] == "Schedule cleared"

    def test_no_perms(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.client.force_login(user)
        resp = self.client.post(self.url, {'schedule-report': self.sr.id})
        assert resp.status_code == 403

    def test_not_editable(self):
        user = User.objects.create_user("reg_user", "a@b.com", "password")
        self.sr.schedule.created_by = user
        self.sr.schedule.save()
        resp = self.client.post(self.url, {'schedule-report': self.sr.id})
        assert resp.status_code == 403


class TestFilters(TestCase):

    def setUp(self):

        self.factory = RequestFactory()
        self.url = reverse("reports-filter")
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_valid_get_filter(self):
        req = self.factory.get(self.url, data={'report_type': 'testlistinstance_summary'})
        resp = views.get_filter(req)
        assert json.loads(resp.content.decode())

    def test_invalid_get_filter(self):
        req = self.factory.get(self.url, data={'report_type': 'unknown'})
        with self.assertRaises(Http404):
            views.get_filter(req)

    def test_customdaterangefield_dashes(self):
        cdf = filters.RelativeDateRangeField()
        test_inputs = [
            "2019-01-01 - 2019-01-02",
            "2019-01-01-2019-01-02",
            "1 Jan 2019 - 2 Jan 2019",
            "1 Jan 2019-2 Jan 2019",
        ]
        # Важно: Зоната трябва да съвпада с тази от get_current_timezone()
        tz = ZoneInfo("America/Toronto")  # или "Europe/Sofia" ако settings.TIME_ZONE е така

        for test_input in test_inputs:
            start, end = cdf.clean(test_input)
            expected_start = datetime(2019, 1, 1, 0, 0, 0, 0, tzinfo=tz)
            expected_end = datetime(2019, 1, 2, 23, 59, 59, 999999, tzinfo=tz)

            print("start:", start, repr(start))
            print("expected_start:", expected_start, repr(expected_start))
            print("end:", end, repr(end))
            print("expected_end:", expected_end, repr(expected_end))

            assert (start, end) == (expected_start, expected_end)

    def test_category_choices(self):
        cat1 = utils.create_category("cat 1", slug="cat1")
        cat2 = utils.create_category("cat 2", slug="cat2")
        t1 = utils.create_test("cat 1 test", category=cat1)
        t2 = utils.create_test("cat 2 test", category=cat2)
        choices = filters.test_category_choices()
        assert choices == [(cat1.name, [(t1.pk, t1.name)]), (cat2.name, [(t2.pk, t2.name)])]

    def test_testdatafilter(self):
        f = filters.TestDataFilter()
        assert f.form.fields['test_list_instance__work_completed'].initial == "Last 365 days"

    def test_testdatafilter_qs(self):
        f = filters.TestDataFilter()
        f.form.cleaned_data = {'organization': 'foo'}
        f.filter_queryset(TestInstance.objects.all())
        assert f.form.cleaned_data['organization'] == "foo"
        assert 'organization' in f.form.cleaned_data

    def test_schedulingfilter_due_date(self):
        f = filters.UnitTestCollectionSchedulingFilter()
        assert f.form.fields['due_date'].widget.attrs['class'] == "futuredate"

    def test_dueandoverdue_unit_site_choices(self):

        s = utils.create_site()
        u = utils.create_unit(site=s)
        f = filters.UnitTestCollectionFilter()
        choices = [('%s :: %s' % (s.name, u.type.name), [(u.id, '%s :: %s' % (s.name, u.name))])]
        assert list(f.form.fields['unit'].choices) == choices

    def test_utcfilter(self):
        f = filters.TestListInstanceByUTCFilter()
        assert f.form.fields['work_completed'].widget.attrs['class'] == "pastdate"

    def test_inactive_utc_filters(self):
        """Ensure active/inactive units are filtered appropriately based on
        UTC active status"""

        u1 = utils.create_unit()
        u2 = utils.create_unit()
        utc1 = utils.create_unit_test_collection(unit=u1)
        utc2 = utils.create_unit_test_collection(unit=u2, active=False)
        qs = UnitTestCollection.objects.filter().all()

        active_expected = [(True, [utc1]), (False, [utc2]), (None, [utc1, utc2])]
        for active, expected_utcs in active_expected:

            for ft in [filters.UnitTestCollectionFilter, filters.UnitTestCollectionSchedulingFilter]:
                f = ft()
                f.form.cleaned_data = {'active': active}
                assert set(f.filter_queryset(qs)) == set(expected_utcs)

    def test_inactive_unit_filters(self):
        """Ensure active/inactive units are filtered appropriately based on
        unit active status"""

        u1 = utils.create_unit()
        u2 = utils.create_unit()
        u2.active = False
        u2.save()
        utc1 = utils.create_unit_test_collection(unit=u1)
        utc2 = utils.create_unit_test_collection(unit=u2)
        qs = UnitTestCollection.objects.filter().all()

        active_expected = [(True, [utc1]), (False, [utc2]), (None, [utc1, utc2])]
        for active, expected_utcs in active_expected:

            for ft in [filters.UnitTestCollectionFilter, filters.UnitTestCollectionSchedulingFilter]:
                f = ft()
                f.form.cleaned_data = {'active': active}
                assert set(f.filter_queryset(qs)) == set(expected_utcs)

    def test_inactive_ses_filters(self):
        """Ensure active/inactive units are filtered appropriately based on
        service event scheduel active status"""

        usa1 = sl_utils.create_unit_service_area()
        usa2 = sl_utils.create_unit_service_area()
        ses1 = sl_utils.create_service_event_schedule(unit_service_area=usa1)
        ses2 = sl_utils.create_service_event_schedule(unit_service_area=usa2, active=False)
        qs = ServiceEventSchedule.objects.filter().all()

        active_expected = [(True, [ses1]), (False, [ses2]), (None, [ses1, ses2])]
        for active, expected_ses in active_expected:
            f = filters.ScheduledServiceEventFilter()
            f.form.cleaned_data = {'active': active}
            assert set(f.filter_queryset(qs)) == set(expected_ses)

    def test_inactive_ses_unit_filters(self):
        """Ensure active/inactive units are filtered appropriately based on
        unit active status"""

        usa1 = sl_utils.create_unit_service_area()
        usa2 = sl_utils.create_unit_service_area()
        usa2.unit.active = False
        usa2.unit.save()
        ses1 = sl_utils.create_service_event_schedule(unit_service_area=usa1)
        ses2 = sl_utils.create_service_event_schedule(unit_service_area=usa2)
        qs = ServiceEventSchedule.objects.filter().all()

        active_expected = [(True, [ses1]), (False, [ses2]), (None, [ses1, ses2])]
        for active, expected_ses in active_expected:
            f = filters.ScheduledServiceEventFilter()
            f.form.cleaned_data = {'active': active}
            assert set(f.filter_queryset(qs)) == set(expected_ses)


class TestInstanceToFormFields(TestCase):

    def setUp(self):

        u = User.objects.create_superuser("super", "a@b.com", "password")
        self.saved_report = models.SavedReport.objects.create(
            title="test report",
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format='csv',
            filters={},
            created_by=u,
            modified_by=u,
            include_signature=False,
        )
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)
    def test_root_report_type(self):
        res = forms.serialize_savedreport(self.saved_report)
        assert res['root-report_type'] == ['select', qc.TestListInstanceSummaryReport.report_type]

    def test_root_report_title(self):
        res = forms.serialize_savedreport(self.saved_report)
        assert res['root-title'] == ['text', self.saved_report.title]

    def test_root_report_format(self):
        res = forms.serialize_savedreport(self.saved_report)
        assert res['root-report_format'] == ['select', self.saved_report.report_format]

    def test_root_include_sig(self):
        res = forms.serialize_savedreport(self.saved_report)
        assert res['root-include_signature'] == ['checkbox', self.saved_report.include_signature]

    def test_root_visible_to(self):
        g = Group.objects.create(name="group")
        self.saved_report.visible_to.add(g)
        res = forms.serialize_savedreport(self.saved_report)
        assert res['root-visible_to'] == ['select', [g.pk]]

    def test_daterange(self):
        sr = models.SavedReport(report_type=qc.TestListInstanceSummaryReport.report_type)
        sr.filters = {'work_completed': ["1 Jan 2019", "2 Jan 2019"]}
        res = forms.serialize_savedreport(sr)
        assert res['work_completed'] == ['text', '01 Jan 2019 - 02 Jan 2019']


class TestReportToFormFields(TestCase):

    def setUp(self):

        self.report = qc.TestListInstanceSummaryReport()
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)

    def test_daterange(self):
        report = qc.TestListInstanceSummaryReport(report_opts={'work_completed': ["1 Jan 2019", "2 Jan 2019"]})
        res = forms.serialize_report(report)
        assert res['work_completed'] == ['text', '01 Jan 2019 - 02 Jan 2019']

    def test_visible_to(self):
        g = Group.objects.create(name="group")
        base_opts = {'visible_to': Group.objects.all()}
        report = qc.TestListInstanceSummaryReport(base_opts=base_opts)
        res = forms.serialize_report(report)
        assert res['root-visible_to'] == ['select', [g.pk]]

    def test_root_include_sig(self):
        base_opts = {'include_signature': False}
        report = qc.TestListInstanceSummaryReport(base_opts=base_opts)
        res = forms.serialize_report(report)
        assert res['root-include_signature'] == ['checkbox', False]


class TestSerializeFormData(TestCase):

    def test_queryset(self):
        """Queryset should be serialized as list of pks"""
        g = Group.objects.create(name="group")
        data = {'groups': Group.objects.all()}
        serialized = forms.serialize_form_data(data)
        assert json.loads(serialized) == {'groups': [g.pk]}

    def test_object(self):
        """Model instance should be serialized as instace pk"""
        g = Group.objects.create(name="group")
        data = {'group': g}
        serialized = forms.serialize_form_data(data)
        assert json.loads(serialized) == {'group': g.pk}

    def test_list(self):
        """iterable of objects without pk attribute should be returned as list"""
        data = {'list': ['a', 'b', 'c']}
        serialized = forms.serialize_form_data(data)
        assert json.loads(serialized) == data


class TestBaseReport(TestCase):

    def test_meta_missing(self):
        with self.assertRaises(TypeError):

            class InvalidReport(metaclass=reports.ReportMeta):
                filter_class = None
                category = "General"
                description = "Generic QATrack+ Report"
                name = ""
                report_type = ""
                extra_form = None
                formats = []

    def test_base_filter_form_valid(self):
        assert reports.BaseReport().filter_form_valid(None)

    def test_get_queryset(self):
        """get_queryset should return null for BaseReport"""
        assert reports.BaseReport().get_queryset() is None

    def test_get_filter_form_null(self):
        """get_filter_form should return null for BaseReport"""
        assert reports.BaseReport().get_filter_form() is None

    def test_get_template(self):
        """By default retrieve html report template"""
        t = reports.BaseReport().get_template()
        assert t.template.name == "reports/html_report.html"

    def test_get_filename(self):
        """By default filename is qatrack-report.ftype"""
        assert reports.BaseReport().get_filename("pdf") == "qatrack-report.pdf"

    def test_get_report_url(self):
        Site.objects.update(domain="example.com")
        url = reports.BaseReport().get_report_url()
        assert url == 'http://example.com/reports/?opts=%7B%7D'

    def test_plain_property(self):
        """If report.html is truthy, report.plain should be False"""
        rep = reports.BaseReport()
        rep.report_format = "csv"
        assert rep.plain is True
        assert rep.html is False

    def test_html_property(self):
        """If report.html is truthy, report.plain should be False"""
        rep = reports.BaseReport()
        rep.report_format = "html"
        assert rep.plain is False
        assert rep.html is True

    def test_make_html_url(self):
        Site.objects.update(domain="example.com")
        rep = reports.BaseReport()
        rep.report_format = "html"
        url = rep.make_url("foo/bar", text="foo", title="bar")
        assert url == '<a href="http://example.com/foo/bar" title="bar">foo</a>'

    def test_make_plain_url(self):
        Site.objects.update(domain="example.com")
        rep = reports.BaseReport()
        rep.report_format = "csv"
        url = rep.make_url("/foo/bar", text="foo", title="bar")
        assert url == 'http://example.com/foo/bar'

    def test_default_detail_value_format_none(self):
        rep = reports.BaseReport()
        rep.report_format = "html"
        assert rep.default_detail_value_format(None) == "<em>No Filter</em>"

    def test_default_detail_value_format_str(self):
        assert reports.BaseReport().default_detail_value_format("foo") == "foo"

    @override_settings(TIME_ZONE="America/Toronto")
    def test_default_detail_value_format_datetime_utc(self):
        dt = datetime(2019, 1, 2, 2, 0, tzinfo=timezone.utc)
        assert reports.BaseReport().default_detail_value_format(dt) == "01 Jan 2019"

    @override_settings(TIME_ZONE="America/Toronto")
    def test_default_detail_value_format_datetime_naive(self):
        dt = datetime(2019, 1, 2, 2, 0)
        assert reports.BaseReport().default_detail_value_format(dt) == "02 Jan 2019"

    @override_settings(TIME_ZONE="America/Toronto")
    def test_default_detail_value_format_datetime_range_utc(self):
        dt1 = datetime(2019, 1, 2, 2, 0, tzinfo=timezone.utc)
        dt2 = datetime(2019, 1, 3, 2, 0, tzinfo=timezone.utc)
        assert reports.BaseReport().default_detail_value_format([dt1, dt2]) == "01 Jan 2019 - 02 Jan 2019"

    @override_settings(TIME_ZONE="America/Toronto")
    def test_default_detail_value_format_datetime_range_naive(self):
        dt1 = datetime(2019, 1, 2, 2, 0)
        dt2 = datetime(2019, 1, 3, 2, 0)
        assert reports.BaseReport().default_detail_value_format([dt1, dt2]) == "02 Jan 2019 - 03 Jan 2019"

    def test_default_detail_value_format_iterable(self):
        assert reports.BaseReport().default_detail_value_format([1, 2]) == "1, 2"

    def test_default_detail_value_format_integer(self):
        assert reports.BaseReport().default_detail_value_format(1) == "1"

    def test_get_report_details_no_filter_set(self):
        assert reports.BaseReport().get_report_details() == []

    def test_to_html(self):
        assert 'class="container-fluid"' in reports.BaseReport().to_html()

    @mock.patch("qatrack.reports.reports.chrometopdf")
    def test_to_pdf(self, chrometopdf):
        reports.BaseReport().to_pdf()
        assert 'class="container-fluid"' in chrometopdf.call_args[0][0]

    def test_to_csv(self):
        rep = reports.BaseReport()
        rep.to_table = lambda x: [[1]]
        csv = rep.to_csv()
        assert isinstance(csv, io.StringIO)
        assert csv.tell() == 0

    def test_to_xslx(self):
        rep = reports.BaseReport()

        def to_table(self):
            return [
                [1, "http://www.example.com/" + "a" * 255,
                 dt_timezone.now(), dt_timezone.localdate()],
                [2, {
                    'foo': 'bar'
                }],
            ]

        rep.to_table = to_table
        xls = rep.to_xlsx()
        assert isinstance(xls, io.BytesIO)
        assert xls.tell() == 0
def select2_choose_by_text(driver, container_selector, text, timeout=5):
    # 1. Клик върху select2 контейнера
    el = driver.find_element(By.CSS_SELECTOR, container_selector)
    driver.execute_script("arguments[0].scrollIntoView(true);", el)
    el.click()
    # 2. Изчакай да се появи search box-a на select2 (input поле)
    input_box = WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".select2-search__field"))
    )
    # 3. Въвеждаме текста и натискаме ENTER
    input_box.send_keys(text)
    input_box.send_keys(Keys.ENTER)

class TestReportInterface(BaseQATests):

    def setUp(self):
        super().setUp()
        self.login()
        self.open(reverse("reports"))
        self.wait.until(lambda driver: "/reports" in driver.current_url)
        self.wait.until(e_c.presence_of_element_located((By.ID, 'select2-id_root-report_type-container')))

    def test_report_preview(self):
        """Select report and make sure it previews"""

        wait = WebDriverWait(self.driver, 20)
        el = self.driver.find_element(By.CSS_SELECTOR, "#select2-id_root-report_type-container")
        self.driver.execute_script("arguments[0].scrollIntoView();", el)
        el.click()
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#select2-id_root-report_type-container"))).click()

        wait = WebDriverWait(self.driver, 20)
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".select2-results__option")))


        options = self.driver.find_elements(By.CSS_SELECTOR, ".select2-results__option")
        for option in options:
            if option.text.strip() == qc.TestListInstanceSummaryReport.name.strip():
                option.click()
                break


        self.wait.until(EC.presence_of_element_located((By.ID, 'id_work_completed')))
        self.click("preview")
        self.driver.find_element(By.CSS_SELECTOR, '#report .container-fluid')


    def test_save_report(self):
        wait = WebDriverWait(self.driver, 20)
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#select2-id_root-report_type-container")))

        select2_choose_by_text(
            self.driver,
            "#select2-id_root-report_type-container",
            qc.TestListInstanceSummaryReport.name
        )
        wait = WebDriverWait(self.driver, 20)
        wait.until(e_c.presence_of_element_located((By.ID, 'id_work_completed')))
        assert models.SavedReport.objects.count() == 0
        self.click("save")
        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'success-message')))
        assert models.SavedReport.objects.count() == 1
        sr = models.SavedReport.objects.first()
        self.wait.until(e_c.presence_of_element_located((By.ID, f'report-id-{sr.pk}')))

    def test_save_report_with_note(self):
        """Ensure adding notes to saved reports works"""
        wait = WebDriverWait(self.driver, 20)
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#id_root-report_type")))
        self.select_by_text('id_root-report_type', qc.TestListInstanceSummaryReport.name)
        self.wait.until(e_c.presence_of_element_located((By.ID, 'id_work_completed')))
        self.click("add-note")
        self.wait.until(e_c.presence_of_element_located((By.ID, 'id_reportnote_set-0-heading')))
        self.send_keys("id_reportnote_set-0-heading", "heading")
        self.send_keys("id_reportnote_set-0-content", "content")

        assert models.ReportNote.objects.count() == 0
        self.click("save")
        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'success-message')))
        expected_notes = [{"heading": "heading", "content": "content"}]
        assert list(models.ReportNote.objects.values("heading", "content")) == expected_notes

    def test_save_report_with_note_repeated_saves(self):
        """Ensure repeated saves only create one note"""
        wait = WebDriverWait(self.driver, 20)
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#id_root-report_type")))
        self.select_by_text('id_root-report_type', qc.TestListInstanceSummaryReport.name)
        self.wait.until(e_c.presence_of_element_located((By.ID, 'id_work_completed')))
        self.click("add-note")
        self.wait.until(e_c.presence_of_element_located((By.ID, 'id_reportnote_set-0-heading')))
        self.send_keys("id_reportnote_set-0-heading", "heading")
        self.send_keys("id_reportnote_set-0-content", "content")

        assert models.ReportNote.objects.count() == 0
        for i in range(3):
            self.click("save")
            self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'success-message')))
        expected_notes = [{"heading": "heading", "content": "content"}]
        assert list(models.ReportNote.objects.values("heading", "content")) == expected_notes

    def test_load_report(self):
        """Select report from table and make sure it loads"""

        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        models.ReportNote.objects.create(
            report=sr,
            heading="heading",
            content="content",
        )

        # need to reload page to get report table
        self.driver.refresh()
        WebDriverWait(self.driver, 30).until(
            e_c.presence_of_element_located((By.ID, f'report-id-{sr.pk}'))
        )
        self.click('report-id-%s' % sr.pk)
        wc = self.driver.find_element_by_id('id_work_completed')
        assert wc.get_attribute("value") == "02 Jan 1989 - 04 Jan 1990"
        heading = self.driver.find_element_by_id("id_reportnote_set-0-heading")
        assert heading.get_attribute("value") == "heading"
        content = self.driver.find_element_by_id("id_reportnote_set-0-content")
        assert content.get_attribute("value") == "content"

    def test_load_report_edit_note(self):
        """Select report from table, edit its note and resave it"""

        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        models.ReportNote.objects.create(
            report=sr,
            heading="heading",
            content="content",
        )

        # need to reload page to get report table
        self.driver.refresh()
        WebDriverWait(self.driver, 30).until(
            e_c.presence_of_element_located((By.ID, f'report-id-{sr.pk}'))
        )
        self.click('report-id-%s' % sr.pk)
        heading = self.driver.find_element_by_id("id_reportnote_set-0-heading")
        heading.send_keys(" add some new text")
        self.click("save")
        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'success-message')))
        expected_notes = [{"heading": "heading add some new text", "content": "content"}]
        assert list(models.ReportNote.objects.values("heading", "content")) == expected_notes

    def test_load_report_delete_note(self):
        """Select report from table, delete a note and then save it """

        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        models.ReportNote.objects.create(
            report=sr,
            heading="heading",
            content="content",
        )

        # need to reload page to get report table
        self.driver.refresh()
        WebDriverWait(self.driver, 30).until(
            e_c.presence_of_element_located((By.ID, f'report-id-{sr.pk}'))
        )
        self.click('report-id-%s' % sr.pk)
        self.click("id_reportnote_set-remove-0")
        self.click("save")
        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'success-message')))
        assert models.ReportNote.objects.count() == 0

    def test_load_report_add_new_note_delete_old_note(self):
        """Ensure we can both add and delete notes in a single save"""

        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        models.ReportNote.objects.create(
            report=sr,
            heading="heading",
            content="content",
        )

        # need to reload page to get report table
        self.driver.refresh()
        WebDriverWait(self.driver, 30).until(
            e_c.presence_of_element_located((By.ID, f'report-id-{sr.pk}'))
        )
        self.click('report-id-%s' % sr.pk)
        self.click("add-note")
        self.wait.until(e_c.presence_of_element_located((By.ID, 'id_reportnote_set-1-heading')))
        self.send_keys("id_reportnote_set-1-heading", "heading new")
        self.send_keys("id_reportnote_set-1-content", "content new")
        self.click("id_reportnote_set-remove-0")
        self.click("save")
        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'success-message')))
        expected_notes = [{"heading": "heading new", "content": "content new"}]
        assert list(models.ReportNote.objects.values("heading", "content")) == expected_notes

    def test_schedule_report(self):
        """Ensure scheduling a savedreport works"""

        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        # need to reload page to get report table
        self.driver.refresh()

        self.click('report-id-%s' % sr.pk)

        self.click('report-id-%s-schedule' % sr.pk)

        self.select_by_index('id_schedule-time', 1)
        self.driver.find_element_by_id("id_schedule-emails").send_keys("a@b.com")

        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'add-date')))
        self.driver.find_element_by_class_name("add-date").click()

        self.click("schedule")

        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'alert-success')))
        sched = str(models.ReportSchedule.objects.first().schedule)
        today_str = dt_timezone.localtime(dt_timezone.now()).strftime("%Y%m%d")
        print("sched:", sched)
        print("today_str:", today_str)
        assert today_str in sched

    def test_clear_schedule(self):
        """Test clearing the schedule from a saved report"""

        sr = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        rec = "RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE"
        models.ReportSchedule.objects.create(
            report=sr,
            time="00:00:00",
            schedule=rec,
            created_by=self.user,
            modified_by=self.user,
        )

        # need to reload page to get report table
        self.driver.refresh()
        print(self.driver.page_source)
        WebDriverWait(self.driver, 30).until(
            e_c.presence_of_element_located((By.ID, f'report-id-{sr.pk}'))
        )

        self.click("report-id-%s-schedule" % sr.pk)
        time.sleep(1)

        self.click("clear-schedule")
        self.wait.until(e_c.presence_of_element_located((By.CLASS_NAME, 'alert-success')))
        assert models.ReportSchedule.objects.count() == 0


class TestSavedReportAdmin:

    def test_has_add_perm(self):
        site = AdminSite()
        adm = admin.SavedReportAdmin(models.SavedReport, site)
        assert not adm.has_add_permission(None)

    def test_report_schedule_form(self):
        form = admin.ReportScheduleForm()
        form.cleaned_data = {}
        form.clean()
        assert "You must select" in form.errors['__all__'][0]


class TestReportScheduleAdmin(TestCase):

    def setUp(self):
        site = AdminSite()
        self.admin = admin.ReportScheduleAdmin(models.ReportSchedule, site)
        r = models.SavedReport(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
        )
        self.rs = models.ReportSchedule(report=r)
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)
    def test_get_report_type(self):
        assert self.admin.get_report_type(self.rs) == qc.TestListInstanceSummaryReport.name

    def test_get_report_format(self):
        assert self.admin.get_report_format(self.rs) == "PDF"

    def test_get_report_title(self):
        assert self.admin.get_report_title(self.rs) == "title"


class TestReportModels(TestCase):

    def setUp(self):

        self.user = User.objects.create_superuser("user", "a@b.com", "password")
        self.report = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)
    def test_savedreport_str(self):
        assert str(self.report) == "#%d. title - Test List Instance Summary - PDF" % self.report.pk

def tearDown(self):
    self.driver.quit()

class TestReportTasks(TestCase):

    def setUp(self):

        self.user = User.objects.create_superuser("user", "a@b.com", "password")
        options = FirefoxOptions()
        options.add_argument("--headless")
        self.driver = webdriver.Firefox(options=options)
        self.report = models.SavedReport.objects.create(
            report_type=qc.TestListInstanceSummaryReport.report_type,
            report_format="pdf",
            title="title",
            filters={'work_completed': ['2 Jan 1989', '4 Jan 1990']},
            created_by=self.user,
            modified_by=self.user,
        )
        self.schedule = models.ReportSchedule.objects.create(
            report=self.report,
            time="00:00",
            schedule="RRULE:FREQ=DAILY",
            created_by=self.user,
            modified_by=self.user,
        )
        self.schedule.emails = "a@b.com"
        self.schedule.save()

        # # delete preconfigured schedules to make counting easier
        patcher = patch('qatrack.reports.tasks.send_report.apply_async')
        self.mock_apply_async = patcher.start()
        self.addCleanup(patcher.stop)
        tearDown(self)

    def test_send_report(self):
        now = dt_timezone.now()
        tasks.send_report(self.schedule.pk)
        self.schedule.refresh_from_db()
        assert self.schedule.last_sent >= now
        assert "QATrack+ Reports:" in mail.outbox[0].subject
        tearDown(self)

    def test_send_report_non_existent(self):
        tasks.send_report(self.schedule.pk + 1)
        self.schedule.refresh_from_db()
        assert self.schedule.last_sent is None
        assert len(mail.outbox) == 0

    def test_send_report_no_recipients(self):
        self.schedule.emails = ""
        self.schedule.save()
        tasks.send_report(self.schedule.pk)
        self.schedule.refresh_from_db()
        assert self.schedule.last_sent is None
        assert len(mail.outbox) == 0

    def test_schedule_report(self):
        next_run = dt_timezone.now() + dt_timezone.timedelta(hours=1)

        with patch('qatrack.reports.tasks.send_report.apply_async') as mock_apply_async:
            mock_apply_async.return_value = MagicMock(id="test-task-id")
            tasks.schedule_report(self.schedule, next_run)
            assert mock_apply_async.called, "Celery задачата не беше насрочена!"
            call_args = mock_apply_async.call_args
            assert call_args is not None


    def test_run_reports(self):
        now = dt_timezone.localtime(dt_timezone.now())
        self.schedule.time = (now + dt_timezone.timedelta(minutes=5)).strftime("%H:%M")
        self.schedule.save()

        with patch('qatrack.reports.tasks.send_report.apply_async') as mock_apply_async:
            mock_apply_async.return_value = MagicMock(id="test-task-id")
            tasks.run_reports()
            assert mock_apply_async.called, "Celery задачата не беше насрочена!"
            tearDown(self)

    def test_run_reports_later(self):
        now = dt_timezone.localtime(dt_timezone.now())
        # Задача за след 25 минути (още не трябва да се пуска)
        self.schedule.time = (now + dt_timezone.timedelta(minutes=25)).strftime("%H:%M")
        self.schedule.save()
        tearDown(self)

        with patch('qatrack.reports.tasks.send_report.apply_async') as mock_apply_async:
            mock_apply_async.return_value = MagicMock(id="test-task-id")
            tasks.run_reports()
            assert not mock_apply_async.called, "Celery задачата НЕ трябва да бъде насрочена!"
            tearDown(self)

