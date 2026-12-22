import pytest
from django.test import Client
from django.urls import reverse

from apps.authentication.models import User, StaffProfile


@pytest.mark.django_db
class TestAdminUserAndStaffCreation:
    """Tests Django Admin user + staff profile creation and edit workflows."""

    @pytest.fixture(autouse=True)
    def setup_superadmin(self):
        self.superadmin = User.objects.create_superuser(
            email='superadmin@manohargrand.com',
            password='SuperAdminPassword123!',
            first_name='Super',
            last_name='Admin',
        )
        self.client = Client()
        self.client.force_login(self.superadmin)

    def test_admin_add_user_popup_succeeds_with_password1_and_password2(self):
        url = reverse('admin:authentication_user_add') + '?_to_field=id&_popup=1'
        get_resp = self.client.get(url)
        assert get_resp.status_code == 200
        content = get_resp.content.decode('utf-8')
        assert 'name="password1"' in content
        assert 'name="password2"' in content
        assert 'name="email"' in content
        assert 'staff_profile-TOTAL_FORMS' not in content

        post_data = {
            '_to_field': 'id',
            '_popup': '1',
            'email': 'manohargrand2@gmail.com',
            'password1': 'Mgrand@1234',
            'password2': 'Mgrand@1234',
            'first_name': 'Front',
            'last_name': 'Desk',
            'phone': '9876543210',
            'is_staff': 'on',
            'is_active': 'on',
        }
        post_resp = self.client.post(url, data=post_data)
        assert post_resp.status_code == 200
        assert 'django-admin-popup-response-constants' in post_resp.content.decode('utf-8')

        created_user = User.objects.get(email='manohargrand2@gmail.com')
        assert created_user.check_password('Mgrand@1234')
        assert created_user.is_staff is True
        assert created_user.is_active is True

    def test_admin_add_user_with_staff_profile_inline_succeeds_and_sets_is_staff(self):
        url = reverse('admin:authentication_user_add')
        post_data = {
            'email': 'reception2@manohargrand.com',
            'password1': 'Mgrand@1234',
            'password2': 'Mgrand@1234',
            'first_name': '',
            'last_name': '',
            'phone': '',
            'is_active': 'on',
            # Intentionally omit is_staff to verify StaffProfile inline promotes is_staff=True
            'customer_profile-TOTAL_FORMS': '1',
            'customer_profile-INITIAL_FORMS': '0',
            'customer_profile-MIN_NUM_FORMS': '0',
            'customer_profile-MAX_NUM_FORMS': '1',
            'staff_profile-TOTAL_FORMS': '1',
            'staff_profile-INITIAL_FORMS': '0',
            'staff_profile-MIN_NUM_FORMS': '0',
            'staff_profile-MAX_NUM_FORMS': '1',
            'staff_profile-0-role': 'receptionist',
            'staff_profile-0-employee_id': '001',
            'staff_profile-0-is_active_duty': 'on',
        }
        post_resp = self.client.post(url, data=post_data)
        assert post_resp.status_code == 302

        created_user = User.objects.get(email='reception2@manohargrand.com')
        assert created_user.check_password('Mgrand@1234')
        assert created_user.is_staff is True
        assert created_user.staff_profile.role == 'receptionist'
        assert created_user.staff_profile.employee_id == '001'
        assert created_user.staff_profile.is_active_duty is True

    def test_admin_add_staff_profile_for_existing_user_sets_is_staff(self):
        user = User.objects.create_user(
            email='staffmember@manohargrand.com',
            password='Mgrand@1234',
            is_staff=False,
        )
        url = reverse('admin:authentication_staffprofile_add')
        post_resp = self.client.post(url, data={
            'user': str(user.id),
            'role': 'manager',
            'employee_id': 'MGR-002',
            'is_active_duty': 'on',
        })
        assert post_resp.status_code == 302

        user.refresh_from_db()
        assert user.is_staff is True
        assert StaffProfile.objects.filter(user=user, employee_id='MGR-002', role='manager').exists()

    def test_admin_change_user_loads_and_saves_cleanly(self):
        user = User.objects.create_user(
            email='editme@manohargrand.com',
            password='Mgrand@1234',
            is_staff=True,
        )
        url = reverse('admin:authentication_user_change', args=[user.pk])
        get_resp = self.client.get(url)
        assert get_resp.status_code == 200
