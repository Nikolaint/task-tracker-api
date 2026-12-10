from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from .models import Project, Tag, Task
from .serializers import ProjectSerializer, TagSerializer, TaskSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return Project.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer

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