from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path

from .forms import MAX_IMAGE_SIZE, BatchImageForm
from .models import Project, ProjectImage, SiteProfile


@admin.register(SiteProfile)
class SiteProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'headline', 'location')
    fieldsets = (
        ('Identitas', {
            'fields': ('display_name', 'pronouns', 'headline', 'headline_en', 'location', 'photo'),
        }),
        ('Tentang', {
            'fields': ('about', 'about_en', 'marquee_text', 'marquee_text_en'),
        }),
        ('Kontak & Sosial', {
            'fields': ('email', 'github_url', 'instagram_url', 'linkedin_url'),
        }),
        ('Tech Stack', {
            'fields': ('stack', 'stack_en'),
            'description': 'Satu grup per baris, format "Grup: item1, item2". Kolom _en opsional.',
        }),
    )

    def has_add_permission(self, request):
        # Profil cuma satu — kalau sudah ada, tombol "add" disembunyikan.
        if SiteProfile.objects.exists():
            return False
        return super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ('image', 'caption', 'order')


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'order', 'featured', 'tagline')
    list_editable = ('order', 'featured')
    list_filter = ('featured',)
    search_fields = ('title', 'tagline', 'tech')
    prepopulated_fields = {'slug': ('title',)}
    fields = (
        'title', 'slug', 'tagline', 'tagline_en', 'description', 'description_en', 'tech',
        'image', 'link_url', 'repo_url', 'featured', 'order',
    )
    inlines = [ProjectImageInline]

    def get_urls(self):
        custom_urls = [
            path(
                '<int:project_id>/batch-upload/',
                self.admin_site.admin_view(self.batch_upload_view),
                name='portfolio_project_batch_upload',
            ),
        ]
        return custom_urls + super().get_urls()

    def batch_upload_view(self, request, project_id):
        """Halaman admin buat upload banyak gambar gallery sekaligus."""
        project = get_object_or_404(Project, pk=project_id)
        if not self.has_change_permission(request, project):
            raise PermissionDenied

        if request.method == 'POST':
            form = BatchImageForm(request.POST, request.FILES)
            if form.is_valid():
                files = form.cleaned_data['images']
                max_order = project.images.aggregate(m=Max('order'))['m'] or 0
                for i, f in enumerate(files, start=1):
                    ProjectImage.objects.create(
                        project=project, image=f, order=max_order + i,
                    )
                messages.success(
                    request,
                    f'{len(files)} gambar berhasil diupload ke gallery "{project.title}".',
                )
                return redirect('admin:portfolio_project_change', project.pk)
        else:
            form = BatchImageForm()

        context = {
            **self.admin_site.each_context(request),
            'title': f'Upload gambar batch — {project.title}',
            'project': project,
            'form': form,
            'opts': self.model._meta,
            'original': project,
            'has_change_permission': True,
            'has_view_permission': True,
            'add': False,
            'change': True,
            'is_popup': False,
            'max_image_size': MAX_IMAGE_SIZE,
        }
        return render(request, 'admin/portfolio/project/batch_upload.html', context)
