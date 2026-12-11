#!/usr/bin/env python3
"""Генератор статических UML-диаграмм (ЛР №6) для проекта KeyNest 1.0.

Создаёт редактируемые XML-файлы draw.io (*.drawio), растровые PNG (uml/images/)
и PDF-приложения (uml/*.pdf) для подсистемы разблокировки хранилища (UC02):
  - Приложение_А_Диаграмма_классов
  - Приложение_Б_Диаграмма_компонентов
  - Приложение_В_Диаграмма_развертывания
  - images/xml-and-class-preview.png
"""

from __future__ import annotations

import math
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable, Sequence
from xml.dom import minidom

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"
IMG_DIR.mkdir(parents=True, exist_ok=True)

# Цветовая палитра (соответствует стилю ЛР №6: внешние/библиотечные классы — голубые)
BG_WHITE = (255, 255, 255)
INK = (24, 24, 28)
INK_MUTED = (85, 92, 102)
BLUE_FILL = (219, 232, 247)      # #dbe8f7
BLUE_HEADER = (202, 221, 242)    # #caddf2
GRAY_FILL = (246, 248, 250)      # #f6f8fa
FOLDER_FILL = (252, 252, 254)
ARTIFACT_FILL = (242, 246, 252)
FRAME_BG = (255, 255, 255)
BORDER = (30, 34, 40)


def load_font(size: int, bold: bool = False, italic: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    if mono:
        candidates = ["consola.ttf", "lucon.ttf", "cour.ttf"]
    elif bold and italic:
        candidates = ["segoeuiz.ttf", "arialbi.ttf"]
    elif bold:
        candidates = ["segoeuib.ttf", "arialbd.ttf"]
    elif italic:
        candidates = ["segoeuii.ttf", "ariali.ttf"]
    else:
        candidates = ["segoeui.ttf", "arial.ttf"]
    for name in candidates:
        p = win / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Вспомогательные функции рисования Pillow
# ---------------------------------------------------------------------------
def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    color=INK,
    width: int = 2,
    dash: int = 10,
    gap: int = 7,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line(
            [(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)],
            fill=color,
            width=width,
        )
        pos += dash + gap


def draw_polyline(
    draw: ImageDraw.ImageDraw,
    pts: Sequence[tuple[float, float]],
    color=INK,
    width: int = 2,
    dashed: bool = False,
) -> None:
    for a, b in zip(pts, pts[1:]):
        if dashed:
            draw_dashed_line(draw, a, b, color=color, width=width)
        else:
            draw.line([a, b], fill=color, width=width)


def draw_open_arrow(
    draw: ImageDraw.ImageDraw,
    tip: tuple[float, float],
    prev: tuple[float, float],
    size: float = 13,
    color=INK,
    width: int = 2,
) -> None:
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    a1 = ang + math.radians(150)
    a2 = ang - math.radians(150)
    p1 = (tip[0] + size * math.cos(a1), tip[1] + size * math.sin(a1))
    p2 = (tip[0] + size * math.cos(a2), tip[1] + size * math.sin(a2))
    draw.line([p1, tip, p2], fill=color, width=width)


def draw_hollow_triangle(
    draw: ImageDraw.ImageDraw,
    tip: tuple[float, float],
    prev: tuple[float, float],
    size: float = 16,
    color=INK,
    width: int = 2,
) -> None:
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    a1 = ang + math.radians(152)
    a2 = ang - math.radians(152)
    p1 = (tip[0] + size * math.cos(a1), tip[1] + size * math.sin(a1))
    p2 = (tip[0] + size * math.cos(a2), tip[1] + size * math.sin(a2))
    draw.polygon([tip, p1, p2], fill=BG_WHITE, outline=color)
    draw.line([tip, p1, p2, tip], fill=color, width=width)


def draw_hollow_diamond(
    draw: ImageDraw.ImageDraw,
    origin: tuple[float, float],
    nxt: tuple[float, float],
    length: float = 18,
    half_w: float = 7,
    color=INK,
    width: int = 2,
) -> None:
    ang = math.atan2(nxt[1] - origin[1], nxt[0] - origin[0])
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    mid = (origin[0] + ux * (length / 2), origin[1] + uy * (length / 2))
    far = (origin[0] + ux * length, origin[1] + uy * length)
    left = (mid[0] + nx * half_w, mid[1] + ny * half_w)
    right = (mid[0] - nx * half_w, mid[1] - ny * half_w)
    draw.polygon([origin, left, far, right], fill=BG_WHITE, outline=color)
    draw.line([origin, left, far, right, origin], fill=color, width=width)


def draw_label_pill(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    color=INK,
    bg=BG_WHITE,
    pad_x: int = 6,
    pad_y: int = 2,
) -> None:
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0 = cx - tw / 2 - pad_x
    y0 = cy - th / 2 - pad_y
    x1 = cx + tw / 2 + pad_x
    y1 = cy + th / 2 + pad_y
    draw.rectangle([x0, y0, x1, y1], fill=bg)
    draw.text((cx - tw / 2, cy - th / 2 - bb[1] / 2), text, fill=color, font=font)


def draw_component_icon(draw: ImageDraw.ImageDraw, x: int, y: int, scale: float = 1.0) -> None:
    """Классический значок UML-компонента в правом верхнем углу."""
    w = int(20 * scale)
    h = int(24 * scale)
    tab_w = int(8 * scale)
    tab_h = int(5 * scale)
    draw.rectangle([x + tab_w // 2, y, x + tab_w // 2 + w, y + h], fill=BG_WHITE, outline=BORDER, width=2)
    draw.rectangle([x, y + int(4 * scale), x + tab_w, y + int(4 * scale) + tab_h], fill=BG_WHITE, outline=BORDER, width=2)
    draw.rectangle([x, y + int(14 * scale), x + tab_w, y + int(14 * scale) + tab_h], fill=BG_WHITE, outline=BORDER, width=2)


def draw_artifact_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Значок файла/артефакта с загнутым уголком."""
    w, h, fold = 18, 22, 6
    pts = [(x, y), (x + w - fold, y), (x + w, y + fold), (x + w, y + h), (x, y + h)]
    draw.polygon(pts, fill=BG_WHITE, outline=BORDER)
    draw.line(pts + [pts[0]], fill=BORDER, width=2)
    draw.line([(x + w - fold, y), (x + w - fold, y + fold), (x + w, y + fold)], fill=BORDER, width=2)


def draw_library_gear_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Значок библиотеки (документ с шестерёнкой, как в эталоне ЛР6)."""
    draw_artifact_icon(draw, x, y)
    cx, cy, r = x + 9, y + 13, 4
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BORDER, width=2)
    for deg in range(0, 360, 60):
        rad = math.radians(deg)
        draw.line(
            [(cx + (r - 1) * math.cos(rad), cy + (r - 1) * math.sin(rad)),
             (cx + (r + 2) * math.cos(rad), cy + (r + 2) * math.sin(rad))],
            fill=BORDER,
            width=2,
        )


def draw_port(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: int = 12) -> None:
    hs = size / 2
    draw.rectangle([cx - hs, cy - hs, cx + hs, cy + hs], fill=BG_WHITE, outline=BORDER, width=2)


def draw_ball_socket_horizontal(
    draw: ImageDraw.ImageDraw,
    x_provider: float,
    x_consumer: float,
    y: float,
    label: str,
    font: ImageFont.FreeTypeFont,
    ball_radius: float = 8,
    socket_radius: float = 12,
    label_dy: float = -24,
) -> None:
    """Горизонтальное соединение ball-and-socket между портами.

    x_provider — x-координата порта, предоставляющего интерфейс (шар);
    x_consumer — x-координата порта, требующего интерфейс (гнездо).
    """
    xm = (x_provider + x_consumer) / 2.0
    if x_provider < x_consumer:
        # provider left -> ball at xm, socket wraps from right
        draw.line([(x_provider, y), (xm - ball_radius, y)], fill=INK, width=2)
        draw.ellipse([xm - ball_radius, y - ball_radius, xm + ball_radius, y + ball_radius],
                     fill=BG_WHITE, outline=INK, width=2)
        draw.arc([xm - socket_radius, y - socket_radius, xm + socket_radius, y + socket_radius],
                 start=105, end=255, fill=INK, width=2)
        # Wait: Pillow arc angles: 0=3 o'clock, 90=6 o'clock, 180=9 o'clock, 270=12 o'clock.
        # Socket coming from right wraps the RIGHT side of ball -> angles -75..75 (285..75)
        draw.rectangle([xm - socket_radius - 1, y - socket_radius - 1, xm - ball_radius - 1, y + socket_radius + 1],
                       fill=BG_WHITE)
        draw.line([(x_provider, y), (xm - ball_radius, y)], fill=INK, width=2)
        draw.arc([xm - socket_radius, y - socket_radius, xm + socket_radius, y + socket_radius],
                 start=285, end=75, fill=INK, width=2)
        draw.line([(xm + socket_radius, y), (x_consumer, y)], fill=INK, width=2)
    else:
        # provider right -> ball at xm, socket comes from left wrapping LEFT side (105..255)
        draw.line([(x_provider, y), (xm + ball_radius, y)], fill=INK, width=2)
        draw.ellipse([xm - ball_radius, y - ball_radius, xm + ball_radius, y + ball_radius],
                     fill=BG_WHITE, outline=INK, width=2)
        draw.arc([xm - socket_radius, y - socket_radius, xm + socket_radius, y + socket_radius],
                 start=105, end=255, fill=INK, width=2)
        draw.line([(x_consumer, y), (xm - socket_radius, y)], fill=INK, width=2)
    draw_label_pill(draw, xm, y + label_dy, label, font)


def save_png_and_pdf(img: Image.Image, png_path: Path, pdf_path: Path) -> None:
    rgb = img.convert("RGB")
    rgb.save(png_path, "PNG", optimize=True)
    rgb.save(pdf_path, "PDF", resolution=150.0)


# ---------------------------------------------------------------------------
# Построитель валидного XML для draw.io (mxfile)
# ---------------------------------------------------------------------------
class DrawioBuilder:
    def __init__(self, diagram_name: str, page_w: int, page_h: int) -> None:
        self.mxfile = ET.Element("mxfile", host="app.diagrams.net", modified="2026-12-03T10:00:00.000Z", version="24.7.17")
        self.diagram = ET.SubElement(self.mxfile, "diagram", id="keynest-uml", name=diagram_name)
        self.model = ET.SubElement(
            self.diagram,
            "mxGraphModel",
            dx="1422",
            dy="794",
            grid="1",
            gridSize="10",
            guides="1",
            tooltips="1",
            connect="1",
            arrows="1",
            fold="1",
            page="1",
            pageScale="1",
            pageWidth=str(page_w),
            pageHeight=str(page_h),
            math="0",
            shadow="0",
        )
        self.root = ET.SubElement(self.model, "root")
        ET.SubElement(self.root, "mxCell", id="0")
        ET.SubElement(self.root, "mxCell", id="1", parent="0")
        self._next_id = 2

    def next_id(self) -> str:
        cid = str(self._next_id)
        self._next_id += 1
        return cid

    def add_vertex(
        self,
        value: str,
        x: int,
        y: int,
        w: int,
        h: int,
        style: str,
        parent: str = "1",
        cell_id: str | None = None,
    ) -> str:
        cid = cell_id or self.next_id()
        cell = ET.SubElement(self.root, "mxCell", id=cid, value=value, style=style, vertex="1", parent=parent)
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})
        return cid

    def add_edge(
        self,
        source: str,
        target: str,
        style: str,
        value: str = "",
        waypoints: Sequence[tuple[int, int]] = (),
        parent: str = "1",
    ) -> str:
        cid = self.next_id()
        cell = ET.SubElement(
            self.root,
            "mxCell",
            id=cid,
            value=value,
            style=style,
            edge="1",
            parent=parent,
            source=source,
            target=target,
        )
        geo = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
        if waypoints:
            arr = ET.SubElement(geo, "Array", **{"as": "points"})
            for wx, wy in waypoints:
                ET.SubElement(arr, "mxPoint", x=str(wx), y=str(wy))
        return cid

    def save(self, path: Path) -> None:
        raw = ET.tostring(self.mxfile, encoding="utf-8")
        pretty = minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8")
        path.write_bytes(pretty)


# ---------------------------------------------------------------------------
# 1. Диаграмма классов (Приложение А — 013-class-unlock)
# ---------------------------------------------------------------------------
CLASS_SPECS = [
    # Row 1: External & Interfaces (light-blue)
    {
        "id": "qdialog",
        "col": 0, "row": 0, "x": 50, "y": 40, "w": 490, "h": 215,
        "external": True,
        "stereotype": "«external class»",
        "name": "Qt6::QDialog",
        "attrs": [
            "- modal: bool = true",
            "- result_code: int = 0",
        ],
        "ops": [
            "+ exec(): int",
            "+ accept(): void",
            "+ reject(): void",
        ],
    },
    {
        "id": "icrypto",
        "col": 1, "row": 0, "x": 600, "y": 40, "w": 520, "h": 215,
        "external": True,
        "stereotype": "«interface»",
        "name": "keynest::ICryptoProvider",
        "attrs": [],
        "ops": [
            "+ derive_key(pwd: SecureBuffer&, keyfile: span, hdr): SecureBuffer",
            "+ encrypt_aead(key: SecureBuffer&, hdr, plain): vector<uint8>",
            "+ decrypt_aead(key: SecureBuffer&, hdr, cipher, out): bool",
        ],
    },
    {
        "id": "irepo",
        "col": 2, "row": 0, "x": 1180, "y": 40, "w": 500, "h": 215,
        "external": True,
        "stereotype": "«interface»",
        "name": "keynest::IVaultRepository",
        "attrs": [],
        "ops": [
            "+ read_file(path: path&, out: VaultFileData&): bool",
            "+ write_atomic(path: path&, data: span<const uint8>): bool",
            "+ list_backups(dir: path&, stem: string&): vector<path>",
        ],
    },
    {
        "id": "iprofile",
        "col": 3, "row": 0, "x": 1740, "y": 40, "w": 450, "h": 215,
        "external": True,
        "stereotype": "«interface»",
        "name": "keynest::IProfileStore",
        "attrs": [],
        "ops": [
            "+ load_state(vault_id: string&): AppProfileState",
            "+ save_state(vault_id: string&, st: AppProfileState&): bool",
        ],
    },
    # Row 2: Concrete UI & Implementations (white)
    {
        "id": "unlock_dlg",
        "col": 0, "row": 1, "x": 50, "y": 355, "w": 490, "h": 270,
        "external": False,
        "stereotype": "",
        "name": "keynest::gui::UnlockDialog",
        "attrs": [
            "- service_: UnlockService&",
            "- vault_path_: QString",
            "- keyfile_path_: QString",
            "- backoff_timer_: QTimer",
        ],
        "ops": [
            "+ «create» UnlockDialog(svc: UnlockService&)",
            "+ on_unlock_clicked(): void",
            "+ show_backoff_countdown(sec: uint32): void",
            "+ prompt_backup_restore(backups: vector<path>): void",
        ],
    },
    {
        "id": "crypto_impl",
        "col": 1, "row": 1, "x": 600, "y": 355, "w": 520, "h": 270,
        "external": False,
        "stereotype": "",
        "name": "keynest::KeyNestCryptoProvider",
        "attrs": [
            "+ kKeySizeBytes: size_t = 32  {static}",
            "+ kTagSizeBytes: size_t = 16  {static}",
        ],
        "ops": [
            "+ «create» KeyNestCryptoProvider()",
            "+ derive_key(pwd: SecureBuffer&, keyfile: span, hdr): SecureBuffer",
            "+ encrypt_aead(key: SecureBuffer&, hdr, plain): vector<uint8>",
            "+ decrypt_aead(key: SecureBuffer&, hdr, cipher, out): bool",
        ],
    },
    {
        "id": "repo_impl",
        "col": 2, "row": 1, "x": 1180, "y": 355, "w": 500, "h": 270,
        "external": False,
        "stereotype": "",
        "name": "keynest::FileVaultRepository",
        "attrs": [
            "- backup_limit_: size_t = 10",
        ],
        "ops": [
            "+ «create» FileVaultRepository(backup_limit: size_t = 10)",
            "+ read_file(path: path&, out: VaultFileData&): bool",
            "+ write_atomic(path: path&, data: span<const uint8>): bool",
            "+ list_backups(dir: path&, stem: string&): vector<path>",
        ],
    },
    {
        "id": "profile_impl",
        "col": 3, "row": 1, "x": 1740, "y": 355, "w": 450, "h": 270,
        "external": False,
        "stereotype": "",
        "name": "keynest::FileProfileStore",
        "attrs": [
            "- profile_dir_: filesystem::path",
        ],
        "ops": [
            "+ «create» FileProfileStore(profile_dir: path)",
            "+ load_state(vault_id: string&): AppProfileState",
            "+ save_state(vault_id: string&, st: AppProfileState&): bool",
        ],
    },
    # Row 3: UnlockService + CryptoBindings + VaultHeader + BackoffPolicy
    {
        "id": "unlock_svc",
        "col": 0, "row": 2, "x": 50, "y": 760, "w": 490, "h": 295,
        "external": False,
        "stereotype": "",
        "name": "keynest::UnlockService",
        "attrs": [
            "- crypto_: ICryptoProvider&",
            "- repo_: IVaultRepository&",
            "- profile_: IProfileStore&",
            "- logger_: RotatingLogger&",
        ],
        "ops": [
            "+ «create» UnlockService(crypto, repo, profile, logger)",
            "+ unlock(req: UnlockRequest&): UnlockResult",
            "+ create_vault(path, pwd, keyfile, plain): bool",
            "+ remaining_lockout_sec(vault_id, now_sec): uint32",
        ],
    },
    {
        "id": "libsodium",
        "col": 1, "row": 2, "x": 600, "y": 760, "w": 520, "h": 255,
        "external": True,
        "stereotype": "«external library»",
        "name": "libsodium::CryptoBindings",
        "attrs": [
            "+ crypto_pwhash_ALG_ARGON2ID13: int  {static}",
            "+ crypto_aead_xchacha20poly1305_ABYTES: size_t = 16  {static}",
        ],
        "ops": [
            "+ crypto_pwhash(out, pwd, salt, ops, mem): int  {static}",
            "+ crypto_generichash_blake2b(out, in): int  {static}",
            "+ crypto_aead_xchacha20poly1305_ietf_decrypt(...): int  {static}",
            "+ sodium_memzero(ptr: void*, len: size_t): void  {static}",
        ],
    },
    {
        "id": "header",
        "col": 2, "row": 2, "x": 1180, "y": 760, "w": 500, "h": 295,
        "external": False,
        "stereotype": "«struct»",
        "name": "keynest::VaultHeader",
        "attrs": [
            "+ kHeaderSizeBytes: size_t = 56  {static}",
            "+ kFlagKeyfile: uint16 = 0x0001  {static}",
            "+ format_version: uint16 = 1",
            "+ flags: uint16 = 0",
            "+ argon2_mem_kib: uint32 = 65536",
            "+ salt: array<uint8, 16>; nonce: array<uint8, 24>",
        ],
        "ops": [
            "+ requires_keyfile(): bool",
            "+ serialize(): vector<uint8>",
            "+ parse(raw: span<const uint8>, out): HeaderStatus  {static}",
        ],
    },
    {
        "id": "backoff",
        "col": 3, "row": 2, "x": 1740, "y": 760, "w": 450, "h": 255,
        "external": False,
        "stereotype": "",
        "name": "keynest::BackoffPolicy",
        "attrs": [
            "- failed_attempts_: uint32 = 0",
        ],
        "ops": [
            "+ record_failure(): uint32",
            "+ record_success(): void",
            "+ failed_attempts(): uint32",
            "+ delay_for_attempts(attempts: uint32): uint32  {static}",
        ],
    },
    # Row 4: SecureBuffer & RotatingLogger
    {
        "id": "secbuf",
        "col": 1, "row": 3, "x": 540, "y": 1150, "w": 520, "h": 230,
        "external": False,
        "stereotype": "",
        "name": "keynest::SecureBuffer",
        "attrs": [
            "- data_: vector<uint8>",
        ],
        "ops": [
            "+ «create» SecureBuffer(sv: string_view)",
            "+ clear(): void",
            "+ bytes(): span<const uint8>",
            "+ ~SecureBuffer()",
        ],
    },
    {
        "id": "logger",
        "col": 2, "row": 3, "x": 1220, "y": 1150, "w": 560, "h": 230,
        "external": False,
        "stereotype": "",
        "name": "keynest::RotatingLogger",
        "attrs": [
            "- log_file_: filesystem::path",
            "- max_bytes_: size_t = 1048576; max_files_: size_t = 3",
            "- secrets_: vector<string>",
        ],
        "ops": [
            "+ register_secret(secret: string): void",
            "+ log(level: string&, message: string&): void",
            "+ sanitize(text, secrets): string  {static}",
        ],
    },
]


def draw_class_box(draw: ImageDraw.ImageDraw, spec: dict, fonts: dict) -> None:
    x, y, w, h = spec["x"], spec["y"], spec["w"], spec["h"]
    fill = BLUE_FILL if spec["external"] else BG_WHITE
    hdr_fill = BLUE_HEADER if spec["external"] else BG_WHITE

    # Внешняя рамка
    draw.rectangle([x, y, x + w, y + h], fill=fill, outline=BORDER, width=2)

    # Шапка
    cy = y + 8
    has_st = bool(spec["stereotype"])
    hdr_h = 54 if has_st else 36
    draw.rectangle([x, y, x + w, y + hdr_h], fill=hdr_fill, outline=BORDER, width=2)

    if has_st:
        st_bb = draw.textbbox((0, 0), spec["stereotype"], font=fonts["stereo"])
        st_w = st_bb[2] - st_bb[0]
        draw.text((x + (w - st_w) / 2, y + 6), spec["stereotype"], fill=INK_MUTED, font=fonts["stereo"])
        nm_y = y + 26
    else:
        nm_y = y + 8

    nm_font = fonts["title_it"] if spec["stereotype"] == "«interface»" else fonts["title"]
    nm_bb = draw.textbbox((0, 0), spec["name"], font=nm_font)
    nm_w = nm_bb[2] - nm_bb[0]
    draw.text((x + (w - nm_w) / 2, nm_y), spec["name"], fill=INK, font=nm_font)

    # Раздел атрибутов
    attr_top = y + hdr_h
    line_h = 22
    attrs = spec["attrs"]
    attr_h = max(20, len(attrs) * line_h + 14) if attrs else 18
    ay = attr_top + 7
    for line in attrs:
        is_static = "{static}" in line
        clean = line.replace("  {static}", "")
        draw.text((x + 12, ay), clean, fill=INK, font=fonts["body"])
        if is_static:
            bb = draw.textbbox((x + 12, ay), clean, font=fonts["body"])
            draw.line([(bb[0], bb[3] + 1), (bb[2], bb[3] + 1)], fill=INK, width=1)
        ay += line_h

    sep_y = attr_top + attr_h
    draw.line([(x, sep_y), (x + w, sep_y)], fill=BORDER, width=2)

    # Раздел операций
    oy = sep_y + 7
    for line in spec["ops"]:
        is_static = "{static}" in line
        clean = line.replace("  {static}", "")
        draw.text((x + 12, oy), clean, fill=INK, font=fonts["body"])
        if is_static:
            bb = draw.textbbox((x + 12, oy), clean, font=fonts["body"])
            draw.line([(bb[0], bb[3] + 1), (bb[2], bb[3] + 1)], fill=INK, width=1)
        oy += line_h


def build_class_diagram() -> None:
    W, H = 2240, 1440
    img = Image.new("RGB", (W, H), BG_WHITE)
    draw = ImageDraw.Draw(img)

    fonts = {
        "stereo": load_font(15, italic=True),
        "title": load_font(18, bold=True),
        "title_it": load_font(18, bold=True, italic=True),
        "body": load_font(14),
        "edge": load_font(14, italic=True),
        "role": load_font(14),
        "legend": load_font(15),
    }

    by_id = {c["id"]: c for c in CLASS_SPECS}

    # --- Сначала рисуем линии связей (в коридорах между рядами — 0 наложений!) ---
    # 1. Наследование UnlockDialog -> Qt6::QDialog (вертикально вверх)
    p_from = (295, 355)
    p_to = (295, 255)
    draw_polyline(draw, [p_from, p_to])
    draw_hollow_triangle(draw, p_to, p_from)

    # 2. Реализация KeyNestCryptoProvider ..|> ICryptoProvider
    for cid, iid in [("crypto_impl", "icrypto"), ("repo_impl", "irepo"), ("profile_impl", "iprofile")]:
        c = by_id[cid]
        i = by_id[iid]
        cx = c["x"] + c["w"] / 2
        pf = (cx, c["y"])
        pt = (cx, i["y"] + i["h"])
        draw_polyline(draw, [pf, pt], dashed=True)
        draw_hollow_triangle(draw, pt, pf)

    # 3. Агрегация UnlockDialog ◇--> UnlockService (вертикально вниз)
    pf = (295, 625)
    pt = (295, 760)
    draw_polyline(draw, [pf, pt])
    draw_hollow_diamond(draw, pf, pt)
    draw_open_arrow(draw, pt, pf)
    draw_label_pill(draw, 355, 692, "service_ (1)", fonts["role"])

    # 4. Агрегации UnlockService ◇--> ICryptoProvider, IVaultRepository, IProfileStore
    # Проводим по чистому коридору y=675..715 и вертикальному каналу справа от колонок!
    # 4a) UnlockService -> ICryptoProvider (вверх по x=565 до y=150, затем вправо к icrypto.left=600)
    pts_ic = [(460, 760), (460, 680), (568, 680), (568, 150), (600, 150)]
    draw_polyline(draw, pts_ic)
    draw_hollow_diamond(draw, pts_ic[0], pts_ic[1])
    draw_open_arrow(draw, pts_ic[-1], pts_ic[-2])
    draw_label_pill(draw, 514, 658, "crypto_", fonts["role"])

    # 4b) UnlockService -> IVaultRepository (по коридору y=704 до x=1150, вверх до y=150, вправо к irepo.left=1180)
    pts_ir = [(500, 760), (500, 704), (1150, 704), (1150, 150), (1180, 150)]
    draw_polyline(draw, pts_ir)
    draw_hollow_diamond(draw, pts_ir[0], pts_ir[1])
    draw_open_arrow(draw, pts_ir[-1], pts_ir[-2])
    draw_label_pill(draw, 1015, 704, "repo_ (1)", fonts["role"])

    # 4c) UnlockService -> IProfileStore (по коридору y=732 до x=1710, вверх до y=150, вправо к iprofile.left=1740)
    pts_ip = [(530, 760), (530, 732), (1710, 732), (1710, 150), (1740, 150)]
    draw_polyline(draw, pts_ip)
    draw_hollow_diamond(draw, pts_ip[0], pts_ip[1])
    draw_open_arrow(draw, pts_ip[-1], pts_ip[-2])
    draw_label_pill(draw, 1585, 732, "profile_ (1)", fonts["role"])

    # 5. Зависимости «use» из Row 2 в Row 3 (вертикально вниз)
    # 5a) KeyNestCryptoProvider ..> libsodium::CryptoBindings
    pts = [(860, 625), (860, 760)]
    draw_polyline(draw, pts, dashed=True)
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 912, 658, "«use»", fonts["edge"])

    # 5b) FileVaultRepository ..> VaultHeader
    pts = [(1430, 625), (1430, 760)]
    draw_polyline(draw, pts, dashed=True)
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 1482, 658, "«use»", fonts["edge"])

    # 6. Зависимости из UnlockService (Row 3 Col 0) к нижним классам по чистому коридору y=1085..1125
    # 6a) UnlockService ..> SecureBuffer
    pts = [(230, 1055), (230, 1265), (540, 1265)]
    draw_polyline(draw, pts, dashed=True)
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 380, 1265, "«use»", fonts["edge"])

    # 6b) UnlockService ◇--> RotatingLogger
    pts = [(330, 1055), (330, 1118), (1500, 1118), (1500, 1150)]
    draw_polyline(draw, pts)
    draw_hollow_diamond(draw, pts[0], pts[1])
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 1135, 1118, "logger_ (1)", fonts["role"])

    # 6c) UnlockService ..> VaultHeader (по коридору y=1088 -> вверх в header.bottom)
    pts = [(420, 1055), (420, 1088), (1380, 1088), (1380, 1055)]
    draw_polyline(draw, pts, dashed=True)
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 1260, 1088, "«use»", fonts["edge"])

    # 6d) UnlockService ..> BackoffPolicy (по коридору y=1088 дальше до x=1965 -> вверх в backoff.bottom)
    pts = [(1380, 1088), (1965, 1088), (1965, 1015)]
    draw_polyline(draw, pts, dashed=True)
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 1850, 1088, "«use»", fonts["edge"])

    # 6e) KeyNestCryptoProvider ..> SecureBuffer (по каналу x=582 слева от libsodium вниз к secbuf.top)
    pts = [(640, 625), (640, 650), (582, 650), (582, 1150)]
    draw_polyline(draw, pts, dashed=True)
    draw_open_arrow(draw, pts[-1], pts[-2])
    draw_label_pill(draw, 634, 1088, "«use»", fonts["edge"])

    # --- Рисуем сами блоки классов ---
    for spec in CLASS_SPECS:
        draw_class_box(draw, spec, fonts)

    # Легенда в правом нижнем углу (чистое место x=1840..2190, y=1185..1375)
    lx, ly = 1840, 1190
    draw.rectangle([lx, ly, 2190, 1375], fill=GRAY_FILL, outline=BORDER, width=1)
    draw.text((lx + 16, ly + 10), "Обозначения (013-class-unlock)", fill=INK, font=fonts["title"])
    draw.rectangle([lx + 16, ly + 46, lx + 46, ly + 68], fill=BLUE_FILL, outline=BORDER, width=2)
    draw.text((lx + 56, ly + 47), "Внешние библиотеки / интерфейсы", fill=INK, font=fonts["legend"])
    draw.rectangle([lx + 16, ly + 82, lx + 46, ly + 104], fill=BG_WHITE, outline=BORDER, width=2)
    draw.text((lx + 56, ly + 83), "Классы приложения KeyNest", fill=INK, font=fonts["legend"])
    # Векторные значки UML-связей (без проблемных символов шрифта)
    # Наследование
    draw.line([(lx + 16, ly + 126), (lx + 52, ly + 126)], fill=INK, width=2)
    draw_hollow_triangle(draw, (lx + 52, ly + 126), (lx + 16, ly + 126), size=11)
    draw.text((lx + 60, ly + 116), "наследование", fill=INK_MUTED, font=fonts["body"])
    # Реализация
    draw_dashed_line(draw, (lx + 178, ly + 126), (lx + 214, ly + 126), width=2, dash=6, gap=4)
    draw_hollow_triangle(draw, (lx + 214, ly + 126), (lx + 178, ly + 126), size=11)
    draw.text((lx + 222, ly + 116), "реализация", fill=INK_MUTED, font=fonts["body"])
    # Агрегация
    draw.line([(lx + 16, ly + 154), (lx + 52, ly + 154)], fill=INK, width=2)
    draw_hollow_diamond(draw, (lx + 16, ly + 154), (lx + 52, ly + 154), length=14, half_w=5)
    draw_open_arrow(draw, (lx + 52, ly + 154), (lx + 16, ly + 154), size=9)
    draw.text((lx + 60, ly + 144), "агрегация", fill=INK_MUTED, font=fonts["body"])
    # Зависимость
    draw_dashed_line(draw, (lx + 178, ly + 154), (lx + 214, ly + 154), width=2, dash=6, gap=4)
    draw_open_arrow(draw, (lx + 214, ly + 154), (lx + 178, ly + 154), size=9)
    draw.text((lx + 222, ly + 144), "зависимость", fill=INK_MUTED, font=fonts["body"])

    # Сохраняем PNG и PDF
    png_path = IMG_DIR / "Приложение_А_Диаграмма_классов.png"
    pdf_path = ROOT / "Приложение_А_Диаграмма_классов.pdf"
    save_png_and_pdf(img, png_path, pdf_path)

    # Строим валидный .drawio XML
    db = DrawioBuilder("Диаграмма классов — Разблокировка хранилища KeyNest", W, H)
    xml_ids: dict[str, str] = {}
    for spec in CLASS_SPECS:
        bg_hex = "#dbe8f7" if spec["external"] else "#ffffff"
        header = (f"{spec['stereotype']}<br/>" if spec["stereotype"] else "") + f"<b>{spec['name']}</b>"
        attrs_html = "<br/>".join(a.replace("<", "&lt;").replace(">", "&gt;") for a in spec["attrs"])
        ops_html = "<br/>".join(o.replace("<", "&lt;").replace(">", "&gt;") for o in spec["ops"])
        label = f"{header}<hr/>{attrs_html}<hr/>{ops_html}"
        style = (
            f"verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;"
            f"fillColor={bg_hex};strokeColor=#1e2228;fontFamily=Segoe UI;fontSize=12;"
        )
        xml_ids[spec["id"]] = db.add_vertex(label, spec["x"], spec["y"], spec["w"], spec["h"], style)

    gen_style = "endArrow=block;endFill=0;edgeStyle=orthogonalEdgeStyle;html=1;strokeColor=#1e2228;"
    real_style = "endArrow=block;endFill=0;dashed=1;edgeStyle=orthogonalEdgeStyle;html=1;strokeColor=#1e2228;"
    agg_style = "startArrow=diamondThin;startFill=0;endArrow=open;edgeStyle=orthogonalEdgeStyle;html=1;strokeColor=#1e2228;"
    use_style = "endArrow=open;dashed=1;edgeStyle=orthogonalEdgeStyle;html=1;strokeColor=#1e2228;"

    db.add_edge(xml_ids["unlock_dlg"], xml_ids["qdialog"], gen_style)
    db.add_edge(xml_ids["crypto_impl"], xml_ids["icrypto"], real_style)
    db.add_edge(xml_ids["repo_impl"], xml_ids["irepo"], real_style)
    db.add_edge(xml_ids["profile_impl"], xml_ids["iprofile"], real_style)
    db.add_edge(xml_ids["unlock_dlg"], xml_ids["unlock_svc"], agg_style, "service_")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["icrypto"], agg_style, "crypto_")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["irepo"], agg_style, "repo_")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["iprofile"], agg_style, "profile_")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["logger"], agg_style, "logger_")
    db.add_edge(xml_ids["crypto_impl"], xml_ids["libsodium"], use_style, "«use»")
    db.add_edge(xml_ids["crypto_impl"], xml_ids["secbuf"], use_style, "«use»")
    db.add_edge(xml_ids["repo_impl"], xml_ids["header"], use_style, "«use»")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["header"], use_style, "«use»")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["backoff"], use_style, "«use»")
    db.add_edge(xml_ids["unlock_svc"], xml_ids["secbuf"], use_style, "«use»")

    drawio_path = ROOT / "Приложение_А_Диаграмма_классов.drawio"
    db.save(drawio_path)


# ---------------------------------------------------------------------------
# 2. Диаграмма компонентов (Приложение Б — 014-component-unlock)
# ---------------------------------------------------------------------------
def draw_component_box(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    subtitle: str,
    fonts: dict,
    external: bool = False,
) -> None:
    fill = BLUE_FILL if external else BG_WHITE
    draw.rectangle([x, y, x + w, y + h], fill=fill, outline=BORDER, width=2)
    draw_component_icon(draw, x + w - 34, y + 10, scale=0.95)
    # Название по центру
    t_bb = draw.textbbox((0, 0), title, font=fonts["title"])
    tw = t_bb[2] - t_bb[0]
    s_bb = draw.textbbox((0, 0), subtitle, font=fonts["sub"])
    sw = s_bb[2] - s_bb[0]
    if subtitle:
        draw.text((x + (w - 28 - tw) / 2, y + h / 2 - 22), title, fill=INK, font=fonts["title"])
        draw.text((x + (w - 28 - sw) / 2, y + h / 2 + 6), subtitle, fill=INK_MUTED, font=fonts["sub"])
    else:
        draw.text((x + (w - 28 - tw) / 2, y + h / 2 - 11), title, fill=INK, font=fonts["title"])


def build_component_diagram() -> None:
    W, H = 2040, 1180
    img = Image.new("RGB", (W, H), BG_WHITE)
    draw = ImageDraw.Draw(img)

    fonts = {
        "frame": load_font(18, bold=True),
        "title": load_font(17, bold=True),
        "sub": load_font(14),
        "iface": load_font(15, italic=True),
        "dep": load_font(14, italic=True),
    }

    # Внешняя UML-рамка
    fx, fy, fw, fh = 36, 36, W - 72, H - 72
    draw.rectangle([fx, fy, fx + fw, fy + fh], fill=FRAME_BG, outline=BORDER, width=2)
    # Скошенный ярлык рамки (pentagon tab)
    tab_pts = [(fx, fy), (fx + 460, fy), (fx + 460, fy + 26), (fx + 436, fy + 44), (fx, fy + 44)]
    draw.polygon(tab_pts, fill=GRAY_FILL, outline=BORDER)
    draw.line(tab_pts + [tab_pts[0]], fill=BORDER, width=2)
    draw.text((fx + 18, fy + 10), "cmp  Разблокировка хранилища KeyNest", fill=INK, font=fonts["frame"])

    # Компоненты (4 чёткие колонки слева направо — нулевое пересечение связей!)
    comps = {
        # Колонка 1: Клиенты ядра и UI-фреймворк
        "ui": (90, 210, 320, 130, "UnlockDialog", "«keynest-gui»", False),
        "cli": (90, 490, 320, 120, "list_entries", "«CLI-утилита»", False),
        "qt6": (90, 810, 320, 120, "Qt 6 Widgets", "«external library»", True),
        # Колонка 2: Оркестратор разблокировки
        "svc": (630, 240, 310, 620, "UnlockService", "«keynest-core»", False),
        # Колонка 3: Реализации сервисов ядра (4 строки)
        "crypto": (1180, 140, 300, 130, "CryptoEngine", "«keynest-core»", False),
        "storage": (1180, 370, 300, 130, "VaultStorage", "«keynest-core»", False),
        "profile": (1180, 600, 300, 130, "ProfileBackoffStore", "«keynest-core»", False),
        "logger": (1180, 830, 300, 130, "AuditLogger", "«keynest-core»", False),
        # Колонка 4: Внешняя криптобиблиотека и локальные ресурсы ОС
        "sodium": (1650, 140, 300, 130, "libsodium 1.0.20", "«external library»", True),
        "vault_fs": (1650, 370, 300, 130, "Файлы хранилища", ".knv / .key / backup/", True),
        "prof_fs": (1650, 600, 300, 130, "Профиль ОС", "profile_state.ini", True),
        "log_fs": (1650, 830, 300, 130, "Журнал событий", "keynest.log (3×1 МБ)", True),
    }

    for k, (x, y, w, h, title, sub, ext) in comps.items():
        draw_component_box(draw, x, y, w, h, title, sub, fonts, external=ext)

    # --- Соединения ---
    # 1. UnlockDialog -> UnlockService (ball-and-socket IUnlockService на y=275)
    # UnlockService (x=630) предоставляет IUnlockService, UnlockDialog (x=410) требует его
    draw_ball_socket_horizontal(draw, x_provider=630, x_consumer=410, y=275, label="IUnlockService", font=fonts["iface"])
    draw_port(draw, 410, 275)
    draw_port(draw, 630, 275)

    # 2. CLI list_entries -> UnlockService (ball-and-socket IUnlockService на y=550)
    draw_ball_socket_horizontal(draw, x_provider=630, x_consumer=410, y=550, label="IUnlockService", font=fonts["iface"])
    draw_port(draw, 410, 550)
    draw_port(draw, 630, 550)

    # 3. UnlockDialog ..> Qt 6 Widgets (вертикальная пунктирная зависимость слева по x=145? Нет, между ui и qt6 есть cli — обводим слева от cli по x=64 или прямо из ui.bottom? Поместим cli ниже qt6? Нет, проведём аккуратно по левому коридору x=64!)
    # Подождите: ещё чище поменять местами cli (y=810) и qt6 (y=490)?
    # НЕТ! Если qt6 на y=490, тогда cli на y=810, и связь cli -> UnlockService (y=870? UnlockService кончается на y=860, продлим до y=910!).
    # Давайте перерисуем чище: проведём от ui.left (x=90, y=300) -> x=62 -> y=870 -> qt6.left (x=90, y=870)? Нет, смена порядка qt6 и cli — ещё аккуратнее, без обводки!
    # Сейчас проверим:
    #   ui: y=140..270 (центр 205 -> порт к svc на y=205)
    #   qt6: y=370..490 (вертикальная прямая пунктирная стрелка от ui.bottom к qt6.top!)
    #   cli: y=720..840 (центр 780 -> горизонтальный ball-and-socket IUnlockService к svc на y=780!)
    # И svc: y=140..840! НОЛЬ обводных линий! Перепишем координаты ниже прямо перед отрисовкой!
    img = Image.new("RGB", (W, H), BG_WHITE)
    draw = ImageDraw.Draw(img)
    draw.rectangle([fx, fy, fx + fw, fy + fh], fill=FRAME_BG, outline=BORDER, width=2)
    draw.polygon(tab_pts, fill=GRAY_FILL, outline=BORDER)
    draw.line(tab_pts + [tab_pts[0]], fill=BORDER, width=2)
    draw.text((fx + 18, fy + 10), "cmp  Разблокировка хранилища KeyNest", fill=INK, font=fonts["frame"])

    comps = {
        "ui": (95, 145, 315, 130, "UnlockDialog", "«keynest-gui»", False),
        "qt6": (95, 420, 315, 120, "Qt 6 Widgets", "«external library»", True),
        "cli": (95, 730, 315, 130, "list_entries", "«CLI-утилита»", False),
        "svc": (635, 145, 305, 715, "UnlockService", "«keynest-core»", False),
        "crypto": (1185, 145, 300, 130, "CryptoEngine", "«keynest-core»", False),
        "storage": (1185, 340, 300, 130, "VaultStorage", "«keynest-core»", False),
        "profile": (1185, 535, 300, 130, "ProfileBackoffStore", "«keynest-core»", False),
        "logger": (1185, 730, 300, 130, "AuditLogger", "«keynest-core»", False),
        "sodium": (1655, 145, 295, 130, "libsodium 1.0.20", "«external library»", True),
        "vault_fs": (1655, 340, 295, 130, "Файлы хранилища", ".knv / .key / backup/", True),
        "prof_fs": (1655, 535, 295, 130, "Профиль ОС", "profile_state.ini", True),
        "log_fs": (1655, 730, 295, 130, "Журнал событий", "keynest.log (3×1 МБ)", True),
    }

    for k, (x, y, w, h, title, sub, ext) in comps.items():
        draw_component_box(draw, x, y, w, h, title, sub, fonts, external=ext)

    # UI -> Qt6 (вертикальная зависимость между портами)
    draw_polyline(draw, [(252, 281), (252, 413)], dashed=True)
    draw_open_arrow(draw, (252, 413), (252, 281))
    draw_port(draw, 252, 275)
    draw_port(draw, 252, 420)
    draw_label_pill(draw, 252, 348, "«use»", fonts["dep"])

    # UI -> UnlockService (IUnlockService)
    draw_ball_socket_horizontal(draw, x_provider=635, x_consumer=410, y=210, label="IUnlockService", font=fonts["iface"])
    draw_port(draw, 410, 210)
    draw_port(draw, 635, 210)

    # CLI -> UnlockService (IUnlockService)
    draw_ball_socket_horizontal(draw, x_provider=635, x_consumer=410, y=795, label="IUnlockService", font=fonts["iface"])
    draw_port(draw, 410, 795)
    draw_port(draw, 635, 795)

    # UnlockService -> 4 сервиса ядра (ball-and-socket справа)
    for y_mid, iface_name in [
        (210, "ICryptoProvider"),
        (405, "IVaultRepository"),
        (600, "IProfileStore"),
        (795, "IAuditLogger"),
    ]:
        draw_ball_socket_horizontal(draw, x_provider=1185, x_consumer=940, y=y_mid, label=iface_name, font=fonts["iface"])
        draw_port(draw, 940, y_mid)
        draw_port(draw, 1185, y_mid)

    # 4 сервиса ядра -> внешняя библиотека и файловые ресурсы ОС (пунктирные зависимости между портами)
    for y_mid, dep_label in [
        (210, "«use»"),
        (405, "«read/write»"),
        (600, "«read/write»"),
        (795, "«append»"),
    ]:
        draw_polyline(draw, [(1491, y_mid), (1648, y_mid)], dashed=True)
        draw_open_arrow(draw, (1648, y_mid), (1491, y_mid))
        draw_port(draw, 1485, y_mid)
        draw_port(draw, 1655, y_mid)
        draw_label_pill(draw, 1570, y_mid - 20, dep_label, fonts["dep"])

    # Поясняющая полоса-легенда внизу рамки
    ly = 955
    draw.rectangle([95, ly, 1950, ly + 115], fill=GRAY_FILL, outline=BORDER, width=1)
    draw.text((120, ly + 16), "Условные обозначения (014-component-unlock):", fill=INK, font=fonts["title"])
    draw.text(
        (120, ly + 50),
        "□ — порт компонента;   ○) — соединитель сборки (предоставляемый / требуемый интерфейс);   - - → — зависимость от библиотеки или ресурса ОС.",
        fill=INK,
        font=fonts["sub"],
    )
    draw.text(
        (120, ly + 78),
        "Белые блоки — компоненты подсистемы KeyNest (keynest-core, keynest-gui, CLI); голубые блоки — внешние библиотеки (Qt 6, libsodium) и хранилища ОС.",
        fill=INK_MUTED,
        font=fonts["sub"],
    )

    png_path = IMG_DIR / "Приложение_Б_Диаграмма_компонентов.png"
    pdf_path = ROOT / "Приложение_Б_Диаграмма_компонентов.pdf"
    save_png_and_pdf(img, png_path, pdf_path)

    # Валидный .drawio XML
    db = DrawioBuilder("Диаграмма компонентов — Разблокировка хранилища KeyNest", W, H)
    frame_id = db.add_vertex(
        "cmp Разблокировка хранилища KeyNest",
        fx, fy, fw, fh,
        "shape=umlFrame;whiteSpace=wrap;html=1;width=440;height=40;strokeColor=#1e2228;fillColor=#ffffff;",
    )
    c_ids: dict[str, str] = {}
    for k, (x, y, w, h, title, sub, ext) in comps.items():
        bg_hex = "#dbe8f7" if ext else "#ffffff"
        lbl = f"<b>{title}</b><br/>{sub}"
        st = (
            f"shape=module;jettyWidth=8;jettyHeight=4;html=1;whiteSpace=wrap;align=center;"
            f"fillColor={bg_hex};strokeColor=#1e2228;fontFamily=Segoe UI;fontSize=13;"
        )
        c_ids[k] = db.add_vertex(lbl, x - fx, y - fy, w, h, st, parent=frame_id)

    asm_style = "endArrow=none;html=1;strokeColor=#1e2228;"
    dep_style = "endArrow=open;dashed=1;html=1;strokeColor=#1e2228;"
    db.add_edge(c_ids["ui"], c_ids["svc"], asm_style, "IUnlockService", parent=frame_id)
    db.add_edge(c_ids["cli"], c_ids["svc"], asm_style, "IUnlockService", parent=frame_id)
    db.add_edge(c_ids["ui"], c_ids["qt6"], dep_style, "«use»", parent=frame_id)
    db.add_edge(c_ids["svc"], c_ids["crypto"], asm_style, "ICryptoProvider", parent=frame_id)
    db.add_edge(c_ids["svc"], c_ids["storage"], asm_style, "IVaultRepository", parent=frame_id)
    db.add_edge(c_ids["svc"], c_ids["profile"], asm_style, "IProfileStore", parent=frame_id)
    db.add_edge(c_ids["svc"], c_ids["logger"], asm_style, "IAuditLogger", parent=frame_id)
    db.add_edge(c_ids["crypto"], c_ids["sodium"], dep_style, "«use»", parent=frame_id)
    db.add_edge(c_ids["storage"], c_ids["vault_fs"], dep_style, "«read/write»", parent=frame_id)
    db.add_edge(c_ids["profile"], c_ids["prof_fs"], dep_style, "«read/write»", parent=frame_id)
    db.add_edge(c_ids["logger"], c_ids["log_fs"], dep_style, "«append»", parent=frame_id)

    db.save(ROOT / "Приложение_Б_Диаграмма_компонентов.drawio")


# ---------------------------------------------------------------------------
# 3. Диаграмма развёртывания (Приложение В — 015-deployment-unlock)
# ---------------------------------------------------------------------------
def draw_3d_node_box(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, d: int = 16) -> None:
    """Объёмный куб UML-узла «device» / «executionEnvironment»."""
    # Верхняя грань
    top = [(x, y), (x + d, y - d), (x + w + d, y - d), (x + w, y)]
    # Правая грань
    right = [(x + w, y), (x + w + d, y - d), (x + w + d, y + h - d), (x + w, y + h)]
    draw.polygon(top, fill=GRAY_FILL, outline=BORDER)
    draw.polygon(right, fill=(234, 238, 244), outline=BORDER)
    draw.rectangle([x, y, x + w, y + h], fill=BG_WHITE, outline=BORDER, width=2)
    draw.line(top + [top[0]], fill=BORDER, width=2)
    draw.line(right + [right[0]], fill=BORDER, width=2)


def draw_artifact_box(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    stereo: str,
    name: str,
    fonts: dict,
    fill=ARTIFACT_FILL,
    is_library: bool = False,
) -> None:
    draw.rectangle([x, y, x + w, y + h], fill=fill, outline=BORDER, width=2)
    if is_library:
        draw_library_gear_icon(draw, x + w - 28, y + 8)
    else:
        draw_artifact_icon(draw, x + w - 28, y + 8)
    draw.text((x + 14, y + 8), stereo, fill=INK_MUTED, font=fonts["stereo"])
    draw.text((x + 14, y + 28), name, fill=INK, font=fonts["title"])


def build_deployment_diagram() -> None:
    W, H = 2040, 1280
    img = Image.new("RGB", (W, H), BG_WHITE)
    draw = ImageDraw.Draw(img)

    fonts = {
        "node_st": load_font(16, italic=True),
        "node_title": load_font(19, bold=True),
        "stereo": load_font(14, italic=True),
        "title": load_font(17, bold=True),
        "file": load_font(15),
        "sub": load_font(14),
        "iface": load_font(15, italic=True),
    }

    # Внешний 3D-узел «device»
    nx, ny, nw, nh = 44, 54, W - 108, H - 98
    draw_3d_node_box(draw, nx, ny, nw, nh, d=18)
    draw.text((nx + 24, ny + 14), "«device»", fill=INK_MUTED, font=fonts["node_st"])
    draw.text(
        (nx + 106, ny + 12),
        "Рабочая станция пользователя (Windows 10/11 x64 / Ubuntu 22.04–24.04 x64)",
        fill=INK,
        font=fonts["node_title"],
    )
    draw.line([(nx, ny + 52), (nx + nw, ny + 52)], fill=BORDER, width=2)

    # ===== ВЕРХНЯЯ ЧАСТЬ: два физических контейнера-артефакта =====
    # Левый артефакт: keynest-user-data
    ax1, ay1, aw1, ah1 = 90, 145, 860, 480
    draw_artifact_box(draw, ax1, ay1, aw1, ah1, "«artifact»", "keynest-user-data  (локальные данные и профиль ОС)", fonts, fill=ARTIFACT_FILL)

    # Папка vault внутри keynest-user-data
    fx1, fy1, fw1, fh1 = 120, 220, 390, 375
    draw_artifact_box(draw, fx1, fy1, fw1, fh1, "«folder»", "vault/  (облачная или локальная папка)", fonts, fill=FOLDER_FILL)
    # Файлы внутри vault/
    for idx, (st, fn) in enumerate([
        ("«file»", "personal.knv  (KNV1 + AEAD)"),
        ("«file»", "personal.key  (32 Б, опционально)"),
        ("«folder»", "backup/personal_YYYYMMDD.knv"),
    ]):
        by = fy1 + 78 + idx * 92
        draw_artifact_box(draw, fx1 + 20, by, fw1 - 40, 74, st, fn, fonts, fill=BG_WHITE)

    # Папка profile внутри keynest-user-data
    fx2, fy2, fw2, fh2 = 535, 220, 385, 375
    draw_artifact_box(draw, fx2, fy2, fw2, fh2, "«folder»", "profile/  (%LOCALAPPDATA% / .local)", fonts, fill=FOLDER_FILL)
    for idx, (st, fn) in enumerate([
        ("«file»", "profile_state.ini  (backoff state)"),
        ("«file»", "keynest.log  (ротация 3×1 МБ)"),
        ("«file»", "ui_settings.ini  (тема, окно)"),
    ]):
        by = fy2 + 78 + idx * 92
        draw_artifact_box(draw, fx2 + 20, by, fw2 - 40, 74, st, fn, fonts, fill=BG_WHITE)

    # Правый артефакт: KeyNest-1.0-bundle
    ax2, ay2, aw2, ah2 = 1010, 145, 920, 480
    draw_artifact_box(draw, ax2, ay2, aw2, ah2, "«artifact»", "KeyNest-1.0-bundle  (NSIS / Portable ZIP / AppImage)", fonts, fill=ARTIFACT_FILL)

    # Папка bin/
    bx1, by1, bw1, bh1 = 1040, 220, 415, 375
    draw_artifact_box(draw, bx1, by1, bw1, bh1, "«folder»", "bin/  (исполняемые модули)", fonts, fill=FOLDER_FILL)
    for idx, (st, fn) in enumerate([
        ("«file»", "keynest-gui.exe / keynest-gui"),
        ("«file»", "list_entries.exe / list_entries"),
        ("«file»", "THIRD_PARTY_LICENSES.md"),
    ]):
        by = by1 + 78 + idx * 92
        draw_artifact_box(draw, bx1 + 20, by, bw1 - 40, 74, st, fn, fonts, fill=BG_WHITE)

    # Папка lib/
    bx2, by2, bw2, bh2 = 1480, 220, 420, 375
    draw_artifact_box(draw, bx2, by2, bw2, bh2, "«folder»", "lib/  (библиотеки C++20 / Qt / crypto)", fonts, fill=FOLDER_FILL)
    for idx, (st, fn, is_ext) in enumerate([
        ("«library»", "keynest_core.lib  (static C++20)", False),
        ("«library»", "Qt6Widgets.dll / libQt6Widgets.so", True),
        ("«library»", "libsodium.dll / libsodium.so", True),
    ]):
        by = by2 + 78 + idx * 92
        draw_artifact_box(
            draw, bx2 + 20, by, bw2 - 40, 74, st, fn, fonts,
            fill=BLUE_FILL if is_ext else BG_WHITE, is_library=True,
        )

    # ===== НИЖНЯЯ ЧАСТЬ: 3 манифестируемых компонента =====
    cy = 845
    ch = 155
    comp_boxes = {
        "store": (130, cy, 430, ch, "VaultStorageAndAudit", "«component» (I/O, backoff, log)"),
        "core": (800, cy, 430, ch, "KeyNestCoreEngine", "«component» (UnlockService, Crypto)"),
        "uiapp": (1460, cy, 380, ch, "UnlockUiApp", "«component» (Qt 6 UnlockDialog)"),
    }
    for k, (x, y, w, h, title, sub) in comp_boxes.items():
        draw_component_box(draw, x, y, w, h, title, sub, fonts, external=False)

    # Стрелки «manifest» сверху вниз от физических артефактов к компонентам (0 пересечений!)
    # 1) keynest-user-data -> VaultStorageAndAudit
    p1 = (345, ay1 + ah1)
    p2 = (345, cy)
    draw_polyline(draw, [p1, p2], dashed=True)
    draw_open_arrow(draw, p2, p1)
    draw_label_pill(draw, 345, 735, "«manifest»", fonts["iface"])

    # 2) lib/ (keynest_core + libsodium) -> KeyNestCoreEngine
    # Проводим от низа KeyNest-1.0-bundle (x=1140) вниз и влево к core.top (x=1015)
    pts_m2 = [(1140, ay2 + ah2), (1140, 735), (1015, 735), (1015, cy)]
    draw_polyline(draw, pts_m2, dashed=True)
    draw_open_arrow(draw, pts_m2[-1], pts_m2[-2])
    draw_label_pill(draw, 1005, 704, "«manifest» (keynest_core, libsodium)", fonts["iface"])

    # 3) bin/ + Qt6Widgets -> UnlockUiApp
    p1 = (1650, ay2 + ah2)
    p2 = (1650, cy)
    draw_polyline(draw, [p1, p2], dashed=True)
    draw_open_arrow(draw, p2, p1)
    draw_label_pill(draw, 1650, 735, "«manifest» (keynest-gui, Qt6)", fonts["iface"])

    # Горизонтальные соединители сборки (ball-and-socket) между компонентами
    mid_y = cy + ch / 2
    # VaultStorageAndAudit (provider, x=560) ---( IVaultRepository )--- KeyNestCoreEngine (consumer, x=800)
    draw_ball_socket_horizontal(draw, x_provider=560, x_consumer=800, y=mid_y, label="IVaultRepository / IProfileStore", font=fonts["iface"], label_dy=-28)
    draw_port(draw, 560, mid_y)
    draw_port(draw, 800, mid_y)

    # KeyNestCoreEngine (provider, x=1230) ---( IUnlockService )--- UnlockUiApp (consumer, x=1460)
    draw_ball_socket_horizontal(draw, x_provider=1230, x_consumer=1460, y=mid_y, label="IUnlockService", font=fonts["iface"], label_dy=-28)
    draw_port(draw, 1230, mid_y)
    draw_port(draw, 1460, mid_y)

    # Предоставляемый lollipop-интерфейс справа от UnlockUiApp (IUnlockDialog)
    lx_port = 1840
    draw_port(draw, lx_port, mid_y)
    draw.line([(lx_port + 6, mid_y), (1918, mid_y)], fill=INK, width=2)
    draw.ellipse([1918, mid_y - 9, 1936, mid_y + 9], fill=BG_WHITE, outline=INK, width=2)
    draw_label_pill(draw, 1910, mid_y - 28, "IUnlockDialog", fonts["iface"])

    # Нижняя подпись-легенда
    ly = 1070
    draw.rectangle([90, ly, 1930, ly + 115], fill=GRAY_FILL, outline=BORDER, width=1)
    draw.text((115, ly + 15), "Примечания по развёртыванию (015-deployment-unlock):", fill=INK, font=fonts["title"])
    draw.text(
        (115, ly + 48),
        "1. Пользовательские файлы (.knv, .key, backup/) изолированы от каталога установки — удаление KeyNest не затрагивает хранилище (REQ-INST-001).",
        fill=INK,
        font=fonts["sub"],
    )
    draw.text(
        (115, ly + 76),
        "2. Библиотека Qt 6 Widgets и libsodium поставляются динамически (LGPL v3 / ISC), keynest_core статически скомпонована с keynest-gui и CLI (ADR-0001, ADR-0002).",
        fill=INK_MUTED,
        font=fonts["sub"],
    )

    png_path = IMG_DIR / "Приложение_В_Диаграмма_развертывания.png"
    pdf_path = ROOT / "Приложение_В_Диаграмма_развертывания.pdf"
    save_png_and_pdf(img, png_path, pdf_path)

    # Валидный .drawio XML
    db = DrawioBuilder("Диаграмма развёртывания — Разблокировка хранилища KeyNest", W, H)
    dev_id = db.add_vertex(
        "«device»<br/><b>Рабочая станция пользователя (Windows 10/11 / Ubuntu 22.04+)</b>",
        nx, ny, nw, nh,
        "shape=cube;size=18;direction=south;verticalAlign=top;align=left;html=1;whiteSpace=wrap;fillColor=#ffffff;strokeColor=#1e2228;",
    )
    art1 = db.add_vertex(
        "«artifact»<br/><b>keynest-user-data</b><br/>vault/ (personal.knv, personal.key, backup/)<br/>profile/ (profile_state.ini, keynest.log)",
        ax1 - nx, ay1 - ny, aw1, ah1,
        "shape=note;size=16;verticalAlign=top;align=left;html=1;whiteSpace=wrap;fillColor=#f2f6fc;strokeColor=#1e2228;",
        parent=dev_id,
    )
    art2 = db.add_vertex(
        "«artifact»<br/><b>KeyNest-1.0-bundle</b><br/>bin/ (keynest-gui, list_entries)<br/>lib/ (keynest_core.lib, Qt6Widgets, libsodium)",
        ax2 - nx, ay2 - ny, aw2, ah2,
        "shape=note;size=16;verticalAlign=top;align=left;html=1;whiteSpace=wrap;fillColor=#f2f6fc;strokeColor=#1e2228;",
        parent=dev_id,
    )
    c_store = db.add_vertex(
        "«component»<br/><b>VaultStorageAndAudit</b>",
        130 - nx, cy - ny, 430, ch,
        "shape=module;jettyWidth=8;jettyHeight=4;html=1;whiteSpace=wrap;fillColor=#ffffff;strokeColor=#1e2228;",
        parent=dev_id,
    )
    c_core = db.add_vertex(
        "«component»<br/><b>KeyNestCoreEngine</b>",
        800 - nx, cy - ny, 430, ch,
        "shape=module;jettyWidth=8;jettyHeight=4;html=1;whiteSpace=wrap;fillColor=#ffffff;strokeColor=#1e2228;",
        parent=dev_id,
    )
    c_ui = db.add_vertex(
        "«component»<br/><b>UnlockUiApp</b>",
        1460 - nx, cy - ny, 380, ch,
        "shape=module;jettyWidth=8;jettyHeight=4;html=1;whiteSpace=wrap;fillColor=#ffffff;strokeColor=#1e2228;",
        parent=dev_id,
    )
    man_style = "endArrow=open;dashed=1;edgeStyle=orthogonalEdgeStyle;html=1;strokeColor=#1e2228;"
    asm_style = "endArrow=none;html=1;strokeColor=#1e2228;"
    db.add_edge(art1, c_store, man_style, "«manifest»", parent=dev_id)
    db.add_edge(art2, c_core, man_style, "«manifest»", parent=dev_id)
    db.add_edge(art2, c_ui, man_style, "«manifest»", parent=dev_id)
    db.add_edge(c_store, c_core, asm_style, "IVaultRepository / IProfileStore", parent=dev_id)
    db.add_edge(c_core, c_ui, asm_style, "IUnlockService", parent=dev_id)

    db.save(ROOT / "Приложение_В_Диаграмма_развертывания.drawio")


# ---------------------------------------------------------------------------
# 4. Превью «XML draw.io + визуализация диаграммы классов» (Рис. 2.2 отчёта)
# ---------------------------------------------------------------------------
def build_xml_preview() -> None:
    xml_path = ROOT / "Приложение_А_Диаграмма_классов.drawio"
    cls_png = IMG_DIR / "Приложение_А_Диаграмма_классов.png"

    lines = xml_path.read_text(encoding="utf-8").splitlines()[:38]
    W, H = 1920, 960
    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Левая панель: тёмный редактор XML
    lx, ly, lw, lh = 24, 24, 880, H - 48
    draw.rectangle([lx, ly, lx + lw, ly + lh], fill=(30, 34, 42), outline=(60, 68, 82), width=2)
    draw.rectangle([lx, ly, lx + lw, ly + 42], fill=(40, 44, 54), outline=(60, 68, 82), width=1)
    hdr_font = load_font(16, bold=True)
    code_font = load_font(14, mono=True)
    draw.text((lx + 18, ly + 11), "Приложение_А_Диаграмма_классов.drawio (XML)", fill=(220, 226, 236), font=hdr_font)

    y = ly + 56
    for idx, line in enumerate(lines, start=1):
        shown = line if len(line) <= 78 else line[:75] + "..."
        num_str = f"{idx:2d} "
        draw.text((lx + 14, y), num_str, fill=(108, 118, 134), font=code_font)
        color = (152, 195, 121) if "value=" in shown else (97, 175, 239) if "<mxCell" in shown else (205, 212, 224)
        draw.text((lx + 46, y), shown, fill=color, font=code_font)
        y += 22

    # Правая панель: превью диаграммы классов
    rx, ry, rw, rh = 928, 24, W - 952, H - 48
    draw.rectangle([rx, ry, rx + rw, ry + rh], fill=(250, 251, 253), outline=(180, 188, 198), width=2)
    draw.rectangle([rx, ry, rx + rw, ry + 42], fill=(238, 242, 248), outline=(180, 188, 198), width=1)
    draw.text((rx + 18, ry + 11), "Визуализация в draw.io (013-class-unlock)", fill=INK, font=hdr_font)

    diag = Image.open(cls_png).convert("RGB")
    max_w, max_h = rw - 24, rh - 66
    ratio = min(max_w / diag.width, max_h / diag.height)
    new_sz = (int(diag.width * ratio), int(diag.height * ratio))
    diag_r = diag.resize(new_sz, Image.Resampling.LANCZOS)
    px = rx + (rw - new_sz[0]) // 2
    py = ry + 54 + (rh - 66 - new_sz[1]) // 2
    img.paste(diag_r, (px, py))

    img.save(IMG_DIR / "xml-and-class-preview.png", "PNG", optimize=True)


def main() -> None:
    build_class_diagram()
    build_component_diagram()
    build_deployment_diagram()
    build_xml_preview()
    print("Generated all 3 static UML diagrams (.drawio, .pdf, .png) and xml-and-class-preview.png")


if __name__ == "__main__":
    main()
