from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from geokit.core.models import TemporalModel, TimeStampedModel, UUIDModel

from .units import AdministrativeUnit


class CodeScheme(UUIDModel, TimeStampedModel):
    """A family of identifiers, e.g. HDX P-codes. Configuration, seeded."""

    key = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    authority = models.CharField(max_length=200)
    is_official = models.BooleanField(
        default=False, help_text=_("True only for codes issued by the Government of Timor-Leste.")
    )
    url = models.URLField(blank=True)
    pattern = models.CharField(
        max_length=200, blank=True, help_text=_("Regular expression every value must match.")
    )

    class Meta:
        ordering = ["key"]

    def __str__(self) -> str:
        return self.key


class UnitCode(UUIDModel, TimeStampedModel, TemporalModel):
    unit = models.ForeignKey(AdministrativeUnit, on_delete=models.CASCADE, related_name="codes")
    scheme = models.ForeignKey(CodeScheme, on_delete=models.PROTECT, related_name="codes")
    value = models.CharField(max_length=64)
    release = models.ForeignKey(
        "geokit_provenance.DatasetRelease", on_delete=models.PROTECT, related_name="unit_codes"
    )

    class Meta:
        ordering = ["scheme__key", "value"]
        constraints = [
            models.UniqueConstraint(
                fields=["scheme", "value"],
                condition=Q(valid_to__isnull=True),
                name="unitcode_current_value_unique_per_scheme",
            ),
            models.UniqueConstraint(
                fields=["unit", "scheme"],
                condition=Q(valid_to__isnull=True),
                name="unitcode_one_current_per_unit_and_scheme",
            ),
            TemporalModel.validity_check("unitcode"),
        ]

    def __str__(self) -> str:
        return f"{self.scheme.key}:{self.value}"
