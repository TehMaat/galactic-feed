"""Font caricato dall'utente (#98): formato, limiti, chi lo vede, interruttore e pulizia."""

import struct

import pytest
from conftest import invite_user

from app.fontfile import MAX_FONT_BYTES, FontError, inspect

NEEDED = ["cmap", "glyf", "head", "hhea", "maxp"]


def sfnt(tags=NEEDED, magic=b"\x00\x01\x00\x00", extra=0) -> bytes:
    start = 12 + 16 * len(tags)
    head = magic + struct.pack(">HHHH", len(tags), 0, 0, 0)
    rows = b"".join(struct.pack(">4sLLL", t.ljust(4).encode(), 0, start + i * 4, 4) for i, t in enumerate(tags))
    return head + rows + b"\0" * (4 * len(tags) + extra)


def woff2(variable=False) -> bytes:
    # cmap 0, head 1, hhea 2, maxp 4; glyf 10 e loca 11 trasformate (due lunghezze), fvar 47.
    rows = b"".join(bytes([i, 4]) for i in (0, 1, 2, 4)) + bytes([10, 4, 4, 11, 4, 0]) + (bytes([47, 4]) if variable else b"")
    count = 7 if variable else 6
    body = rows + b"\0" * 20
    return b"wOF2" + b"\x00\x01\x00\x00" + struct.pack(">LHHLL", 48 + len(body), count, 0, 200, 20) + b"\0" * 24 + body


def _upload(client, data, name="Atlante-Regular.ttf"):
    return client.put("/api/me/font", files={"file": (name, data)})


def test_inspect_reads_the_tables():
    assert (inspect(sfnt()).kind, inspect(sfnt()).variable) == ("ttf", False)
    assert inspect(sfnt([*NEEDED, "fvar"])).variable is True
    assert inspect(sfnt(["CFF", "cmap", "head", "hhea", "maxp"], b"OTTO")).kind == "otf"
    assert (inspect(woff2()).kind, inspect(woff2()).variable) == ("woff2", False)
    assert inspect(woff2(variable=True)).variable is True


@pytest.mark.parametrize("data", [
    b"", b"ciao", b"<html>", b"wOF2", b"\x89PNG\r\n\x1a\n" + b"\0" * 99,
    sfnt()[:40], sfnt(["cmap", "head"]), woff2()[:-1], b"wOFF" + b"\0" * 60,
])
def test_inspect_refuses_what_is_not_a_font(data):
    with pytest.raises(FontError):
        inspect(data)


def test_upload_use_replace_and_remove(admin, app):
    assert admin.get("/api/me").json()["user"]["font_file"] is None
    assert admin.get("/api/me/font/file").status_code == 404
    user = _upload(admin, sfnt(), "../../Atlante  Regular.ttf").json()["user"]
    assert user["font_file"] == {"name": "Atlante Regular", "variable": False, "url": "/api/me/font/file?v=1"}
    assert user["prefs"]["custom_font_ui"] is True and user["prefs"]["custom_font_read"] is True
    r = admin.get(user["font_file"]["url"])
    assert r.content == sfnt() and r.headers["content-type"] == "font/ttf"
    assert "private" in r.headers["cache-control"] and "immutable" in r.headers["cache-control"]

    # Un file nuovo prende il posto del vecchio, con un altro indirizzo.
    user = _upload(admin, woff2(variable=True), "Bussola.woff2").json()["user"]
    assert user["font_file"] == {"name": "Bussola", "variable": True, "url": "/api/me/font/file?v=2"}
    folder = app.state.ctx.settings.data_dir / "fonts" / str(user["id"])
    assert [p.name for p in folder.iterdir()] == ["2.woff2"]

    assert admin.delete("/api/me/font").json()["user"]["font_file"] is None
    assert not folder.exists() and admin.get("/api/me/font/file").status_code == 404


def test_bad_files_are_refused(admin):
    assert _upload(admin, b"non sono un font").status_code == 422
    r = _upload(admin, sfnt(extra=MAX_FONT_BYTES))
    assert r.status_code == 413 and "2 MB" in r.json()["detail"]
    assert admin.get("/api/me").json()["user"]["font_file"] is None


def test_font_is_private_and_goes_away_with_the_user(admin, app):
    teo = invite_user(admin, app, "teo")
    me = _upload(teo, sfnt()).json()["user"]
    assert admin.get("/api/me/font/file").status_code == 404  # ognuno vede solo il suo
    folder = app.state.ctx.settings.data_dir / "fonts" / str(me["id"])
    assert folder.exists()
    assert admin.delete(f"/api/admin/users/{me['id']}").status_code == 200
    assert not folder.exists()


def test_admin_switch(admin):
    assert admin.get("/api/auth/state").json()["features"]["custom_fonts"] is True
    _upload(admin, sfnt())
    admin.patch("/api/admin/settings", json={"custom_fonts": False})
    assert admin.get("/api/auth/state").json()["features"]["custom_fonts"] is False
    assert _upload(admin, sfnt()).status_code == 403
    assert admin.get("/api/me/font/file").status_code == 404
    admin.patch("/api/admin/settings", json={"custom_fonts": True})
    assert admin.get("/api/me/font/file").status_code == 200  # il file era rimasto
