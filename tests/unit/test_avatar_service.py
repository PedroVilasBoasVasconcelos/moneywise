from io import BytesIO

from PIL import Image
import pytest

from app.exceptions import ValidationError
from app.users_authentication.services.avatar_service import AvatarService


def test_avatar_rejects_images_above_pixel_limit():
    image = BytesIO()
    Image.new("RGB", (4000, 3001), color=(30, 60, 90)).save(image, format="PNG")

    with pytest.raises(
        ValidationError,
        match="A imagem excede o limite de dimensoes permitido.",
    ):
        AvatarService._normalize_image(image.getvalue())
