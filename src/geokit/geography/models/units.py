from typing import ClassVar

from django.contrib.postgres.indexes import OpClass
from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

from geokit.core.models import TemporalModel, TimeStampedModel, UUIDModel, ValidationStatus

from .levels import AdministrativeLevel, UnitType


class AdministrativeUnit(UUIDModel, TimeStampedModel, TemporalModel):
    """One administrative unit at any level. Its UUID survives renames, re-parenting and
    boundary changes.

    Database triggers (migrations 0002, 0004) enforce that ``parent`` is exactly one level up,
    that ``unit_type`` belongs to ``level`` (a type's level is locked once units use it), and
    keep ``path`` (``/uuid/…/uuid/``) up to date for the unit and all its descendants.
    """

    level = models.ForeignKey(AdministrativeLevel, on_delete=models.PROTECT, related_name="units")
    unit_type = models.ForeignKey(UnitType, on_delete=models.PROTECT, related_name="units")
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
        help_text=_("Current parent. UnitParentHistory is authoritative over time."),
    )
    path = models.CharField(
        max_length=255, editable=False, default="", help_text=_("Maintained by the database.")
    )
    slug = models.SlugField(max_length=100, blank=True, help_text=_("Display handle, not an id."))
    validation_status = models.CharField(
        max_length=24, choices=ValidationStatus.choices, default=ValidationStatus.UNVERIFIED
    )

    class Meta:
        ordering = ["level__depth", "path"]
        indexes = [
            models.Index(fields=["level", "valid_to"], name="unit_level_valid_to_idx"),
            models.Index(OpClass("path", name="text_pattern_ops"), name="unit_path_pattern_idx"),
            models.Index(Lower("slug"), name="unit_slug_lower_idx"),
        ]
        constraints = [TemporalModel.validity_check("unit")]

    def __str__(self) -> str:
        return self.slug or str(self.id)


class LevelManager(models.Manager[AdministrativeUnit]):
    def __init__(self, level_key: str) -> None:
        super().__init__()
        self.level_key = level_key

    def get_queryset(self) -> models.QuerySet[AdministrativeUnit]:
        return super().get_queryset().filter(level__key=self.level_key)


class Country(AdministrativeUnit):
    objects: ClassVar[LevelManager] = LevelManager("country")

    class Meta:
        proxy = True
        verbose_name_plural = "countries"


class Municipality(AdministrativeUnit):
    objects: ClassVar[LevelManager] = LevelManager("municipality")

    class Meta:
        proxy = True
        verbose_name_plural = "municipalities"


class AdministrativePost(AdministrativeUnit):
    objects: ClassVar[LevelManager] = LevelManager("administrative_post")

    class Meta:
        proxy = True


class Suco(AdministrativeUnit):
    objects: ClassVar[LevelManager] = LevelManager("suco")

    class Meta:
        proxy = True


class Aldeia(AdministrativeUnit):
    """Level exists; holds no units in v1 (ADR-0002)."""

    objects: ClassVar[LevelManager] = LevelManager("aldeia")

    class Meta:
        proxy = True
