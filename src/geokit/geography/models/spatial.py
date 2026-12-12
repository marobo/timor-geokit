from django.contrib.gis.db import models
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import RangeOperators
from django.contrib.postgres.indexes import GistIndex
from django.db.models import BooleanField, Func, Q
from django.utils.translation import gettext_lazy as _

from geokit.core.models import (
    DateRange,
    TemporalModel,
    TimeStampedModel,
    UUIDModel,
    ValidationStatus,
)

from .units import AdministrativeUnit


class IsEmpty(Func):
    function = "ST_IsEmpty"
    output_field = BooleanField()


class IsValid(Func):
    function = "ST_IsValid"
    output_field = BooleanField()


class Boundary(UUIDModel, TimeStampedModel, TemporalModel):
    """A unit's polygon for a validity period. At most one current boundary per unit.

    SRID 4326 and the MultiPolygon type are enforced by the column type itself
    (``geometry(MultiPolygon,4326)``); validity and non-emptiness by CHECK constraints.
    """

    unit = models.ForeignKey(
        AdministrativeUnit, on_delete=models.CASCADE, related_name="boundaries"
    )
    release = models.ForeignKey(
        "geokit_provenance.DatasetRelease", on_delete=models.PROTECT, related_name="boundaries"
    )
    geom = models.MultiPolygonField(srid=4326)
    geom_simplified = models.MultiPolygonField(
        srid=4326, null=True, blank=True, spatial_index=False
    )
    area_km2 = models.FloatField(null=True, blank=True, help_text=_("Geodesic area."))
    validation_status = models.CharField(
        max_length=24, choices=ValidationStatus.choices, default=ValidationStatus.UNVERIFIED
    )

    class Meta:
        verbose_name_plural = "boundaries"
        ordering = ["unit", "-valid_from"]
        indexes = [
            GistIndex(
                fields=["geom"],
                condition=Q(valid_to__isnull=True),
                name="boundary_current_geom_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["unit"],
                condition=Q(valid_to__isnull=True),
                name="boundary_one_current_per_unit",
            ),
            models.CheckConstraint(
                condition=Q(IsValid("geom")) & ~Q(IsEmpty("geom")),
                name="boundary_geom_valid_and_not_empty",
                violation_error_message=_("Boundary geometry must be valid and not empty."),
            ),
            models.CheckConstraint(
                condition=Q(geom_simplified__isnull=True)
                | (Q(IsValid("geom_simplified")) & ~Q(IsEmpty("geom_simplified"))),
                name="boundary_geom_simplified_valid_and_not_empty",
            ),
            models.CheckConstraint(
                condition=Q(area_km2__isnull=True) | Q(area_km2__gt=0),
                name="boundary_area_positive",
            ),
            ExclusionConstraint(
                name="boundary_no_overlapping_validity",
                expressions=[
                    ("unit", RangeOperators.EQUAL),
                    (DateRange(), RangeOperators.OVERLAPS),
                ],
                violation_error_message=_("Boundary validity periods of a unit must not overlap."),
            ),
            TemporalModel.validity_check("boundary"),
        ]

    def __str__(self) -> str:
        return f"Boundary of {self.unit} from {self.valid_from or '?'}"


class ReferencePoint(UUIDModel, TimeStampedModel, TemporalModel):
    """A labelled point for a unit. Never used for containment. Holds no aldeia data in v1."""

    class Kind(models.TextChoices):
        SETTLEMENT = "settlement", _("Settlement")
        CENTROID = "centroid", _("Centroid")
        SEAT = "seat", _("Administrative seat")
        LABEL = "label", _("Label position")

    unit = models.ForeignKey(
        AdministrativeUnit, on_delete=models.CASCADE, related_name="reference_points"
    )
    release = models.ForeignKey(
        "geokit_provenance.DatasetRelease",
        on_delete=models.PROTECT,
        related_name="reference_points",
    )
    location = models.PointField(srid=4326)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    validation_status = models.CharField(
        max_length=24, choices=ValidationStatus.choices, default=ValidationStatus.UNVERIFIED
    )

    class Meta:
        ordering = ["unit", "kind"]
        constraints = [
            models.CheckConstraint(
                condition=Q(IsValid("location")) & ~Q(IsEmpty("location")),
                name="referencepoint_location_valid_and_not_empty",
            ),
            TemporalModel.validity_check("referencepoint"),
        ]

    def __str__(self) -> str:
        return f"{self.kind} of {self.unit}"
