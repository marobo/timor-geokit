from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import RangeOperators
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from geokit.core.models import DateRange, TemporalModel, TimeStampedModel, UUIDModel

from .units import AdministrativeUnit


class UnitParentHistory(UUIDModel, TimeStampedModel, TemporalModel):
    """Which parent a unit had, and when. Authoritative over time; ``AdministrativeUnit.parent``
    is the denormalized current value."""

    unit = models.ForeignKey(
        AdministrativeUnit, on_delete=models.CASCADE, related_name="parent_history"
    )
    parent = models.ForeignKey(
        AdministrativeUnit, on_delete=models.PROTECT, related_name="child_history"
    )
    release = models.ForeignKey(
        "geokit_provenance.DatasetRelease",
        on_delete=models.PROTECT,
        related_name="parent_history",
    )

    class Meta:
        verbose_name_plural = "unit parent history"
        ordering = ["unit", "valid_from"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(unit=F("parent")), name="parenthistory_not_own_parent"
            ),
            ExclusionConstraint(
                name="parenthistory_one_parent_at_a_time",
                expressions=[
                    ("unit", RangeOperators.EQUAL),
                    (DateRange(), RangeOperators.OVERLAPS),
                ],
                violation_error_message=_("A unit can have only one parent at a time."),
            ),
            TemporalModel.validity_check("parenthistory"),
        ]

    def __str__(self) -> str:
        return f"{self.unit} in {self.parent}"


class ChangeEvent(UUIDModel, TimeStampedModel):
    """A dated, legally referenced change to the set of units (creation, split, merge, …)."""

    class EventType(models.TextChoices):
        CREATE = "create", _("Create")
        ABOLISH = "abolish", _("Abolish")
        SPLIT = "split", _("Split")
        MERGE = "merge", _("Merge")
        RENAME = "rename", _("Rename")
        REPARENT = "reparent", _("Re-parent")
        RECLASSIFY = "reclassify", _("Reclassify")

    event_type = models.CharField(max_length=16, choices=EventType.choices)
    effective_date = models.DateField()
    legal_reference = models.CharField(
        max_length=255, blank=True, help_text=_("e.g. Decree-Law 16/2017")
    )
    legal_reference_url = models.URLField(blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-effective_date"]

    def __str__(self) -> str:
        return f"{self.event_type} {self.effective_date}"


class ChangeEventUnit(UUIDModel, TimeStampedModel):
    class Role(models.TextChoices):
        PREDECESSOR = "predecessor", _("Predecessor")
        SUCCESSOR = "successor", _("Successor")
        SUBJECT = "subject", _("Subject")

    event = models.ForeignKey(ChangeEvent, on_delete=models.CASCADE, related_name="participants")
    unit = models.ForeignKey(
        AdministrativeUnit, on_delete=models.PROTECT, related_name="change_events"
    )
    role = models.CharField(max_length=16, choices=Role.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "unit", "role"], name="changeeventunit_unique_role"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.unit} as {self.role}"
