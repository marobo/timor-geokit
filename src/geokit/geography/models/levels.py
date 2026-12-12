from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from geokit.core.models import TimeStampedModel, UUIDModel


class AdministrativeLevel(UUIDModel, TimeStampedModel):
    """A tier of the hierarchy (depth 0 = country … 4 = aldeia). Configuration, seeded."""

    class ExpectedGeometry(models.TextChoices):
        POLYGON = "polygon", _("Polygon")
        POINT = "point", _("Point")
        NONE = "none", _("None")

    key = models.SlugField(max_length=64, unique=True)
    depth = models.PositiveSmallIntegerField(unique=True)
    labels = models.JSONField(default=dict, blank=True, help_text=_("Label per language code."))
    expected_geometry = models.CharField(
        max_length=8, choices=ExpectedGeometry.choices, default=ExpectedGeometry.POLYGON
    )

    class Meta:
        ordering = ["depth"]
        constraints = [
            models.CheckConstraint(condition=Q(depth__lte=4), name="level_depth_between_0_and_4"),
        ]

    def __str__(self) -> str:
        return self.key


class UnitType(UUIDModel, TimeStampedModel):
    """What kind of unit it is at its level, e.g. ``special_administrative_region`` at depth 1."""

    key = models.SlugField(max_length=64, unique=True)
    level = models.ForeignKey(AdministrativeLevel, on_delete=models.PROTECT, related_name="types")
    labels = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["level__depth", "key"]

    def __str__(self) -> str:
        return self.key
