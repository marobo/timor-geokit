from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "geokit.core"
    label = "geokit_core"
    verbose_name = "GeoKit core"
    default_auto_field = "django.db.models.BigAutoField"
