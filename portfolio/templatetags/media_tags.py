"""Filter URL gambar Cloudinary.

Kalau media disimpan di Cloudinary, URL asli mengirim file ukuran penuh.
Filter `cdn` menyisipkan transformasi otomatis (format & kualitas) plus
lebar maksimum, jadi gambar yang dikirim jauh lebih kecil. Untuk media
lokal (folder media/) URL tidak diubah.
"""
from django import template

register = template.Library()


@register.filter
def cdn(url, width=None):
    if not url or 'res.cloudinary.com' not in url:
        return url
    parts = ['f_auto', 'q_auto']
    try:
        width = int(width)
    except (TypeError, ValueError):
        width = 0
    if width > 0:
        parts.append(f'w_{width}')
    transform = ','.join(parts)
    return url.replace('/image/upload/', f'/image/upload/{transform}/', 1)
