"""Hapus cache konten setiap ada perubahan dari admin."""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .content import clear_content_cache
from .models import Project, ProjectImage, SiteProfile


@receiver(post_save)
@receiver(post_delete)
def clear_content_on_change(sender, **kwargs):
    if sender in (SiteProfile, Project, ProjectImage):
        clear_content_cache()
