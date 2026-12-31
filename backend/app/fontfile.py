"""Riconosce un file di font (#98): TrueType, OpenType o WOFF2, guardando la sua struttura.

Non basta l'estensione né la firma dei primi byte: si legge l'elenco delle tabelle e si controlla
che ci siano quelle senza cui un font non è un font. Il contenuto dei glifi lo controlla il
browser, che rifiuta da solo i file rovinati.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

MAX_FONT_BYTES = 2 * 1024 * 1024
MEDIA_TYPES = {"woff2": "font/woff2", "ttf": "font/ttf", "otf": "font/otf"}

_SFNT = {b"\x00\x01\x00\x00": "ttf", b"true": "ttf", b"OTTO": "otf"}
# Le tabelle che WOFF2 indica con un numero invece che con il nome (specifica W3C, 5.2).
_WOFF2_TAGS = (
    "cmap head hhea hmtx maxp name OS/2 post cvt fpgm glyf loca prep CFF VORG EBDT EBLC gasp hdmx kern LTSH PCLT VDMX"
    " vhea vmtx BASE GDEF GPOS GSUB EBSC JSTF MATH CBDT CBLC COLR CPAL SVG sbix acnt avar bdat bloc bsln cvar fdsc"
    " feat fmtx fvar gvar hsty just lcar mort morx opbd prop trak Zapf Silf Glat Gloc Feat Sill"
).split()


class FontError(ValueError):
    pass


@dataclass(frozen=True)
class FontInfo:
    kind: str  # woff2 · ttf · otf
    variable: bool  # ha più pesi nello stesso file


def _sfnt_tables(data: bytes) -> set[str]:
    count = struct.unpack(">H", data[4:6])[0]
    if not count or 12 + count * 16 > len(data):
        raise FontError
    tags = set()
    for i in range(count):
        tag, _, offset, length = struct.unpack(">4sLLL", data[12 + i * 16 : 28 + i * 16])
        if offset + length > len(data):
            raise FontError
        tags.add(tag.decode("latin-1").strip())
    return tags


def _base128(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    for i in range(5):
        byte = data[pos + i]
        if i == 0 and byte == 0x80:
            raise FontError
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, pos + i + 1
    raise FontError


def _woff2_tables(data: bytes) -> set[str]:
    length, count = struct.unpack(">LH", data[8:14])
    if length != len(data) or not count:
        raise FontError
    pos, tags = 48, set()
    for _ in range(count):
        flags = data[pos]
        pos += 1
        if flags & 0x3F == 0x3F:
            tag = data[pos : pos + 4].decode("latin-1").strip()
            pos += 4
        else:
            tag = _WOFF2_TAGS[flags & 0x3F]
        _, pos = _base128(data, pos)
        # glyf e loca sono trasformate con la versione 0, le altre tabelle con una diversa da 0.
        if (flags >> 6 == 0) if tag in ("glyf", "loca") else (flags >> 6 != 0):
            _, pos = _base128(data, pos)
        tags.add(tag)
    return tags


def inspect(data: bytes) -> FontInfo:
    """Che font è, oppure FontError se non lo è."""
    try:
        if data[:4] == b"wOF2":
            kind, tags = "woff2", _woff2_tables(data)
        elif data[:4] in _SFNT:
            kind, tags = _SFNT[data[:4]], _sfnt_tables(data)
        else:
            raise FontError
    except (IndexError, struct.error):
        raise FontError
    if not {"cmap", "head", "hhea", "maxp"} <= tags or not tags & {"glyf", "CFF", "CFF2"}:
        raise FontError
    return FontInfo(kind, "fvar" in tags)
