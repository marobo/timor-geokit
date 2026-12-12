"""Languages GeoKit stores names in (BCP-47 codes)."""

from django.db import models
from django.utils.translation import gettext_lazy as _


class Language(models.TextChoices):
    TETUN = "tet", _("Tetun")
    PORTUGUESE = "pt", _("Portuguese")
    INDONESIAN = "id", _("Indonesian")
    ENGLISH = "en", _("English")
    UNDETERMINED = "und", _("Undetermined")
