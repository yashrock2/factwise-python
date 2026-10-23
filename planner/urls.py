
from django.urls import path

from .views import api_dispatch


urlpatterns = [
    path(
        "api/<str:resource>/<str:action>/",
        api_dispatch,
        name="api-dispatch",
    ),
]
