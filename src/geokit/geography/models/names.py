from typing import Any

from django.contrib.postgres.indexes import GinIndex, OpClass
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from geokit.core.languages import Language
from geokit.core.models import TemporalModel, TimeStampedModel, UUIDModel, ValidationStatus
from geokit.core.text import normalize_name

from .units import AdministrativeUnit


class UnitName(UUIDModel, TimeStampedModel, TemporalModel):
    """A name of a unit, stored verbatim as the source spells it (ADR-0002: no corrections)."""

    class Kind(models.TextChoices):
        OFFICIAL = "official", _("Official")
        ALTERNATE = "alternate", _("Alternate")
        HISTORICAL = "historical", _("Historical")
        SOURCE_VARIANT = "source_variant", _("Source variant")

    unit = models.ForeignKey(AdministrativeUnit, on_delete=models.CASCADE, related_name="names")
    language = models.CharField(max_length=8, choices=Language.choices)
    name = models.CharField(max_length=200)
    name_normalized = models.CharField(max_length=200, editable=False)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    is_preferred = models.BooleanField(default=False)
    release = models.ForeignKey(
        "geokit_provenance.DatasetRelease", on_delete=models.PROTECT, related_name="unit_names"
    )
    validation_status = models.CharField(
        max_length=24, choices=ValidationStatus.choices, default=ValidationStatus.UNVERIFIED
    )

    class Meta:
        ordering = ["unit", "-is_preferred", "language", "name"]
        indexes = [
            GinIndex(OpClass("name_normalized", name="gin_trgm_ops"), name="unitname_trgm_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["unit", "language"],
                condition=Q(is_preferred=True, valid_to__isnull=True),
                name="unitname_one_current_preferred_per_language",
            ),
            models.CheckConstraint(condition=~Q(name=""), name="unitname_name_not_empty"),
            TemporalModel.validity_check("unitname"),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.name_normalized = normalize_name(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.language})"
