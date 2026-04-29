from django.contrib.auth.models import Group, User
from django.test import TestCase

from .roles import ROLE_ADMIN, ROLE_CLIENT, ROLE_GUEST, ROLE_MANAGER, get_user_role


class RoleDetectionTests(TestCase):
    def test_guest_role_for_anonymous_user(self):
        class Anonymous:
            is_authenticated = False

        self.assertEqual(get_user_role(Anonymous()), ROLE_GUEST)

    def test_superuser_is_admin(self):
        user = User.objects.create_superuser(username='admin', password='pass')

        self.assertEqual(get_user_role(user), ROLE_ADMIN)

    def test_manager_group_is_detected(self):
        user = User.objects.create_user(username='manager', password='pass')
        group, _ = Group.objects.get_or_create(name='Менеджеры')
        user.groups.add(group)

        self.assertEqual(get_user_role(user), ROLE_MANAGER)

    def test_regular_authenticated_user_is_client(self):
        user = User.objects.create_user(username='client', password='pass')

        self.assertEqual(get_user_role(user), ROLE_CLIENT)
