from django.apps import AppConfig


class ApiConfig(AppConfig):
    name = "geokit.api"
    label = "geokit_api"
    verbose_name = "GeoKit api"
    default_auto_field = "django.db.models.BigAutoField"
