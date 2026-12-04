from django import forms

# Batas ukuran per file: 2.5 MB.
MAX_IMAGE_SIZE = 2_621_440


class MultipleFileInput(forms.FileInput):
    """Input file yang mengizinkan memilih banyak file sekaligus."""

    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """FileField yang menerima banyak file sekaligus (list of UploadedFile)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        # List kosong tetap dilewat ke clean bawaan supaya error "required"
        # tetap muncul (loop kosong tidak akan memanggil clean sama sekali).
        if isinstance(data, (list, tuple)) and data:
            return [single_file_clean(item, initial) for item in data]
        return single_file_clean(data, initial)


def is_valid_image(f):
    """True kalau isi file benar-benar gambar yang bisa dibuka Pillow."""
    from PIL import Image, UnidentifiedImageError

    try:
        f.seek(0)
        with Image.open(f) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        return False
    finally:
        try:
            f.seek(0)
        except (AttributeError, OSError):
            pass
    return True


class BatchImageForm(forms.Form):
    """Form upload batch: pilih banyak gambar sekaligus, maks 2.5 MB per file."""

    images = MultipleFileField(
        label="Gambar",
        help_text="Boleh pilih banyak sekaligus (Ctrl/Cmd + klik). Maksimal 2.5 MB per gambar.",
    )

    def clean_images(self):
        files = self.cleaned_data["images"]
        if not isinstance(files, (list, tuple)):
            files = [files]

        errors = []
        for f in files:
            if f.size > MAX_IMAGE_SIZE:
                mb = f.size / (1024 * 1024)
                errors.append(
                    f'"{f.name}" kebesaran ({mb:.1f} MB). Maksimal 2.5 MB per gambar.'
                )
            elif not is_valid_image(f):
                errors.append(f'"{f.name}" bukan file gambar yang valid.')

        if errors:
            raise forms.ValidationError(errors)
        return files
