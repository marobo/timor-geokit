"""Phase 2: provenance constraints."""

import pytest
from django.db import IntegrityError, transaction

from geokit.provenance.models import DatasetRelease, DataSource

pytestmark = pytest.mark.django_db


def test_one_active_release_per_source() -> None:
    source = DataSource.objects.create(key="s", name="S", publisher="P")
    DatasetRelease.objects.create(source=source, version_label="v01", status="active")
    DatasetRelease.objects.create(source=source, version_label="v02", status="staged")
    with pytest.raises(IntegrityError), transaction.atomic():
        DatasetRelease.objects.create(source=source, version_label="v03", status="active")


def test_version_label_unique_per_source() -> None:
    source = DataSource.objects.create(key="s", name="S", publisher="P")
    DatasetRelease.objects.create(source=source, version_label="v01")
    with pytest.raises(IntegrityError), transaction.atomic():
        DatasetRelease.objects.create(source=source, version_label="v01")
