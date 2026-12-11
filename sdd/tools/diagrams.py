#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Строит все PNG-изображения SDD из моделей в sdd/models/.

* *.seq — диаграммы последовательности (чистый Pillow);
* *.dot — архитектурные диаграммы (Graphviz dot при наличии в PATH,
  иначе встроенный векторный рендерер на Pillow).

Запуск из корня репозитория:
    python sdd/tools/diagrams.py
"""
import glob
import math
import os
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS = os.path.join(ROOT, "models")
IMAGES = os.path.join(ROOT, "images")

INK = "#1f2933"
MUTED = "#52606d"
BLUE = "#2f6db3"
BLUE_BG = "#dbe8f7"
GREEN = "#2f855a"
GREEN_BG = "#e6f4ea"
AMBER = "#b7791f"
AMBER_BG = "#fff6dd"
RED = "#c0392b"
RED_BG = "#fde8e8"
CARD_BG = "#f5f7fa"
BORDER = "#7b8794"


def font(size, bold=False):
    names = (
        ["DejaVuSans-Bold.ttf", "segoeuib.ttf", "arialbd.ttf"]
        if bold
        else ["DejaVuSans.ttf", "segoeui.ttf", "arial.ttf"]
    )
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


F12, F13, F14 = font(12), font(13), font(14)
F13B, F14B, F16B = font(13, True), font(14, True), font(16, True)


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_arrow_head(d, x0, y0, x1, y1, color=MUTED, size=10):
    ang = math.atan2(y1 - y0, x1 - x0)
    p1 = (x1 - size * math.cos(ang - 0.42), y1 - size * math.sin(ang - 0.42))
    p2 = (x1 - size * math.cos(ang + 0.42), y1 - size * math.sin(ang + 0.42))
    d.polygon([(x1, y1), p1, p2], fill=color)


def draw_dashed_line(d, x0, y0, x1, y1, color=MUTED, width=2, dash=8, gap=5):
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1:
        return
    dx, dy = (x1 - x0) / dist, (y1 - y0) / dist
    pos = 0.0
    while pos < dist:
        e = min(pos + dash, dist)
        d.line([x0 + dx * pos, y0 + dy * pos, x0 + dx * e, y0 + dy * e], fill=color, width=width)
        pos += dash + gap


def draw_arrow(d, x0, y0, x1, y1, label="", color=MUTED, dashed=False, label_dy=-14, label_dx=0):
    if dashed:
        draw_dashed_line(d, x0, y0, x1, y1, color=color, width=2)
    else:
        d.line([x0, y0, x1, y1], fill=color, width=2)
    draw_arrow_head(d, x0, y0, x1, y1, color=color)
    if label:
        mx, my = (x0 + x1) / 2 + label_dx, (y0 + y1) / 2 + label_dy
        bbox = d.textbbox((0, 0), label, font=F12)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.rectangle([mx - tw / 2 - 4, my - th / 2 - 2, mx + tw / 2 + 4, my + th / 2 + 2], fill="white")
        d.text((mx - tw / 2, my - th / 2 - bbox[1]), label, font=F12, fill=INK)


def draw_box(d, x, y, w, h, title, lines=(), bg=CARD_BG, outline=BORDER, title_color=INK,
             text_color=MUTED, radius=10, width=2, dashed=False):
    if dashed:
        d.rounded_rectangle([x, y, x + w, y + h], radius, fill=bg, outline=outline, width=1)
        # overlay subtle dashed inner frame
        d.rounded_rectangle([x + 3, y + 3, x + w - 3, y + h - 3], max(radius - 2, 2), outline=outline, width=1)
    else:
        d.rounded_rectangle([x, y, x + w, y + h], radius, fill=bg, outline=outline, width=width)
    all_lines = [(title, F14B, title_color)] + [(ln, F12, text_color) for ln in lines]
    lh = 19
    total_h = len(all_lines) * lh
    cy = y + (h - total_h) / 2
    for txt, f, col in all_lines:
        tw = d.textlength(txt, font=f)
        d.text((x + (w - tw) / 2, cy), txt, font=f, fill=col)
        cy += lh


def draw_record(d, x, y, w, header_title, fields, header_bg=BLUE_BG, header_outline=BLUE):
    hh = 34
    rh = 20
    h = hh + 10 + len(fields) * rh
    d.rounded_rectangle([x, y, x + w, y + h], 6, fill="white", outline=BORDER, width=2)
    d.rounded_rectangle([x, y, x + w, y + hh], 6, fill=header_bg, outline=header_outline, width=2)
    d.rectangle([x, y + hh - 6, x + w, y + hh], fill=header_bg)
    d.line([x, y + hh, x + w, y + hh], fill=header_outline, width=2)
    tw = d.textlength(header_title, font=F13B)
    d.text((x + (w - tw) / 2, y + 8), header_title, font=F13B, fill=INK)
    fy = y + hh + 6
    for fld in fields:
        d.text((x + 12, fy), fld, font=F12, fill=INK)
        fy += rh
    return h


# ------------------------------------------------------------ диаграммы .seq

def parse_seq(path):
    title, parts, steps = "", [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            if line.startswith("title:"):
                title = line[6:].strip()
            elif line.startswith("participant "):
                pid, label = line[12:].split(":", 1)
                parts.append((pid.strip(), label.strip()))
            elif line.startswith("=="):
                steps.append(("sep", line.strip("= ").strip()))
            else:
                head, text = line.split(":", 1)
                dashed = "-->" in head
                a, b = [x.strip() for x in head.replace("-->", "->").split("->")]
                steps.append(("msg", a, b, text.strip(), dashed))
    return title, parts, steps


def render_seq(path):
    title, parts, steps = parse_seq(path)
    colw, top, row = 245, 112, 54
    width = colw * len(parts) + 40
    height = top + row * (len(steps) + 1) + 32
    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    d.text((20, 14), title, font=F16B, fill=INK)
    x = {pid: 20 + colw * i + colw // 2 for i, (pid, _) in enumerate(parts)}
    for pid, label in parts:
        lines = wrap(d, label, F13B, colw - 28)
        h = 18 * len(lines) + 16
        d.rounded_rectangle([x[pid] - colw // 2 + 10, 48, x[pid] + colw // 2 - 10, 48 + h],
                            6, fill=BLUE_BG, outline=BLUE, width=2)
        for k, ln in enumerate(lines):
            d.text((x[pid] - d.textlength(ln, font=F13B) / 2, 56 + 18 * k), ln, font=F13B, fill=INK)
        for yy in range(48 + h, height - 18, 10):
            d.line([x[pid], yy, x[pid], yy + 5], fill=BORDER, width=1)
    y = top + 20
    for st in steps:
        if st[0] == "sep":
            d.rectangle([16, y - 14, width - 16, y + 14], fill=AMBER_BG, outline="#d0a64a")
            d.text((26, y - 9), "[" + st[1] + "]", font=F13, fill="#6b4e00")
        else:
            _, a, b, text, dashed = st
            xa, xb = x[a], x[b]
            if a == b:
                d.line([xa, y - 6, xa + 42, y - 6, xa + 42, y + 10, xa + 6, y + 10], fill=INK, width=2)
                draw_arrow_head(d, xa + 42, y + 10, xa + 4, y + 10, color=INK, size=9)
                d.text((xa + 48, y - 6), text, font=F13, fill=INK)
            else:
                if dashed:
                    draw_dashed_line(d, xa, y + 8, xb, y + 8, color=INK, width=2, dash=7, gap=4)
                else:
                    d.line([xa, y + 8, xb, y + 8], fill=INK, width=2)
                draw_arrow_head(d, xa, y + 8, xb, y + 8, color=INK, size=10)
                tx = min(xa, xb) + 8
                maxw = max(abs(xb - xa) - 16, colw - 20)
                lines = wrap(d, text, F13, maxw)
                for k, ln in enumerate(lines[::-1]):
                    d.text((tx, y - 11 - 16 * k), ln, font=F13, fill=INK)
        y += row
    out = os.path.join(IMAGES, os.path.splitext(os.path.basename(path))[0] + ".png")
    img.save(out)
    return out


# ------------------------------------------------------------ встроенные SDD диаграммы (Pillow)

def render_context_png(out):
    W, H = 1280, 560
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((24, 16), "Контекстная диаграмма KeyNest 1.0 (001-context)", font=F16B, fill=INK)

    # Left column: User, OS, Browser, HIBP
    draw_box(d, 30, 70, 260, 88, "Владелец хранилища", ["[человек]", "управляет паролями и 2FA"], bg=BLUE_BG, outline=BLUE)
    draw_box(d, 30, 195, 260, 92, "ОС Windows / Linux", ["буфер обмена, сон/блок,", "печать PDF (Emergency Kit)"], bg=CARD_BG, outline=BORDER)
    draw_box(d, 30, 325, 260, 82, "Веб-браузер", ["открытие http/https URL,", "экспорт CSV для импорта"], bg=CARD_BG, outline=BORDER)
    draw_box(d, 30, 440, 260, 88, "Have I Been Pwned API", ["[внешняя система]", "Pwned Passwords API v3"], bg=CARD_BG, outline=BORDER, dashed=True)

    # Center: KeyNest 1.0
    draw_box(d, 460, 200, 330, 145, "KeyNest 1.0",
             ["[настольное приложение]", "C++20, Qt 6 Widgets, libsodium",
              "хранилище, генератор, аудит,", "TOTP, Keyfile, Emergency Kit"],
             bg=BLUE, outline="#1d4d85", title_color="white", text_color="#e6effa", width=3)

    # Right column: Vault, Cloud, Keyfile, Backups
    draw_box(d, 960, 65, 290, 90, "Файл хранилища *.knv", ["[локальный файл, KNV1]", "XChaCha20-Poly1305 + Argon2id"], bg=GREEN_BG, outline=GREEN)
    draw_box(d, 960, 195, 290, 85, "Облачная папка", ["[необязательно]", "OneDrive / Google Drive / Я.Диск"], bg=CARD_BG, outline=BORDER, dashed=True)
    draw_box(d, 960, 315, 290, 90, "Ключевой файл *.key", ["[необязательно, второй фактор]", "хранится локально (BLAKE2b-256)"], bg=AMBER_BG, outline=AMBER)
    draw_box(d, 960, 440, 290, 88, "Резервные копии", ["backup/имя_ГГГГММДД.knv", "авторотация 1–50 копий"], bg=CARD_BG, outline=BORDER)

    draw_arrow(d, 290, 114, 460, 240, "мастер-пароль, работа", label_dy=-16)
    draw_arrow(d, 460, 262, 290, 241, "буфер, сон, PDF", label_dy=-14)
    draw_arrow(d, 460, 295, 290, 366, "открытие URL", label_dy=-12)
    draw_arrow(d, 460, 325, 290, 484, "HTTPS: 5 симв. SHA-1", label_dy=-14)

    draw_arrow(d, 790, 235, 960, 110, "атомарная запись", label_dy=-16)
    draw_arrow(d, 1105, 155, 1105, 195, "облачный клиент", dashed=True, label_dx=68, label_dy=0)
    draw_arrow(d, 790, 285, 960, 360, "чтение BLAKE2b", label_dy=-14)
    draw_arrow(d, 790, 320, 960, 484, "копия при сохранении", label_dy=-14)

    img.save(out)


def render_components_png(out):
    W, H = 1280, 690
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((24, 16), "Диаграмма компонентов KeyNest 1.0 (002-composition)", font=F16B, fill=INK)

    # GUI cluster
    d.rounded_rectangle([30, 56, 1250, 220], 12, fill="#f8fbff", outline=BLUE, width=2)
    d.text((46, 66), "keynest-gui (Qt 6 Widgets + PrintSupport + Network)", font=F14B, fill=BLUE)
    draw_box(d, 55, 102, 310, 96, "Окна и диалоги Qt", ["Unlock, Main, Entry, Generator,", "Audit, Settings, EmergencyKit"], bg="white", outline=BLUE)
    draw_box(d, 415, 102, 270, 96, "AppController", ["управление сессией, WorkerThread,", "таймеры бездействия и TOTP"], bg=BLUE_BG, outline=BLUE)
    draw_box(d, 735, 102, 230, 96, "HibpClient", ["QNetworkAccessManager", "HTTPS /range/{prefix5}"], bg="white", outline=BLUE)
    draw_box(d, 1005, 102, 220, 96, "EmergencyKitExporter", ["QPrinter + QTextDocument", "одностраничный PDF A4"], bg="white", outline=BLUE)

    # Platform cluster
    d.rounded_rectangle([30, 250, 620, 380], 12, fill="#f4fbf7", outline=GREEN, width=2)
    d.text((46, 260), "keynest-platform (изолированный слой ОС)", font=F14B, fill=GREEN)
    draw_box(d, 55, 294, 255, 70, "ISecureClipboard", ["Win32 Win+V / Linux KDE"], bg=GREEN_BG, outline=GREEN)
    draw_box(d, 340, 294, 255, 70, "ISessionWatcher", ["Win32 WTS / Linux D-Bus"], bg=GREEN_BG, outline=GREEN)

    # CLI example
    draw_box(d, 870, 275, 360, 85, "examples/list-entries (CLI)", ["консольная утилита поверх ядра", "(REQ-REUSE-001, без Qt)"], bg=CARD_BG, outline=BORDER, dashed=True)

    # Core cluster
    d.rounded_rectangle([30, 415, 1250, 665], 12, fill="#f8fafc", outline=BORDER, width=2)
    d.text((46, 425), "keynest-core (статическая библиотека C++20, без зависимости от Qt Widgets — GoogleTest ≥ 70 %)", font=F14B, fill=INK)

    draw_box(d, 55, 462, 275, 84, "vault", ["VaultHeader (KNV1), VaultStorage,", "атомарная запись, BackupManager"], bg="white", outline=BORDER)
    draw_box(d, 360, 462, 275, 84, "model", ["Vault, Entry, Folder, Trash,", "SearchIndex, PasswordHistory"], bg="white", outline=BORDER)
    draw_box(d, 665, 462, 275, 84, "generator", ["PasswordGenerator, EFF Wordlist,", "StrengthEvaluator (top-10k)"], bg="white", outline=BORDER)
    draw_box(d, 970, 462, 255, 84, "audit", ["SecurityAuditor, HibpMatcher,", "Domain2FaCatalog (200 доменов)"], bg="white", outline=BORDER)

    draw_box(d, 55, 568, 360, 78, "crypto (libsodium)", ["SecureBuffer (mlock), Argon2id, BLAKE2b,", "XChaCha20-Poly1305, randombytes_uniform"], bg=AMBER_BG, outline=AMBER)
    draw_box(d, 455, 568, 250, 78, "totp", ["Base32, OtpAuthParser,", "TotpCalculator (RFC 6238)"], bg="white", outline=BORDER)
    draw_box(d, 740, 568, 245, 78, "transfer", ["BrowserCsvImporter,", "VaultExporter (.knv / CSV)"], bg="white", outline=BORDER)
    draw_box(d, 1020, 568, 205, 78, "logging", ["RotatingFileLogger", "(3×1 МБ, без секретов)"], bg="white", outline=BORDER)

    # Arrows
    draw_arrow(d, 365, 150, 415, 150)
    draw_arrow(d, 685, 150, 735, 150)
    # Orthogonal route above HibpClient to EmergencyKitExporter
    d.line([650, 102, 650, 86, 1115, 86, 1115, 102], fill=MUTED, width=2)
    draw_arrow_head(d, 1115, 86, 1115, 102, color=MUTED)
    draw_arrow(d, 480, 198, 220, 294)
    draw_arrow(d, 520, 198, 465, 294)
    # Orthogonal route through gap between platform and CLI into keynest-core
    d.line([655, 198, 655, 415], fill=MUTED, width=2)
    draw_arrow_head(d, 655, 395, 655, 415, color=MUTED)
    lbl = "C++ API ядра"
    tw = d.textlength(lbl, font=F12)
    d.rectangle([655 + 6, 304, 655 + 14 + tw, 324], fill="white")
    d.text((655 + 10, 307), lbl, font=F12, fill=INK)
    # CLI to core
    d.line([1050, 360, 1050, 415], fill=MUTED, width=2)
    draw_arrow_head(d, 1050, 395, 1050, 415, color=MUTED)
    lbl2 = "линковка с keynest-core"
    tw2 = d.textlength(lbl2, font=F12)
    d.rectangle([1050 - tw2 - 14, 376, 1050 - 6, 396], fill="white")
    d.text((1050 - tw2 - 10, 379), lbl2, font=F12, fill=INK)
    draw_arrow(d, 190, 546, 190, 568)
    draw_arrow(d, 330, 504, 360, 504)
    draw_arrow(d, 970, 504, 940, 504)

    img.save(out)


def render_data_model_png(out):
    W, H = 1280, 540
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((24, 16), "Структура файла .knv (KNV1) и логическая модель данных (004-information)", font=F16B, fill=INK)

    draw_record(d, 30, 70, 265, "VaultHeader (KNV1 — AAD)", [
        "magic: char[4] = \"KNV1\"",
        "format_version: uint16 = 1",
        "flags: uint16 (bit0=KEYFILE)",
        "argon2_mem_kib: uint32",
        "argon2_ops: uint32",
        "salt: byte[16]",
        "nonce: byte[24]",
    ], header_bg=BLUE_BG, header_outline=BLUE)

    draw_record(d, 30, 295, 265, "AppProfileState (профиль ОС)", [
        "recent_paths: string[0..5]",
        "failed_attempts: int (SEC-006)",
        "locked_until: ISO-8601?",
        "window_geometry: bytes",
        "(без паролей и ключей)",
    ], header_bg=CARD_BG, header_outline=BORDER)

    draw_record(d, 370, 70, 255, "Vault (JSON UTF-8, AEAD)", [
        "schema_version: int",
        "created_at: ISO-8601",
        "keyfile_sha256: string?",
        "last_hibp_check_at: ISO-8601?",
        "audit_state: enum (4 сост.)",
        "settings: VaultSettings",
    ], header_bg=GREEN_BG, header_outline=GREEN)

    draw_record(d, 370, 275, 255, "VaultSettings", [
        "autolock_min: 1..30",
        "lock_on_os_sleep: bool",
        "clipboard_sec: 10..120",
        "hibp_enabled: bool",
        "backup_enabled: bool",
        "backup_keep: 1..50",
        "generator_prefs: object",
    ], header_bg=CARD_BG, header_outline=BORDER)

    draw_record(d, 690, 70, 220, "Folder", [
        "id: UUID (PK)",
        "name: string",
        "sort_order: int",
    ], header_bg=CARD_BG, header_outline=BORDER)

    draw_record(d, 690, 200, 260, "Entry", [
        "id: UUID (PK)",
        "kind: LOGIN | NOTE",
        "title: string (обяз.)",
        "username, password, url",
        "totp_uri, notes: string",
        "folder_id: UUID? (FK)",
        "tags: string[], favorite: bool",
        "created_at, password_changed_at",
        "trashed_at: ISO-8601?",
        "ignored_warnings: string[]",
    ], header_bg=AMBER_BG, header_outline=AMBER)

    draw_record(d, 1020, 260, 230, "PasswordHistoryItem", [
        "password: string",
        "changed_at: ISO-8601",
        "(макс. 10 на запись)",
    ], header_bg=CARD_BG, header_outline=BORDER)

    draw_arrow(d, 295, 130, 370, 130, "AEAD", label_dy=-14)
    draw_arrow(d, 497, 234, 497, 275, "1 : 1", label_dx=26, label_dy=0)
    draw_arrow(d, 625, 115, 690, 115, "1 : 0..*", label_dy=-14)
    draw_arrow(d, 625, 165, 690, 270, "1 : 0..*", label_dx=-16, label_dy=-12)
    draw_arrow(d, 800, 174, 800, 200, "0..1", label_dx=26, label_dy=0)
    draw_arrow(d, 950, 310, 1020, 310, "1 : 0..10", label_dy=-14)

    img.save(out)


def render_states_png(out):
    W, H = 1280, 470
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((24, 16), "Диаграмма состояний сессии хранилища KeyNest (008-state)", font=F16B, fill=INK)

    # Start circle
    d.ellipse([28, 175, 52, 199], fill=INK)

    draw_box(d, 90, 145, 210, 86, "Locked", ["ключ и данные затёрты", "окно UnlockDialog"], bg=BLUE_BG, outline=BLUE)
    draw_box(d, 390, 145, 220, 86, "Unlocking", ["фоновый Argon2id", "+ BLAKE2b (keyfile)"], bg=CARD_BG, outline=BORDER)
    draw_box(d, 390, 330, 220, 84, "BackoffDelay", ["задержка 2..30 с", "после ≥ 3 ошибок"], bg=RED_BG, outline=RED)
    draw_box(d, 695, 330, 240, 84, "CorruptedPrompt", ["ошибка тега Poly1305", "предложить backup"], bg=AMBER_BG, outline=AMBER)
    draw_box(d, 710, 145, 225, 86, "UnlockedClean", ["MainWindow открыт", "IdleLockTimer активен"], bg=GREEN_BG, outline=GREEN)
    draw_box(d, 1020, 145, 225, 86, "UnlockedDirty", ["есть подтверждённые", "изменения"], bg=CARD_BG, outline=BORDER)
    draw_box(d, 1020, 330, 225, 84, "Saving", ["резервная копия +", "атомарная запись .tmp"], bg=BLUE_BG, outline=BLUE)

    draw_arrow(d, 52, 187, 90, 187)
    draw_arrow(d, 300, 187, 390, 187, "пароль (+ .key)", label_dy=-14)
    draw_arrow(d, 610, 187, 710, 187, "AEAD OK", label_dy=-14)
    draw_arrow(d, 500, 231, 500, 330, "ошибка ≥ 3", label_dx=46, label_dy=0)
    draw_arrow(d, 390, 372, 195, 231, "таймер истёк", label_dx=-36, label_dy=12)
    draw_arrow(d, 560, 231, 750, 330, "файл повреждён", label_dx=35, label_dy=-12)
    draw_arrow(d, 695, 355, 580, 231, "открыть копию", dashed=True, label_dx=-52, label_dy=18)
    draw_arrow(d, 935, 187, 1020, 187, "сохранить", label_dy=-14)
    draw_arrow(d, 1132, 231, 1132, 330, "автосохр. ≤ 1 с", label_dx=58, label_dy=0)
    draw_arrow(d, 1020, 360, 850, 231, "ReplaceFileW OK", label_dx=-16, label_dy=16)

    # Lock arc on top
    d.line([822, 145, 822, 78, 195, 78, 195, 145], fill=MUTED, width=2)
    draw_arrow_head(d, 195, 78, 195, 145, color=MUTED)
    lbl = "Ctrl+L / таймер бездействия / сон или блокировка ОС (затереть память и буфер)"
    tw = d.textlength(lbl, font=F12)
    d.rectangle([508 - tw / 2 - 6, 66, 508 + tw / 2 + 6, 88], fill="white")
    d.text((508 - tw / 2, 70), lbl, font=F12, fill=INK)

    img.save(out)


def render_deployment_png(out):
    W, H = 1280, 440
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((24, 16), "Схема сборки, поставки и локального размещения KeyNest (011-deployment)", font=F16B, fill=INK)

    # GitHub CI/CD cluster
    d.rounded_rectangle([30, 62, 360, 405], 12, fill="#f8fafc", outline=BORDER, width=2)
    d.text((46, 74), "GitHub (CI/CD и релизы)", font=F14B, fill=INK)
    draw_box(d, 52, 115, 286, 105, "GitHub Actions", ["CMake + vcpkg + GoogleTest", "Windows MSVC 2022", "Ubuntu 22.04 GCC 12"], bg="white", outline=BORDER)
    draw_box(d, 52, 265, 286, 112, "GitHub Releases", ["KeyNest-Setup.exe (NSIS)", "KeyNest-Portable.zip", "KeyNest.AppImage + SHA256SUMS"], bg=BLUE_BG, outline=BLUE)
    draw_arrow(d, 195, 220, 195, 265, "артефакты", label_dx=44, label_dy=0)

    # User PC cluster
    d.rounded_rectangle([430, 62, 960, 405], 12, fill="#f8fbff", outline=BLUE, width=2)
    d.text((446, 74), "ПК пользователя (Windows 10/11 x64 или Ubuntu 22.04/24.04 x64)", font=F14B, fill=BLUE)
    draw_box(d, 460, 120, 470, 96, "KeyNest (keynest-gui)", ["+ Qt 6 Widgets/PrintSupport (LGPL v3 динамически)", "+ libsodium (ISC), встроенный словарь EFF и 2FA-домены"], bg=GREEN_BG, outline=GREEN)
    draw_box(d, 460, 270, 220, 105, "Профиль ОС", ["settings.ini (окно, пути)", "журнал событий (3×1 МБ)", "без паролей и ключей"], bg="white", outline=BORDER)
    draw_box(d, 705, 270, 225, 105, "Файлы пользователя", ["хранилище *.knv", "backup/*.knv, *.key", "EmergencyKit.pdf"], bg=AMBER_BG, outline=AMBER)
    draw_arrow(d, 570, 216, 570, 270)
    draw_arrow(d, 815, 216, 815, 270)

    # HIBP external
    draw_box(d, 1025, 125, 225, 100, "api.pwnedpasswords.com", ["HTTPS (TLS 1.2+)", "только 5 символов SHA-1", "(опционально)"], bg=CARD_BG, outline=BORDER, dashed=True)

    draw_arrow(d, 338, 320, 460, 175, "установка", label_dy=-14)
    draw_arrow(d, 930, 170, 1025, 170, "HIBP", dashed=True, label_dy=-14)

    img.save(out)


BUILTIN_DOT = {
    "context.dot": render_context_png,
    "components.dot": render_components_png,
    "data-model.dot": render_data_model_png,
    "vault-states.dot": render_states_png,
    "deployment.dot": render_deployment_png,
}


def render_dot(path):
    name = os.path.basename(path)
    out = os.path.join(IMAGES, os.path.splitext(name)[0] + ".png")
    if shutil.which("dot"):
        subprocess.run(["dot", "-Tpng", "-Gdpi=150", path, "-o", out], check=True)
    elif name in BUILTIN_DOT:
        BUILTIN_DOT[name](out)
    else:
        raise FileNotFoundError(f"Graphviz (dot) не найден для {name}")
    return out


def main():
    os.makedirs(IMAGES, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(MODELS, "*.dot"))):
        print("создан", os.path.relpath(render_dot(p), os.path.dirname(ROOT)))
    for p in sorted(glob.glob(os.path.join(MODELS, "*.seq"))):
        print("создан", os.path.relpath(render_seq(p), os.path.dirname(ROOT)))


if __name__ == "__main__":
    main()
