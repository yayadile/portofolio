from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .content import get_content


def _lang(request):
    return getattr(request, 'LANG', 'id')


def set_lang(request, code):
    """Simpan pilihan bahasa di cookie, bukan session database.

    Ganti bahasa jadi tidak perlu nulis ke DB dan langsung redirect balik.
    """
    lang = 'en' if code == 'en' else 'id'
    target = request.META.get('HTTP_REFERER', '/')
    if not url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        target = '/'
    response = redirect(target)
    response.set_cookie(
        'lang',
        lang,
        max_age=60 * 60 * 24 * 365,
        samesite='Lax',
        secure=request.is_secure(),
        path='/',
    )
    return response


def home(request):
    content = get_content()
    profile = content['profile']
    projects = [p for p in content['projects'] if p.featured]
    if not projects:
        # Kalau semua di-uncheck, jangan tampilkan halaman kosong.
        projects = content['projects']
    return render(request, 'portfolio/home.html', {
        'profile': profile,
        'projects': projects,
        'stack_groups': profile.stack_groups_for(_lang(request)) if profile else [],
    })


def project_detail(request, slug):
    content = get_content()
    project = next((p for p in content['projects'] if p.slug == slug), None)
    if project is None:
        raise Http404('Project tidak ditemukan')
    others = [p for p in content['projects'] if p.pk != project.pk][:3]
    return render(request, 'portfolio/project_detail.html', {
        'profile': content['profile'],
        'project': project,
        'others': others,
    })
