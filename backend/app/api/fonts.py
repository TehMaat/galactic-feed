"""Il font caricato dall'utente (#98): uno per utente, visibile solo a lui.

Il file sta in data/fonts/<utente>/ (quindi nel backup di /data). L'amministratore può spegnere la
funzione per tutti (instance.custom_fonts): i file restano, ma non si usano e non se ne caricano.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile

from ..deps import AppContext, User, current_user, get_ctx, get_db, user_from_row
from ..fontfile import MAX_FONT_BYTES, MEDIA_TYPES, FontError, inspect
from ..i18n import tk
from .common import user_payload

router = APIRouter(prefix="/api/me/font", tags=["profilo"])


def font_dir(ctx: AppContext, user_id: int) -> Path:
    return Path(ctx.settings.data_dir) / "fonts" / str(user_id)


def remove_files(ctx: AppContext, user_id: int) -> None:
    shutil.rmtree(font_dir(ctx, user_id), ignore_errors=True)


def _payload(conn: sqlite3.Connection, user_id: int) -> dict:
    return {"user": user_payload(user_from_row(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()))}


def clean_name(filename: str | None) -> str:
    """Il nome da mostrare, dal nome del file: «Atlante-Regular.woff2» → «Atlante-Regular»."""
    name = "".join(c for c in Path((filename or "").replace("\\", "/")).name if c.isprintable())
    return " ".join(Path(name).stem.split())[:60] or "Font"


@router.put("")
def upload_font(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
):
    """Carica il font (.woff2, .ttf o .otf, al massimo 2 MB) al posto di quello di prima."""
    if not ctx.instance.get("custom_fonts", conn):
        raise HTTPException(status_code=403, detail=tk("L'amministratore ha spento i font personali."))
    data = file.file.read(MAX_FONT_BYTES + 1)
    if len(data) > MAX_FONT_BYTES:
        raise HTTPException(status_code=413, detail=tk("Il font è troppo grande: al massimo 2 MB."))
    try:
        info = inspect(data)
    except FontError:
        raise HTTPException(status_code=422, detail=tk("Il file non è un font: usa un .woff2, .ttf o .otf."))
    folder = font_dir(ctx, user.id)
    folder.mkdir(parents=True, exist_ok=True)
    with conn:
        version = conn.execute(
            "UPDATE users SET font_name = ?, font_type = ?, font_variable = ?, font_v = font_v + 1 WHERE id = ? RETURNING font_v",
            (clean_name(file.filename), info.kind, int(info.variable), user.id),
        ).fetchone()[0]
        target = folder / f"{version}.{info.kind}"
        partial = target.with_suffix(".tmp")
        partial.write_bytes(data)
        os.replace(partial, target)
    for old in folder.iterdir():
        if old != target:
            old.unlink(missing_ok=True)
    return _payload(conn, user.id)


@router.delete("")
def delete_font(user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    with conn:
        conn.execute("UPDATE users SET font_name = '', font_type = '', font_variable = 0 WHERE id = ?", (user.id,))
    remove_files(ctx, user.id)
    return _payload(conn, user.id)


@router.get("/file")
def font_file(user: User = Depends(current_user), conn: sqlite3.Connection = Depends(get_db), ctx: AppContext = Depends(get_ctx)):
    """Il file, solo per chi l'ha caricato. L'indirizzo cambia (?v=) a ogni font nuovo."""
    row = conn.execute("SELECT font_type, font_v FROM users WHERE id = ?", (user.id,)).fetchone()
    path = font_dir(ctx, user.id) / f"{row['font_v']}.{row['font_type']}"
    if row["font_type"] not in MEDIA_TYPES or not path.is_file() or not ctx.instance.get("custom_fonts", conn):
        raise HTTPException(status_code=404, detail=tk("Nessun font caricato."))
    return Response(
        content=path.read_bytes(),
        media_type=MEDIA_TYPES[row["font_type"]],
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )
