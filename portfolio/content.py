"""Cache konten situs supaya tiap request tidak bolak-balik ke database.

Isinya cuma profil + daftar project (sudah termasuk galeri). Konten kan
jarang berubah, jadi aman di-cache sebentar. Sinyal di signals.py akan
menghapus cache ini begitu admin menyimpan/menghapus data.
"""
from django.core.cache import cache

from .models import Project, SiteProfile

CONTENT_CACHE_KEY = 'portfolio:content:v1'
CONTENT_CACHE_TTL = 60  # detik


def get_content():
    """Return dict {'profile': SiteProfile|None, 'projects': list[Project]}."""
    content = cache.get(CONTENT_CACHE_KEY)
    if content is None:
        content = {
            'profile': SiteProfile.objects.first(),
            'projects': list(Project.objects.prefetch_related('images')),
        }
        cache.set(CONTENT_CACHE_KEY, content, CONTENT_CACHE_TTL)
    return content


def clear_content_cache():
    cache.delete(CONTENT_CACHE_KEY)
