from io import BytesIO
from pathlib import Path
from uuid import uuid4

from flask import current_app
from PIL import Image, UnidentifiedImageError
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.datastructures import FileStorage

from app.exceptions import NotFoundError, ValidationError
from app.extensions import db
from app.users_authentication.models import User


MAX_AVATAR_BYTES = 5 * 1024 * 1024
MAX_AVATAR_PIXELS = 12_000_000
AVATAR_SIZE = (512, 512)
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class AvatarService:
    @staticmethod
    def update(user: User, upload: FileStorage | None) -> None:
        if upload is None or not upload.filename:
            raise ValidationError("Selecione uma imagem para o perfil.")

        contents = upload.stream.read(MAX_AVATAR_BYTES + 1)
        if not contents:
            raise ValidationError("O arquivo selecionado esta vazio.")
        if len(contents) > MAX_AVATAR_BYTES:
            raise ValidationError("A imagem deve ter no maximo 5 MB.")

        normalized_image = AvatarService._normalize_image(contents)
        avatar_folder = AvatarService._avatar_folder()
        new_file = None
        try:
            (avatar_folder / "avatars").mkdir(parents=True, exist_ok=True)
            filename = f"{uuid4().hex}.png"
            new_file = avatar_folder / "avatars" / filename
            with new_file.open("xb") as file:
                file.write(normalized_image)
        except OSError as exc:
            if new_file is not None and new_file.exists():
                try:
                    new_file.unlink()
                except OSError:
                    current_app.logger.exception("Falha ao limpar upload incompleto.")
            raise ValidationError(
                "Nao foi possivel salvar a foto de perfil."
            ) from exc

        previous_avatar = user.avatar
        new_avatar = f"avatars/{filename}"
        user.avatar = new_avatar
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            AvatarService.remove_managed_file(new_avatar)
            raise ValidationError(
                "Nao foi possivel atualizar a foto de perfil."
            ) from exc

        AvatarService.remove_managed_file(previous_avatar)

    @staticmethod
    def remove(user: User) -> None:
        previous_avatar = user.avatar
        user.avatar = None
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise ValidationError(
                "Nao foi possivel remover a foto de perfil."
            ) from exc

        AvatarService.remove_managed_file(previous_avatar)

    @staticmethod
    def _normalize_image(contents: bytes) -> bytes:
        try:
            with Image.open(BytesIO(contents)) as image:
                if image.format not in ALLOWED_FORMATS:
                    raise ValidationError(
                        "Use uma imagem JPG, PNG ou WEBP."
                    )
                if image.width * image.height > MAX_AVATAR_PIXELS:
                    raise ValidationError(
                        "A imagem excede o limite de dimensoes permitido."
                    )
                image.verify()

            with Image.open(BytesIO(contents)) as image:
                image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
                image.thumbnail(AVATAR_SIZE)
                output = BytesIO()
                image.save(output, format="PNG", optimize=True)
                return output.getvalue()
        except ValidationError:
            raise
        except (
            Image.DecompressionBombError,
            UnidentifiedImageError,
            OSError,
        ) as exc:
            raise ValidationError("O arquivo selecionado nao e uma imagem valida.") from exc

    @staticmethod
    def _avatar_folder() -> Path:
        configured_folder = current_app.config.get("AVATAR_UPLOAD_FOLDER")
        if configured_folder:
            return Path(configured_folder)
        return Path(current_app.instance_path)

    @staticmethod
    def get_managed_file_path(avatar: str | None) -> Path:
        if not avatar or not avatar.startswith("avatars/"):
            raise NotFoundError("Foto de perfil nao encontrada.")

        avatar_folder = AvatarService._avatar_folder().resolve()
        path = (avatar_folder / avatar).resolve()
        if path.parent != (avatar_folder / "avatars").resolve() or not path.is_file():
            raise NotFoundError("Foto de perfil nao encontrada.")
        return path

    @staticmethod
    def remove_managed_file(avatar: str | None) -> None:
        if not avatar or not avatar.startswith("avatars/"):
            return

        try:
            path = AvatarService.get_managed_file_path(avatar)
            path.unlink()
        except NotFoundError:
            return
        except OSError:
            current_app.logger.exception("Falha ao remover arquivo de avatar antigo.")
