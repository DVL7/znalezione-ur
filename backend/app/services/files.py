"""Wspólny serwis plików (T13a).

Przyjmuje obrazy od użytkowników, sprawdza je i zapisuje w katalogu poza
częścią publiczną. Moduł nie zależy od modeli ani od reszty aplikacji:
korzystają z niego awatary (T09), zdjęcia przedmiotów (T13b) i zdjęcia
zgłoszeń zgub (T17). Kontrolę uprawnień robi wywołujący endpoint.

Zasady:
- typ rozpoznawany po zawartości pliku, nie po nazwie ani nagłówku,
- limit rozmiaru w bajtach i limit liczby pikseli (ochrona przed bombą),
- obraz jest dekodowany i zapisywany od nowa z samych pikseli, więc
  znikają EXIF (z GPS), XMP, profile ICC i komentarze,
- orientacja z EXIF jest najpierw nakładana na piksele,
- nazwa pliku jest losowa, a ścieżka z zewnątrz jest sprawdzana wzorcem,
- pliki wydaje wyłącznie backend (``send_stored_file``).
"""

from __future__ import annotations

import io
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from flask import Response, send_file
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.exceptions import NotFound

DEFAULT_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_MAX_PIXELS = 40_000_000

# Rodzaje plików = podkatalogi w UPLOAD_DIR.
KINDS = frozenset({"avatars", "items", "reports"})

# Format Pillow -> (rozszerzenie, typ MIME).
FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}
MIME_BY_EXT = {ext: mime for ext, mime in FORMATS.values()}

# Formaty zapisywane jak inny. MPO to JPEG z kilkoma klatkami (zdjęcia
# z części telefonów); bierzemy pierwszą klatkę i zapisujemy ją jako JPEG.
FORMAT_ALIASES = {"MPO": "JPEG"}

_SAVE_OPTIONS = {
    "JPEG": {"quality": 88, "optimize": True},
    "PNG": {"optimize": True},
    "WEBP": {"quality": 88, "method": 4},
}

_PATH_RE = re.compile(
    r"^(?P<kind>[a-z]+)/(?P<name>[0-9a-f]{32})\.(?P<ext>jpg|png|webp)$"
)


class FileValidationError(ValueError):
    """Plik odrzucony. ``message`` jest po polsku i można go pokazać."""

    def __init__(self, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class StoredFile:
    """Zapisany plik. ``path`` idzie do bazy (np. ``item_photos.path``)."""

    path: str
    width: int
    height: int
    size_bytes: int
    mime_type: str


class FileService:
    def __init__(
        self,
        upload_dir: str | os.PathLike[str],
        max_bytes: int = DEFAULT_MAX_BYTES,
        max_pixels: int = DEFAULT_MAX_PIXELS,
    ) -> None:
        self.root = Path(upload_dir).resolve()
        self.max_bytes = max_bytes
        self.max_pixels = max_pixels

    # Zapis

    def save_image(self, source: bytes | BinaryIO, kind: str) -> StoredFile:
        """Sprawdza obraz, czyści go z metadanych i zapisuje pod losową nazwą.

        ``source`` to bajty albo strumień binarny, np. ``request.files["photo"]``.
        Rzuca ``FileValidationError`` z polskim komunikatem.
        """
        if kind not in KINDS:
            raise ValueError(f"Unknown file kind: {kind!r}")

        data = self._read_limited(source)
        image, fmt = self._decode(data)
        clean = self._strip(image, fmt)

        out = io.BytesIO()
        clean.save(out, format=fmt, **_SAVE_OPTIONS[fmt])
        payload = out.getvalue()

        ext, mime = FORMATS[fmt]
        target_dir = self.root / kind
        target_dir.mkdir(parents=True, exist_ok=True)
        while True:
            name = f"{secrets.token_hex(16)}.{ext}"
            try:
                with open(target_dir / name, "xb") as fh:
                    fh.write(payload)
                break
            except FileExistsError:  # praktycznie niemożliwe, ale tanie
                continue

        return StoredFile(
            path=f"{kind}/{name}",
            width=clean.width,
            height=clean.height,
            size_bytes=len(payload),
            mime_type=mime,
        )

    def _read_limited(self, source: bytes | BinaryIO) -> bytes:
        if isinstance(source, (bytes, bytearray)):
            data = bytes(source)
        else:
            data = source.read(self.max_bytes + 1)
        if not data:
            raise FileValidationError("Plik jest pusty.")
        if len(data) > self.max_bytes:
            limit_mb = self.max_bytes / (1024 * 1024)
            raise FileValidationError(
                f"Plik jest za duży. Maksymalny rozmiar to {limit_mb:g} MB.",
                status_code=413,
            )
        return data

    def _decode(self, data: bytes) -> tuple[Image.Image, str]:
        bad_type = FileValidationError(
            "Nieobsługiwany typ pliku. Dozwolone są obrazy JPG, PNG i WEBP."
        )
        try:
            image = Image.open(io.BytesIO(data))
        except UnidentifiedImageError:
            raise bad_type from None
        except (Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise self._too_many_pixels() from None

        fmt = FORMAT_ALIASES.get(image.format, image.format)
        if fmt not in FORMATS:
            raise bad_type
        if image.width * image.height > self.max_pixels:
            raise self._too_many_pixels()

        try:
            image.load()
        except (OSError, SyntaxError, ValueError):
            raise FileValidationError(
                "Nie udało się odczytać obrazu. Plik może być uszkodzony."
            ) from None
        return image, fmt

    def _too_many_pixels(self) -> FileValidationError:
        return FileValidationError("Obraz ma za dużą rozdzielczość.")

    @staticmethod
    def _strip(image: Image.Image, fmt: str) -> Image.Image:
        """Zwraca nowy obraz z samymi pikselami, z poprawioną orientacją."""
        image = ImageOps.exif_transpose(image)

        if fmt == "JPEG":
            mode = "L" if image.mode in ("L", "1") else "RGB"
        elif image.mode in ("RGB", "RGBA", "L", "LA"):
            mode = image.mode
        else:  # P, CMYK, I;16 itd.
            has_alpha = "A" in image.getbands() or "transparency" in image.info
            mode = "RGBA" if has_alpha else "RGB"
        if image.mode != mode:
            image = image.convert(mode)

        # Nowy obiekt z surowych pikseli: bez info, EXIF, ICC i XMP.
        return Image.frombytes(mode, image.size, image.tobytes())

    # Odczyt i usuwanie

    def resolve(self, path: str) -> Path:
        """Zamienia ścieżkę z bazy na ścieżkę na dysku.

        Przyjmuje tylko nazwy nadane przez ``save_image``; wszystko inne
        (``..``, ścieżki bezwzględne, inne rozszerzenia) daje ``NotFound``.
        """
        match = _PATH_RE.fullmatch(path or "")
        if not match or match["kind"] not in KINDS:
            raise NotFound()
        full = (self.root / path).resolve()
        if not full.is_relative_to(self.root):
            raise NotFound()
        return full

    def delete(self, path: str) -> bool:
        """Usuwa plik. Zwraca ``False``, gdy go nie było."""
        try:
            full = self.resolve(path)
        except NotFound:
            return False
        try:
            full.unlink()
        except FileNotFoundError:
            return False
        return True


def send_stored_file(service: FileService, path: str) -> Response:
    """Wydaje zapisany plik. Wywołujący sprawdza wcześniej uprawnienia."""
    full = service.resolve(path)
    if not full.is_file():
        raise NotFound()
    response = send_file(
        full,
        mimetype=MIME_BY_EXT[full.suffix.lstrip(".")],
        conditional=True,
        max_age=0,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Disposition"] = "inline"
    response.headers["Cache-Control"] = "private, no-store"
    return response
