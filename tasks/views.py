from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Project, Tag, Task
from .serializers import (
    ProjectSerializer,
    ProjectStatsSerializer,
    RegisterSerializer,
    TagSerializer,
    TaskSerializer,
)


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return Project.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @extend_schema(responses=ProjectStatsSerializer)
    @action(detail=True, methods=["get"], url_path="stats")
    def stats(self, request, pk=None):
        project = self.get_object()
        now = timezone.now()

        agg = project.tasks.aggregate(
            total_tasks=Count("id"),
            todo_tasks=Count("id", filter=Q(status=Task.Status.TODO)),
            in_progress_tasks=Count("id", filter=Q(status=Task.Status.IN_PROGRESS)),
            done_tasks=Count("id", filter=Q(status=Task.Status.DONE)),
            overdue_tasks=Count(
                "id",
                filter=Q(deadline__lt=now) & ~Q(status=Task.Status.DONE),
            ),
        )

        data = {
            "project_id": project.id,
            "project_name": project.name,
            **agg,
        }
        serializer = ProjectStatsSerializer(data)
        return Response(serializer.data)


class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer

    def get_queryset(self):
        return Tag.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    filterset_fields = ("status", "priority", "project", "tags")
    search_fields = ("title", "description")
    ordering_fields = ("deadline", "priority", "created_at")

    def get_queryset(self):
        return (
            Task.objects.filter(project__owner=self.request.user)
            .select_related("project")
            .prefetch_related("tags")
        )

    def perform_create(self, serializer):
        project = serializer.validated_data["project"]
        if project.owner != self.request.user:
            raise PermissionDenied("Нельзя добавлять задачи в чужой проект.")
        serializer.save()

    def perform_update(self, serializer):
        project = serializer.validated_data.get("project")
        if project and project.owner != self.request.user:
            raise PermissionDenied("Нельзя переносить задачу в чужой проект.")
        serializer.save()

    @extend_schema(request=None, responses=TaskSerializer)
    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        task = self.get_object()
        task.status = Task.Status.DONE
        task.save(update_fields=["status", "updated_at"])
        serializer = self.get_serializer(task)
        return Response(serializer.data)

    @extend_schema(responses=TaskSerializer(many=True))
    @action(detail=False, methods=["get"], url_path="overdue")
    def overdue(self, request):
        queryset = self.filter_queryset(
            self.get_queryset().filter(
                deadline__lt=timezone.now(),
            ).exclude(status=Task.Status.DONE)
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = RegisterSerializer
