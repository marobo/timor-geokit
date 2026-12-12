"""Abstract base models shared by every GeoKit app. No domain logic lives here."""

import uuid

from django.db import models
from django.db.models import F, Func, Q
from django.utils.translation import gettext_lazy as _


class UUIDModel(models.Model):
    """UUIDv4 primary key. For administrative units this is the stable public identifier."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class DateRange(Func):
    """``daterange(valid_from, valid_to)``: half-open ``[from, to)``; NULL bounds are infinite."""

    function = "DATERANGE"
    arity = 2

    def __init__(self, lower: str = "valid_from", upper: str = "valid_to") -> None:
        from django.contrib.postgres.fields import DateRangeField

        super().__init__(F(lower), F(upper), output_field=DateRangeField())


class TemporalModel(models.Model):
    """Half-open validity period ``[valid_from, valid_to)``.

    ``valid_from IS NULL`` means the start is unknown (open towards the past).
    ``valid_to IS NULL`` means the row is current.
    """

    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True, db_index=True)

    class Meta:
        abstract = True

    @property
    def is_current(self) -> bool:
        return self.valid_to is None

    @classmethod
    def validity_check(cls, prefix: str) -> models.CheckConstraint:
        """CHECK that a closed period does not end before it starts. Name is prefixed per table."""
        return models.CheckConstraint(
            condition=Q(valid_from__isnull=True)
            | Q(valid_to__isnull=True)
            | Q(valid_to__gt=F("valid_from")),
            name=f"{prefix}_valid_to_after_valid_from",
            violation_error_message=_("valid_to must be later than valid_from."),
        )


class ValidationStatus(models.TextChoices):
    """How far a record has been checked. Defaults are conservative (architecture §4.1)."""

    UNVERIFIED = "unverified", _("Unverified")
    SOURCE_ASSERTED = "source_asserted", _("Source asserted")
    VALIDATED = "validated", _("Validated")
    OFFICIALLY_CONFIRMED = "officially_confirmed", _("Officially confirmed")
    DISPUTED = "disputed", _("Disputed")
    SUPERSEDED = "superseded", _("Superseded")
