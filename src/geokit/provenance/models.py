"""Who said so, when, and under what license."""

from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from geokit.core.models import TimeStampedModel, UUIDModel


class DataSource(UUIDModel, TimeStampedModel):
    key = models.SlugField(max_length=64, unique=True, help_text=_("e.g. hdx-codab-tls"))
    name = models.CharField(max_length=200)
    publisher = models.CharField(max_length=200, help_text=_("e.g. WHO via OCHA HDX"))
    homepage_url = models.URLField(blank=True)
    license_code = models.CharField(max_length=64, blank=True, help_text=_("e.g. CC-BY-IGO"))
    license_url = models.URLField(blank=True)
    attribution_text = models.TextField(blank=True)

    class Meta:
        ordering = ["key"]

    def __str__(self) -> str:
        return self.key


class DatasetRelease(UUIDModel, TimeStampedModel):
    class Status(models.TextChoices):
        STAGED = "staged", _("Staged")
        ACTIVE = "active", _("Active")
        SUPERSEDED = "superseded", _("Superseded")
        REJECTED = "rejected", _("Rejected")

    source = models.ForeignKey(DataSource, on_delete=models.PROTECT, related_name="releases")
    version_label = models.CharField(max_length=64, help_text=_("e.g. v01"))
    publication_date = models.DateField(null=True, blank=True)
    reference_date = models.DateField(
        null=True, blank=True, help_text=_("Date the data describes, if the source states one.")
    )
    retrieved_at = models.DateTimeField(null=True, blank=True)
    file_manifest = models.JSONField(
        default=list, blank=True, help_text=_("List of {name, sha256, bytes}.")
    )
    caveats = models.TextField(blank=True, help_text=_("Copied verbatim from the source."))
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.STAGED)

    class Meta:
        ordering = ["source__key", "version_label"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "version_label"], name="release_unique_source_version"
            ),
            models.UniqueConstraint(
                fields=["source"],
                condition=Q(status="active"),
                name="release_one_active_per_source",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.source.key} {self.version_label}"


class ImportRun(UUIDModel, TimeStampedModel):
    class Mode(models.TextChoices):
        PLAN = "plan", _("Plan")
        APPLY = "apply", _("Apply")

    class Status(models.TextChoices):
        RUNNING = "running", _("Running")
        SUCCEEDED = "succeeded", _("Succeeded")
        FAILED = "failed", _("Failed")
        ROLLED_BACK = "rolled_back", _("Rolled back")

    release = models.ForeignKey(
        DatasetRelease, on_delete=models.PROTECT, related_name="import_runs"
    )
    mode = models.CharField(max_length=8, choices=Mode.choices, default=Mode.PLAN)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.RUNNING)
    summary = models.JSONField(default=dict, blank=True)
    code_version = models.CharField(max_length=64, blank=True, help_text=_("git sha"))
    started_by = models.CharField(max_length=150, blank=True)
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"{self.release} {self.mode} {self.started_at:%Y-%m-%d %H:%M}"


class ValidationIssue(UUIDModel, TimeStampedModel):
    class Severity(models.TextChoices):
        ERROR = "error", _("Error")
        WARNING = "warning", _("Warning")
        INFO = "info", _("Info")

    class Resolution(models.TextChoices):
        OPEN = "open", _("Open")
        ACCEPTED = "accepted", _("Accepted")
        CORRECTED = "corrected", _("Corrected")
        WONTFIX = "wontfix", _("Won't fix")

    import_run = models.ForeignKey(ImportRun, on_delete=models.CASCADE, related_name="issues")
    unit = models.ForeignKey(
        "geokit_geography.AdministrativeUnit",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="validation_issues",
    )
    rule = models.CharField(max_length=64, help_text=_("e.g. geom.overlap, name.duplicate"))
    severity = models.CharField(max_length=8, choices=Severity.choices)
    message = models.TextField()
    details = models.JSONField(default=dict, blank=True)
    resolution = models.CharField(
        max_length=16, choices=Resolution.choices, default=Resolution.OPEN
    )

    class Meta:
        ordering = ["import_run", "severity", "rule"]
        indexes = [models.Index(fields=["rule", "severity"], name="issue_rule_severity_idx")]

    def __str__(self) -> str:
        return f"[{self.severity}] {self.rule}"
