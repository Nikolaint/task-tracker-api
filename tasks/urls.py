from rest_framework.routers import DefaultRouter

from .views import ProjectViewSet, TagViewSet, TaskViewSet

router = DefaultRouter()
router.register("projects", ProjectViewSet)
router.register("tags", TagViewSet)
router.register("tasks", TaskViewSet)

urlpatterns = router.urls