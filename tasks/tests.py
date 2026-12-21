from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Project, Tag, Task


class TaskTrackerFullAPITests(APITestCase):
    def setUp(self):
        self.user_owner = User.objects.create_user(
            username="owner", password="StrongPassword123!"
        )
        self.user_other = User.objects.create_user(
            username="other", password="StrongPassword123!"
        )

        self.project_owner = Project.objects.create(
            name="Проект владельца", owner=self.user_owner
        )
        self.project_other = Project.objects.create(
            name="Чужой проект", owner=self.user_other
        )

        self.tag_backend = Tag.objects.create(name="backend", owner=self.user_owner)

        self.task_todo = Task.objects.create(
            project=self.project_owner,
            title="Написать тесты",
            status=Task.Status.TODO,
            priority=Task.Priority.HIGH,
        )
        self.task_todo.tags.add(self.tag_backend)

        self.task_done = Task.objects.create(
            project=self.project_owner,
            title="Настроить Swagger",
            status=Task.Status.DONE,
            priority=Task.Priority.LOW,
        )

        self.task_other = Task.objects.create(
            project=self.project_other,
            title="Секретная чужая задача",
            status=Task.Status.TODO,
        )

    # --- 1. Авторизация и регистрация ---

    def test_anonymous_user_cannot_access_api(self):
        for route_name in ("project-list", "task-list", "tag-list"):
            response = self.client.get(reverse(route_name))
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_register_and_obtain_jwt_token(self):
        register_url = reverse("auth_register")
        register_data = {
            "username": "new_dev",
            "email": "dev@example.com",
            "password": "SuperSecurePassword123!",
            "password2": "SuperSecurePassword123!",
        }
        reg_response = self.client.post(register_url, register_data, format="json")
        self.assertEqual(reg_response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", reg_response.data)

        token_response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "new_dev", "password": "SuperSecurePassword123!"},
            format="json",
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", token_response.data)
        self.assertIn("refresh", token_response.data)

    def test_register_fails_when_passwords_do_not_match(self):
        response = self.client.post(
            reverse("auth_register"),
            {
                "username": "bad_user",
                "password": "SuperSecurePassword123!",
                "password2": "AnotherPassword123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_fails_with_wrong_password(self):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "owner", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- 2. Проекты и статистика ---

    def test_create_project_sets_current_user_as_owner(self):
        self.client.force_authenticate(user=self.user_owner)
        response = self.client.post(
            reverse("project-list"),
            {"name": "Новый проект", "owner": self.user_other.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["owner"], self.user_owner.id)

    def test_user_cannot_access_or_delete_other_project(self):
        self.client.force_authenticate(user=self.user_owner)
        url = reverse("project-detail", args=[self.project_other.id])

        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_project_stats_endpoint(self):
        self.client.force_authenticate(user=self.user_owner)
        now = timezone.now()

        Task.objects.create(
            project=self.project_owner,
            title="Просроченная задача",
            status=Task.Status.IN_PROGRESS,
            deadline=now - timedelta(days=1),
        )
        Task.objects.create(
            project=self.project_owner,
            title="Выполненная вовремя",
            status=Task.Status.DONE,
            deadline=now - timedelta(days=2),
        )

        url = reverse("project-stats", args=[self.project_owner.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["project_id"], self.project_owner.id)
        self.assertEqual(response.data["total_tasks"], 4)
        self.assertEqual(response.data["todo_tasks"], 1)
        self.assertEqual(response.data["in_progress_tasks"], 1)
        self.assertEqual(response.data["done_tasks"], 2)
        self.assertEqual(response.data["overdue_tasks"], 1)

    def test_user_cannot_view_other_project_stats(self):
        self.client.force_authenticate(user=self.user_owner)
        url = reverse("project-stats", args=[self.project_other.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- 3. Теги ---

    def test_create_tag_and_prevent_duplicate(self):
        self.client.force_authenticate(user=self.user_owner)
        url = reverse("tag-list")

        ok_response = self.client.post(url, {"name": "devops"}, format="json")
        self.assertEqual(ok_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ok_response.data["owner"], self.user_owner.id)

        dup_response = self.client.post(url, {"name": "backend"}, format="json")
        self.assertEqual(dup_response.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(user=self.user_other)
        other_ok = self.client.post(url, {"name": "backend"}, format="json")
        self.assertEqual(other_ok.status_code, status.HTTP_201_CREATED)

        bad_task_resp = self.client.post(
            reverse("task-list"),
            {
                "project": self.project_other.id,
                "title": "Задача с чужим тегом",
                "tags": [self.tag_backend.id],
            },
            format="json",
        )
        self.assertEqual(bad_task_resp.status_code, status.HTTP_400_BAD_REQUEST)

    # --- 4. Задачи, права, кастомные actions, фильтры и пагинация ---

    def test_create_update_and_delete_own_task(self):
        self.client.force_authenticate(user=self.user_owner)

        create_resp = self.client.post(
            reverse("task-list"),
            {
                "project": self.project_owner.id,
                "title": "Проверить CRUD",
                "tags": [self.tag_backend.id],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        task_id = create_resp.data["id"]

        detail_url = reverse("task-detail", args=[task_id])
        patch_resp = self.client.patch(detail_url, {"status": "done"}, format="json")
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["status"], "done")

        del_resp = self.client.delete(detail_url)
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)

    def test_user_sees_only_own_tasks(self):
        self.client.force_authenticate(user=self.user_owner)
        response = self.client.get(reverse("task-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        titles = {item["title"] for item in response.data["results"]}
        self.assertNotIn("Секретная чужая задача", titles)

    def test_user_cannot_retrieve_other_user_task(self):
        self.client.force_authenticate(user=self.user_owner)
        url = reverse("task-detail", args=[self.task_other.id])
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_create_or_move_task_in_other_project(self):
        self.client.force_authenticate(user=self.user_owner)

        create_resp = self.client.post(
            reverse("task-list"),
            {"project": self.project_other.id, "title": "Взлом"},
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_403_FORBIDDEN)

        move_resp = self.client.patch(
            reverse("task-detail", args=[self.task_todo.id]),
            {"project": self.project_other.id},
            format="json",
        )
        self.assertEqual(move_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_complete_task_action(self):
        self.client.force_authenticate(user=self.user_owner)
        url = reverse("task-complete", args=[self.task_todo.id])

        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], Task.Status.DONE)

        self.task_todo.refresh_from_db()
        self.assertEqual(self.task_todo.status, Task.Status.DONE)

    def test_user_cannot_complete_other_user_task(self):
        self.client.force_authenticate(user=self.user_owner)
        url = reverse("task-complete", args=[self.task_other.id])

        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_overdue_tasks_action(self):
        self.client.force_authenticate(user=self.user_owner)

        now = timezone.now()
        overdue_task = Task.objects.create(
            project=self.project_owner,
            title="Горящий дедлайн",
            status=Task.Status.TODO,
            deadline=now - timedelta(hours=3),
        )
        Task.objects.create(
            project=self.project_owner,
            title="Уже закрыта",
            status=Task.Status.DONE,
            deadline=now - timedelta(days=1),
        )
        Task.objects.create(
            project=self.project_other,
            title="Чужой дедлайн",
            status=Task.Status.TODO,
            deadline=now - timedelta(days=1),
        )
        url = reverse("task-overdue")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], overdue_task.id)

    def test_filter_search_and_ordering(self):
        self.client.force_authenticate(user=self.user_owner)

        url = reverse("task-list")
        filtered = self.client.get(url, {"status": "todo", "search": "тесты"})
        self.assertEqual(filtered.data["count"], 1)
        self.assertEqual(filtered.data["results"][0]["title"], "Написать тесты")
        ordered = self.client.get(url, {"ordering": "priority"})
        priorities = [item["priority"] for item in ordered.data["results"]]
        self.assertEqual(priorities, [1, 3])

    def test_tasks_pagination(self):
        self.client.force_authenticate(user=self.user_owner)

        Task.objects.bulk_create(
            [
                Task(project=self.project_owner, title=f"Задача {i}")
                for i in range(10)
            ]
        )
        response = self.client.get(reverse("task-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 12)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNotNone(response.data["next"])

