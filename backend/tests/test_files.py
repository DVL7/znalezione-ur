import io

import pytest
from flask import Flask
from PIL import Image
from werkzeug.exceptions import NotFound

from app.services.files import (
    FileService,
    FileValidationError,
    send_stored_file,
)

EXIF_ORIENTATION = 0x0112
EXIF_MAKE = 0x010F
EXIF_GPS_IFD = 0x8825
GPS_LATITUDE = 2


def make_image(fmt="JPEG", size=(40, 20), mode="RGB", exif=None, **save_kw):
    image = Image.new(mode, size, "red" if mode != "L" else 128)
    buf = io.BytesIO()
    if exif is not None:
        save_kw["exif"] = exif
    image.save(buf, format=fmt, **save_kw)
    return buf.getvalue()


def exif_with_gps(orientation=1):
    exif = Image.Exif()
    exif[EXIF_MAKE] = "TestCam"
    exif[EXIF_ORIENTATION] = orientation
    exif.get_ifd(EXIF_GPS_IFD)[GPS_LATITUDE] = (50.0, 2.0, 0.0)
    return exif


@pytest.fixture
def service(tmp_path):
    return FileService(tmp_path, max_bytes=200_000, max_pixels=1_000_000)


def open_saved(service, stored):
    return Image.open(service.resolve(stored.path))


def test_jpeg_with_exif_and_gps_is_saved_without_metadata(service):
    data = make_image(exif=exif_with_gps())
    assert Image.open(io.BytesIO(data)).getexif()[EXIF_MAKE] == "TestCam"

    stored = service.save_image(data, "items")

    saved = open_saved(service, stored)
    assert len(saved.getexif()) == 0
    assert "exif" not in saved.info
    assert b"TestCam" not in service.resolve(stored.path).read_bytes()
    assert stored.mime_type == "image/jpeg"
    assert stored.path.startswith("items/") and stored.path.endswith(".jpg")


def test_orientation_is_applied_before_stripping(service):
    # 6 = obrót o 90 stopni: 40x20 ma się zapisać jako 20x40
    data = make_image(size=(40, 20), exif=exif_with_gps(orientation=6))

    stored = service.save_image(data, "items")

    assert (stored.width, stored.height) == (20, 40)
    assert open_saved(service, stored).size == (20, 40)


def test_png_text_chunks_and_icc_are_removed(service):
    from PIL import PngImagePlugin

    info = PngImagePlugin.PngInfo()
    info.add_text("Comment", "sekret")
    data = make_image("PNG", mode="RGBA", pnginfo=info, icc_profile=b"x" * 64)

    stored = service.save_image(data, "reports")

    saved = open_saved(service, stored)
    assert saved.mode == "RGBA"
    assert "Comment" not in saved.info
    assert "icc_profile" not in saved.info
    assert stored.mime_type == "image/png"


def test_webp_is_accepted_and_dimensions_are_recorded(service):
    stored = service.save_image(make_image("WEBP", size=(33, 17)), "avatars")

    assert (stored.width, stored.height) == (33, 17)
    assert stored.mime_type == "image/webp"
    assert stored.size_bytes == service.resolve(stored.path).stat().st_size


def test_mpo_from_phone_is_saved_as_jpeg_first_frame(service):
    first = Image.new("RGB", (40, 20), "red")
    second = Image.new("RGB", (40, 20), "blue")
    buf = io.BytesIO()
    first.save(
        buf,
        format="MPO",
        save_all=True,
        append_images=[second],
        exif=exif_with_gps(),
    )
    assert Image.open(io.BytesIO(buf.getvalue())).format == "MPO"

    stored = service.save_image(buf.getvalue(), "items")

    assert stored.path.endswith(".jpg")
    assert stored.mime_type == "image/jpeg"
    saved = open_saved(service, stored)
    assert saved.format == "JPEG"
    assert getattr(saved, "n_frames", 1) == 1
    assert not saved.getexif()
    red, _green, blue = saved.getpixel((20, 10))
    assert red > 200 and blue < 60


def test_accepts_stream(service):
    stored = service.save_image(io.BytesIO(make_image()), "items")

    assert service.resolve(stored.path).is_file()


def test_names_are_random(service):
    data = make_image()
    a = service.save_image(data, "items")
    b = service.save_image(data, "items")

    assert a.path != b.path


@pytest.mark.parametrize(
    "data",
    [
        b"to nie jest obraz",
        b"<?php echo 1; ?>",
        b"%PDF-1.4 fake",
    ],
)
def test_wrong_type_is_rejected_with_polish_message(service, data):
    with pytest.raises(FileValidationError) as err:
        service.save_image(data, "items")

    assert err.value.message == (
        "Nieobsługiwany typ pliku. Dozwolone są obrazy JPG, PNG i WEBP."
    )
    assert err.value.status_code == 422


def test_unsupported_image_format_is_rejected(service):
    with pytest.raises(FileValidationError, match="Nieobsługiwany typ pliku"):
        service.save_image(make_image("GIF", mode="P"), "items")


def test_too_large_file_is_rejected_with_polish_message(tmp_path):
    service = FileService(tmp_path, max_bytes=1024 * 1024)
    data = b"\xff\xd8" + b"0" * (1024 * 1024)

    with pytest.raises(FileValidationError) as err:
        service.save_image(io.BytesIO(data), "items")

    assert err.value.message == "Plik jest za duży. Maksymalny rozmiar to 1 MB."
    assert err.value.status_code == 413


def test_empty_file_is_rejected(service):
    with pytest.raises(FileValidationError, match="Plik jest pusty."):
        service.save_image(b"", "items")


def test_too_many_pixels_is_rejected(tmp_path):
    service = FileService(tmp_path, max_pixels=100)

    with pytest.raises(FileValidationError, match="za dużą rozdzielczość"):
        service.save_image(make_image(size=(20, 20)), "items")


def test_truncated_image_is_rejected(service):
    data = make_image("PNG", size=(200, 200))[:-200]

    with pytest.raises(FileValidationError, match="uszkodzony"):
        service.save_image(data, "items")


def test_nothing_is_written_when_rejected(service):
    with pytest.raises(FileValidationError):
        service.save_image(b"nope", "items")

    assert not any(service.root.rglob("*.*"))


def test_unknown_kind_is_a_programming_error(service):
    with pytest.raises(ValueError):
        service.save_image(make_image(), "public")


@pytest.mark.parametrize(
    "path",
    [
        "../secret.jpg",
        "items/../../etc/passwd",
        "/etc/passwd",
        "C:/Windows/win.ini",
        "items/abc.jpg",
        "other/" + "a" * 32 + ".jpg",
        "items/" + "a" * 32 + ".svg",
        "",
    ],
)
def test_resolve_rejects_foreign_paths(service, path):
    with pytest.raises(NotFound):
        service.resolve(path)


def test_delete(service):
    stored = service.save_image(make_image(), "items")

    assert service.delete(stored.path) is True
    assert not service.resolve(stored.path).exists()
    assert service.delete(stored.path) is False
    assert service.delete("../x") is False


def test_send_stored_file(service):
    stored = service.save_image(make_image(), "items")
    app = Flask(__name__)

    @app.get("/f/<path:p>")
    def get_file(p):
        return send_stored_file(service, p)

    client = app.test_client()
    ok = client.get(f"/f/{stored.path}")
    assert ok.status_code == 200
    assert ok.mimetype == "image/jpeg"
    assert ok.headers["X-Content-Type-Options"] == "nosniff"
    assert ok.headers["Cache-Control"] == "private, no-store"
    assert ok.data == service.resolve(stored.path).read_bytes()

    missing = "items/" + "0" * 32 + ".jpg"
    assert client.get(f"/f/{missing}").status_code == 404
    assert client.get("/f/..%2F..%2Fetc%2Fpasswd").status_code == 404
