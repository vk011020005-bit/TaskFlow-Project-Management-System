from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import (
    Project,
    Task,
    TaskComment,
    TaskActivity,
    TaskNotification,
)


User = get_user_model()


class ProjectModelTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username='testadmin',
            password='Test@12345',
            role='ADMIN'
        )

        self.member = User.objects.create_user(
            username='testmember',
            password='Test@12345',
            role='TEAM_MEMBER'
        )

        self.project = Project.objects.create(
            name='Test Project',
            description='Project testing',
            start_date=date(2026, 12, 1),
            due_date=date(2026, 12, 31),
            created_by=self.admin
        )

        self.task = Task.objects.create(
            title='Test Task',
            description='Task testing',
            project=self.project,
            assigned_to=self.member,
            due_date=date(2026, 12, 20)
        )

    def test_project_creation(self):
        self.assertEqual(self.project.name, 'Test Project')

    def test_task_creation(self):
        self.assertEqual(self.task.title, 'Test Task')

    def test_task_default_status(self):
        self.assertEqual(self.task.status, 'PENDING')

    def test_task_default_priority(self):
        self.assertEqual(self.task.priority, 'MEDIUM')

    def test_task_assignment(self):
        self.assertEqual(self.task.assigned_to, self.member)

    def test_project_task_relationship(self):
        self.assertEqual(self.project.tasks.count(), 1)

    def test_project_string_representation(self):
        self.assertEqual(str(self.project), 'Test Project')

    def test_task_string_representation(self):
        self.assertEqual(str(self.task), 'Test Task')


class ProjectPermissionTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username='permissionadmin',
            password='Test@12345',
            role='ADMIN'
        )

        self.manager = User.objects.create_user(
            username='permissionmanager',
            password='Test@12345',
            role='PROJECT_MANAGER'
        )

        self.member = User.objects.create_user(
            username='permissionmember',
            password='Test@12345',
            role='TEAM_MEMBER'
        )

    def test_team_member_cannot_create_project(self):
        self.client.login(
            username='permissionmember',
            password='Test@12345'
        )

        response = self.client.get(reverse('create_project'))

        self.assertEqual(response.status_code, 302)

    def test_admin_can_access_create_project(self):
        self.client.login(
            username='permissionadmin',
            password='Test@12345'
        )

        response = self.client.get(reverse('create_project'))

        self.assertEqual(response.status_code, 200)

    def test_project_manager_can_access_create_project(self):
        self.client.login(
            username='permissionmanager',
            password='Test@12345'
        )

        response = self.client.get(reverse('create_project'))

        self.assertEqual(response.status_code, 200)