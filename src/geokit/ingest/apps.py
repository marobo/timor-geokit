from django.apps import AppConfig


class IngestConfig(AppConfig):
    name = "geokit.ingest"
    label = "geokit_ingest"
    verbose_name = "GeoKit ingest"
    default_auto_field = "django.db.models.BigAutoField"
