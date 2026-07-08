from io import BytesIO

from PIL import Image


def optimize_profile_image_upload(uploaded_file):
    """Resize and optimize uploaded profile pictures while preserving quality."""
    try:
        image = Image.open(uploaded_file)
    except Exception:
        return uploaded_file

    max_dimension = 1024
    image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    output = BytesIO()

    format_name = 'JPEG' if image.format and image.format.upper() in ['JPEG', 'JPG'] else 'PNG'
    save_kwargs = {
        'optimize': True,
        'quality': 85,
    }

    if format_name == 'PNG':
        save_kwargs.pop('quality', None)

    image.save(output, format=format_name, **save_kwargs)
    output.seek(0)
    output.name = uploaded_file.name
    return output
