#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор UML-диаграмм KeyNest в едином чёрно-белом стиле ГОСТ.

Создаёт для каждой из четырёх диаграмм:
  * файл модели draw.io XML (`uml/Диаграмма *.drawio`);
  * растровое изображение PNG (`uml/images/*.png`);
  * документ PDF (`uml/Диаграмма *.pdf`);
  * превью XML + диаграмма для отчёта (`uml/images/xml-and-diagram-preview.png`).

Запуск из корня репозитория:
    python uml/tools/uml.py
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

UML_DIR = Path(__file__).resolve().parent.parent
IMG_DIR = UML_DIR / "images"

BLK = "#000000"
WHT = "#ffffff"
GRY = "#555555"


def font(size, italic=False, bold=False, mono=False):
    if mono:
        cands = ["consola.ttf", "cour.ttf", "DejaVuSansMono.ttf"]
    elif italic and bold:
        cands = ["segoeuii.ttf", "arialbi.ttf", "DejaVuSans-Oblique.ttf"]
    elif italic:
        cands = ["segoeuii.ttf", "ariali.ttf", "DejaVuSans-Oblique.ttf"]
    elif bold:
        cands = ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
    else:
        cands = ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]
    for n in cands:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


F12I = font(12, italic=True)
F13I = font(13, italic=True)
F14I = font(14, italic=True)
F15I = font(15, italic=True)
F16I = font(16, italic=True)
F14B = font(14, bold=True)
FMONO = font(12, mono=True)


def center_multiline(d, cx, cy, lines, f, fill=BLK, lh=18):
    total_h = len(lines) * lh
    y = cy - total_h / 2
    for ln in lines:
        bbox = d.textbbox((0, 0), ln, font=f)
        tw = bbox[2] - bbox[0]
        d.text((cx - tw / 2, y), ln, font=f, fill=fill)
        y += lh


def draw_dashed(d, x0, y0, x1, y1, dash=9, gap=6, width=1.6):
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1:
        return
    dx, dy = (x1 - x0) / dist, (y1 - y0) / dist
    pos = 0.0
    while pos < dist:
        e = min(pos + dash, dist)
        d.line([x0 + dx * pos, y0 + dy * pos, x0 + dx * e, y0 + dy * e], fill=BLK, width=int(round(width)))
        pos += dash + gap


def draw_open_arrow(d, x0, y0, x1, y1, size=11):
    ang = math.atan2(y1 - y0, x1 - x0)
    p1 = (x1 - size * math.cos(ang - 0.38), y1 - size * math.sin(ang - 0.38))
    p2 = (x1 - size * math.cos(ang + 0.38), y1 - size * math.sin(ang + 0.38))
    d.line([p1[0], p1[1], x1, y1, p2[0], p2[1]], fill=BLK, width=2)


def draw_filled_arrow(d, x0, y0, x1, y1, size=11):
    ang = math.atan2(y1 - y0, x1 - x0)
    p1 = (x1 - size * math.cos(ang - 0.36), y1 - size * math.sin(ang - 0.36))
    p2 = (x1 - size * math.cos(ang + 0.36), y1 - size * math.sin(ang + 0.36))
    d.polygon([(x1, y1), p1, p2], fill=BLK)


def draw_label_pill(d, cx, cy, txt, f=F12I):
    bbox = d.textbbox((0, 0), txt, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.rectangle([cx - tw / 2 - 4, cy - th / 2 - 2, cx + tw / 2 + 4, cy + th / 2 + 2], fill=WHT)
    d.text((cx - tw / 2, cy - th / 2 - bbox[1]), txt, font=f, fill=BLK)


def draw_actor(d, cx, cy, label_lines):
    # Stick figure in ГОСТ style
    r = 11
    d.ellipse([cx - r, cy - 38, cx + r, cy - 38 + 2 * r], outline=BLK, width=2, fill=WHT)
    d.line([cx, cy - 16, cx, cy + 12], fill=BLK, width=2)
    d.line([cx - 18, cy - 6, cx + 18, cy - 6], fill=BLK, width=2)
    d.line([cx, cy + 12, cx - 14, cy + 32], fill=BLK, width=2)
    d.line([cx, cy + 12, cx + 14, cy + 32], fill=BLK, width=2)
    center_multiline(d, cx, cy + 46 + (len(label_lines) - 1) * 7, label_lines, F13I, lh=16)


def draw_connector(d, cx, cy, letter, r=18):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BLK, width=2, fill=WHT)
    center_multiline(d, cx, cy - 1, [letter], F14I)


def save_png_pdf(img, png_path, pdf_path):
    img.save(png_path, "PNG")
    img.convert("RGB").save(pdf_path, "PDF", resolution=150.0)


def write_drawio(path, diag_id, diag_name, page_w, page_h, cells):
    """Записывает валидный XML-файл draw.io (mxfile)."""
    lines = [
        '<mxfile host="Electron" agent="draw.io">',
        f'  <diagram name="{escape(diag_name)}" id="{escape(diag_id)}">',
        f'    <mxGraphModel dx="{page_w}" dy="{page_h}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{page_w}" pageHeight="{page_h}">',
        '      <root>',
        '        <mxCell id="0" />',
        '        <mxCell id="1" parent="0" />',
    ]
    for cell in cells:
        cid = escape(cell["id"])
        val = escape(cell.get("value", ""))
        style = escape(cell.get("style", ""))
        parent = escape(cell.get("parent", "1"))
        if cell.get("edge"):
            src = escape(cell["source"])
            tgt = escape(cell["target"])
            lines.append(
                f'        <mxCell id="{cid}" value="{val}" style="{style}" edge="1" parent="{parent}" source="{src}" target="{tgt}">'
            )
            lines.append('          <mxGeometry relative="1" as="geometry" />')
            lines.append('        </mxCell>')
        else:
            x, y, w, h = cell["x"], cell["y"], cell["w"], cell["h"]
            lines.append(
                f'        <mxCell id="{cid}" value="{val}" style="{style}" vertex="1" parent="{parent}">'
            )
            lines.append(f'          <mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" />')
            lines.append('        </mxCell>')
    lines.extend([
        '      </root>',
        '    </mxGraphModel>',
        '  </diagram>',
        '</mxfile>',
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ============================================================ 1. USE CASES

def build_use_cases():
    W, H = 1620, 1080
    img = Image.new("RGB", (W, H), WHT)
    d = ImageDraw.Draw(img)

    # System boundary
    bx0, by0, bx1, by1 = 290, 36, 1400, 1044
    d.rounded_rectangle([bx0, by0, bx1, by1], 24, outline=BLK, width=2, fill=WHT)
    center_multiline(d, (bx0 + bx1) / 2, by0 + 24, ["Настольный менеджер паролей KeyNest"], F16I)

    actors = [
        ("act_user", "Пользователь", ["Пользователь", "(владелец)"], 125, 340, "left"),
        ("act_os", "Операционная система", ["Операционная", "система"], 125, 650, "left"),
        ("act_timer", "Системный таймер", ["Системный", "таймер"], 125, 860, "left"),
        ("act_hibp", "Have I Been Pwned API", ["Have I Been", "Pwned API"], 1515, 955, "right"),
    ]
    actor_pos = {}
    for aid, _, lbl, x, y, side in actors:
        draw_actor(d, x, y, lbl)
        actor_pos[aid] = (x + 24 if side == "left" else x - 24, y, side)

    left_ucs = [
        ("uc01", "Создание хранилища"),
        ("uc02", "Разблокировка хранилища"),
        ("uc03", "Блокировка хранилища"),
        ("uc04", "Ведение записей, папок и корзины"),
        ("uc05", "Поиск и копирование секретов"),
        ("uc06", "Генерация паролей и оценка стойкости"),
        ("uc07", "Проведение аудита безопасности"),
        ("uc08", "Просмотр кодов 2FA (TOTP)"),
        ("uc09", "Импорт и экспорт данных"),
        ("uc10", "Настройка параметров и смена пароля"),
        ("uc11", "Формирование карточки Emergency Kit"),
    ]
    right_ucs = [
        ("uc12", "Проверка ключа и целостности KNV1", 150),
        ("uc13", "Подключение ключевого файла", 270),
        ("uc14", "Задержка при неудачных попытках", 390),
        ("uc15", "Восстановление из резервной копии", 510),
        ("uc16", "Атомарное сохранение и резервная копия", 660),
        ("uc17", "Запись события в журнал", 805),
        ("uc18", "k-анонимная проверка утечек HIBP", 955),
    ]

    uc_pos = {}
    ow, oh = 350, 62
    lx = 525
    for idx, (uid, title) in enumerate(left_ucs):
        cy = 108 + idx * 86
        d.ellipse([lx - ow / 2, cy - oh / 2, lx + ow / 2, cy + oh / 2], outline=BLK, width=2, fill=WHT)
        center_multiline(d, lx, cy - 2, [title], F13I)
        uc_pos[uid] = (lx, cy, ow / 2, oh / 2)

    rx = 1175
    row_w, row_h = 365, 62
    for uid, title, cy in right_ucs:
        d.ellipse([rx - row_w / 2, cy - row_h / 2, rx + row_w / 2, cy + row_h / 2], outline=BLK, width=2, fill=WHT)
        center_multiline(d, rx, cy - 2, [title], F13I)
        uc_pos[uid] = (rx, cy, row_w / 2, row_h / 2)

    # Actor -> UC associations
    assoc = [
        ("act_user", ["uc01", "uc02", "uc03", "uc04", "uc05", "uc06", "uc07", "uc08", "uc09", "uc10", "uc11"]),
        ("act_os", ["uc03", "uc05", "uc11"]),
        ("act_timer", ["uc03", "uc07", "uc08"]),
        ("act_hibp", ["uc18"]),
    ]
    for aid, targets in assoc:
        ax, ay, side = actor_pos[aid]
        for uid in targets:
            ux, uy, uw, _ = uc_pos[uid]
            tx = ux - uw if side == "left" else ux + uw
            d.line([ax, ay, tx, uy], fill=BLK, width=1)

    # Include / Extend relations (with clean non-overlapping label positions)
    rels = [
        ("uc02", "uc12", "«include»", 0.48, -14),
        ("uc13", "uc01", "«extend»", 0.30, -12),
        ("uc13", "uc02", "«extend»", 0.56, -12),
        ("uc14", "uc02", "«extend»", 0.36, -12),
        ("uc15", "uc02", "«extend»", 0.28, -12),
        ("uc01", "uc16", "«include»", 0.72, -12),
        ("uc04", "uc16", "«include»", 0.44, -12),
        ("uc10", "uc16", "«include»", 0.30, -14),
        ("uc02", "uc17", "«include»", 0.78, -12),
        ("uc03", "uc17", "«include»", 0.64, -12),
        ("uc09", "uc17", "«include»", 0.24, -14),
        ("uc18", "uc07", "«extend»", 0.72, -14),
    ]
    for src, tgt, lbl, tpos, ldy in rels:
        sx, sy, sw, _ = uc_pos[src]
        tx, ty, tw, _ = uc_pos[tgt]
        x0 = sx + sw if sx < tx else sx - sw
        x1 = tx - tw if sx < tx else tx + tw
        draw_dashed(d, x0, sy, x1, ty)
        draw_open_arrow(d, x0, sy, x1, ty)
        mx = x0 + (x1 - x0) * tpos
        my = sy + (ty - sy) * tpos + ldy
        draw_label_pill(d, mx, my, lbl, F12I)

    save_png_pdf(img, IMG_DIR / "use-cases.png", UML_DIR / "Диаграмма прецедентов.pdf")

    # Build valid draw.io XML
    cells = [
        {
            "id": "sys",
            "value": "Настольный менеджер паролей KeyNest",
            "style": "rounded=1;arcSize=3;whiteSpace=wrap;html=1;verticalAlign=top;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;fontSize=14;",
            "x": bx0, "y": by0, "w": bx1 - bx0, "h": by1 - by0,
        }
    ]
    for aid, name, _, x, y, _ in actors:
        cells.append({
            "id": aid,
            "value": name,
            "style": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;",
            "x": x - 18, "y": y - 38, "w": 36, "h": 72,
        })
    for uid, title in left_ucs:
        ux, uy, uw, uh = uc_pos[uid]
        cells.append({
            "id": uid,
            "value": title,
            "style": "ellipse;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;fontSize=12;",
            "x": int(ux - uw), "y": int(uy - uh), "w": int(uw * 2), "h": int(uh * 2),
        })
    for uid, title, _ in right_ucs:
        ux, uy, uw, uh = uc_pos[uid]
        cells.append({
            "id": uid,
            "value": title,
            "style": "ellipse;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;fontSize=12;",
            "x": int(ux - uw), "y": int(uy - uh), "w": int(uw * 2), "h": int(uh * 2),
        })
    eid = 1
    for aid, targets in assoc:
        for uid in targets:
            cells.append({
                "id": f"e{eid}", "edge": True, "source": aid, "target": uid,
                "style": "endArrow=none;html=1;strokeColor=#000000;",
            })
            eid += 1
    for src, tgt, lbl, _, _ in rels:
        cells.append({
            "id": f"e{eid}", "edge": True, "source": src, "target": tgt, "value": lbl,
            "style": "endArrow=open;endSize=10;dashed=1;html=1;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;",
        })
        eid += 1
    write_drawio(UML_DIR / "Диаграмма прецедентов.drawio", "uc-keynest-1", "Диаграмма прецедентов", W, H, cells)


# ============================================================ 2. ACTIVITY (ГОСТ 19.701-90)

def draw_terminal(d, cx, cy, w, h, text):
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], h / 2, outline=BLK, width=2, fill=WHT)
    center_multiline(d, cx, cy - 1, [text], F13I)


def draw_rect_act(d, cx, cy, w, h, lines):
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], outline=BLK, width=2, fill=WHT)
    center_multiline(d, cx, cy - 1, lines, F12I, lh=16)


def draw_diamond(d, cx, cy, w, h, lines):
    pts = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
    d.polygon(pts, outline=BLK, fill=WHT)
    d.line(pts + [pts[0]], fill=BLK, width=2)
    center_multiline(d, cx, cy - 1, lines, F12I, lh=15)


def v_arrow(d, x, y0, y1, lbl=None):
    d.line([x, y0, x, y1], fill=BLK, width=2)
    draw_filled_arrow(d, x, y0, x, y1, size=9)
    if lbl:
        draw_label_pill(d, x, (y0 + y1) / 2, lbl, F12I)


def h_arrow(d, x0, x1, y, lbl=None):
    d.line([x0, y, x1, y], fill=BLK, width=2)
    draw_filled_arrow(d, x0, y, x1, y, size=9)
    if lbl:
        draw_label_pill(d, (x0 + x1) / 2, y, lbl, F12I)


def build_activity():
    W, H = 1660, 1080
    img = Image.new("RGB", (W, H), WHT)
    d = ImageDraw.Draw(img)

    # Левая колонка (x = 240): запуск -> задержка -> ввод -> чтение заголовка -> А
    c1 = 240
    draw_terminal(d, c1, 65, 150, 46, "Начало")
    draw_rect_act(d, c1, 160, 220, 62, ["Открытие окна разблокировки", "и подстановка последнего пути"])
    draw_diamond(d, c1, 285, 220, 88, ["Активна временная", "задержка входа?"])
    draw_rect_act(d, 515, 285, 200, 60, ["Блокировка кнопки и", "обратный отсчёт таймера"])
    draw_connector(d, 665, 285, "Б")

    draw_connector(d, 70, 415, "Б")
    draw_rect_act(d, c1, 415, 220, 62, ["Ожидание ввода мастер-пароля", "и выбора файла хранилища"])
    draw_diamond(d, c1, 540, 220, 84, ["Путь к файлу и", "пароль заполнены?"])
    draw_rect_act(d, 515, 540, 195, 56, ["Вывод подсказки об", "обязательных полях"])
    draw_connector(d, 665, 540, "Б")

    draw_rect_act(d, c1, 670, 220, 62, ["Чтение заголовка файла и", "проверка сигнатуры и версии"])
    draw_diamond(d, c1, 795, 220, 86, ["Заголовок корректен", "и версия поддерживается?"])
    draw_rect_act(d, 515, 795, 200, 62, ["Запись ошибки в журнал и", "предложение резервной копии"])
    draw_connector(d, 665, 795, "В")

    draw_connector(d, c1, 930, "А")

    # Стрелки левой колонки
    v_arrow(d, c1, 88, 129)
    v_arrow(d, c1, 191, 241)
    h_arrow(d, c1 + 110, 415, 285, "да")
    h_arrow(d, 615, 647, 285)
    v_arrow(d, c1, 329, 384, "нет")
    h_arrow(d, 88, c1 - 110, 415)
    v_arrow(d, c1, 446, 498)
    h_arrow(d, c1 + 110, 417, 540, "нет")
    h_arrow(d, 612, 647, 540)
    v_arrow(d, c1, 582, 639, "да")
    v_arrow(d, c1, 701, 752)
    h_arrow(d, c1 + 110, 415, 795, "нет")
    h_arrow(d, 615, 647, 795)
    v_arrow(d, c1, 838, 912, "да")

    # Правая часть (c2 = 915): ключевой файл -> выработка ключа -> проверка AEAD -> успех / ошибка
    c2 = 915
    draw_connector(d, c2, 65, "А")
    draw_diamond(d, c2, 175, 220, 86, ["Установлен признак", "ключевого файла?"])
    draw_diamond(d, 1215, 175, 210, 84, ["Ключевой файл", "выбран и читается?"])
    draw_rect_act(d, 1480, 175, 190, 62, ["Подсказка о ключевом", "файле без штрафа"])
    draw_connector(d, 1615, 175, "Б")

    draw_rect_act(d, 1215, 310, 225, 62, ["Потоковое хеширование файла", "и смешивание с паролем"])
    draw_rect_act(d, c2, 310, 230, 66, ["Выработка ключа в фоновом", "потоке и проверка подлинности"])
    draw_diamond(d, c2, 445, 220, 86, ["Расшифровка и тег", "подлинности верны?"])

    # Ветвь ошибки (вправо на y=445)
    draw_rect_act(d, 1185, 445, 185, 62, ["Увеличение счётчика", "неудачных попыток"])
    draw_diamond(d, 1425, 445, 185, 84, ["Достигнут порог", "трёх попыток?"])

    # >= 3 попыток (вниз к y=585)
    draw_rect_act(d, 1425, 585, 200, 64, ["Установка задержки 2..30 с", "и запись отказа в журнал"])
    draw_rect_act(d, 1425, 700, 200, 56, ["Вывод сообщения об ошибке", "и обратного отсчёта"])
    draw_connector(d, 1605, 700, "В")

    # < 3 попыток (вверх на y=585 правее/левее: сделаем вправо на y=365? Нет, на y=585 с c3=1185!)
    draw_rect_act(d, 1185, 585, 195, 60, ["Запись отказа входа", "в журнал событий"])
    draw_rect_act(d, 1185, 700, 195, 56, ["Вывод сообщения о", "неверном пароле"])
    draw_connector(d, 1185, 800, "Б")

    # Ветвь успеха (вниз по c2)
    draw_rect_act(d, c2, 580, 230, 60, ["Сброс счётчика ошибок и", "затирание буфера пароля"])
    draw_rect_act(d, c2, 685, 230, 56, ["Запись успешного открытия", "хранилища в журнал"])
    draw_rect_act(d, c2, 790, 230, 62, ["Автоочистка корзины старше", "30 дней и сохранение"])
    draw_rect_act(d, c2, 895, 230, 60, ["Открытие главного окна и", "запуск таймера бездействия"])
    draw_terminal(d, c2, 1005, 150, 46, "Конец")
    draw_connector(d, c2 + 165, 1005, "В")

    # Стрелки правой части
    v_arrow(d, c2, 83, 132)
    h_arrow(d, c2 + 110, 1110, 175, "да")
    h_arrow(d, 1320, 1385, 175, "нет")
    h_arrow(d, 1575, 1597, 175)
    v_arrow(d, 1215, 217, 279, "да")
    h_arrow(d, 1102, c2 + 115, 310)
    v_arrow(d, c2, 218, 277, "нет")
    v_arrow(d, c2, 343, 402)
    h_arrow(d, c2 + 110, 1092, 445, "нет")
    h_arrow(d, 1277, 1332, 445)
    # от ромба "Достигнут порог 3 попыток?"
    v_arrow(d, 1425, 487, 553, "да")
    v_arrow(d, 1425, 617, 672)
    h_arrow(d, 1525, 1587, 700)
    # ветвь "нет" (< 3 попыток): от ромба вниз-влево к 1185,555
    d.line([1332, 465, 1310, 465, 1310, 520, 1185, 520, 1185, 555], fill=BLK, width=2)
    draw_filled_arrow(d, 1185, 520, 1185, 555, size=9)
    draw_label_pill(d, 1255, 520, "нет", F12I)
    v_arrow(d, 1185, 615, 672)
    v_arrow(d, 1185, 728, 782)

    # Успех по c2
    v_arrow(d, c2, 488, 550, "да")
    v_arrow(d, c2, 610, 657)
    v_arrow(d, c2, 713, 759)
    v_arrow(d, c2, 821, 865)
    v_arrow(d, c2, 925, 982)
    h_arrow(d, c2 + 147, c2 + 75, 1005)

    save_png_pdf(img, IMG_DIR / "activity-unlock.png", UML_DIR / "Диаграмма активности.pdf")

    # Valid draw.io XML summary of activity nodes
    nodes = [
        ("n_start", "Начало", "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 165, 42, 150, 46),
        ("n_open", "Открытие окна разблокировки и подстановка последнего пути", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 130, 129, 220, 62),
        ("n_delay", "Активна временная задержка входа?", "rhombus;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 130, 241, 220, 88),
        ("n_input", "Ожидание ввода мастер-пароля и выбора файла хранилища", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 130, 384, 220, 62),
        ("n_hdr", "Чтение заголовка файла и проверка сигнатуры и версии", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 130, 639, 220, 62),
        ("n_kf", "Установлен признак ключевого файла?", "rhombus;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 805, 132, 220, 86),
        ("n_kdf", "Выработка ключа в фоновом потоке и проверка подлинности", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 800, 277, 230, 66),
        ("n_ok", "Расшифровка и тег подлинности верны?", "rhombus;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 805, 402, 220, 86),
        ("n_reset", "Сброс счётчика ошибок и затирание буфера пароля", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 800, 550, 230, 60),
        ("n_purge", "Автоочистка корзины старше 30 дней и сохранение", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 800, 759, 230, 62),
        ("n_main", "Открытие главного окна и запуск таймера бездействия", "whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 800, 865, 230, 60),
        ("n_end", "Конец", "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;", 840, 982, 150, 46),
    ]
    cells = [{"id": i, "value": v, "style": s, "x": x, "y": y, "w": w, "h": h} for i, v, s, x, y, w, h in nodes]
    for k, (a, b) in enumerate([("n_start", "n_open"), ("n_open", "n_delay"), ("n_delay", "n_input"),
                                ("n_input", "n_hdr"), ("n_hdr", "n_kf"), ("n_kf", "n_kdf"),
                                ("n_kdf", "n_ok"), ("n_ok", "n_reset"), ("n_reset", "n_purge"),
                                ("n_purge", "n_main"), ("n_main", "n_end")], 1):
        cells.append({"id": f"ae{k}", "edge": True, "source": a, "target": b, "style": "html=1;strokeColor=#000000;"})
    write_drawio(UML_DIR / "Диаграмма активности.drawio", "act-unlock-1", "Диаграмма активности", W, H, cells)


# ============================================================ 3. STATE MACHINE

def draw_state_box(d, cx, cy, w, h, lines):
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 18, outline=BLK, width=2, fill=WHT)
    center_multiline(d, cx, cy - 1, lines, F13I, lh=17)


def build_state():
    W, H = 1600, 680
    img = Image.new("RGB", (W, H), WHT)
    d = ImageDraw.Draw(img)

    # Top row (y = 115)
    d.ellipse([48, 99, 80, 131], fill=BLK)
    draw_state_box(d, 265, 115, 210, 68, ["Подготовка окна", "разблокировки"])
    draw_state_box(d, 745, 115, 220, 68, ["Ожидание ввода", "мастер-пароля"])
    draw_connector(d, 1180, 115, "А")

    # Middle row (y = 335)
    draw_state_box(d, 515, 335, 225, 72, ["Предложение", "резервной копии"])
    draw_state_box(d, 1020, 335, 230, 72, ["Проверка заголовка", "и расшифровка файла"])

    # Bottom row (y = 550)
    # Bullseye final state
    d.ellipse([46, 532, 82, 568], outline=BLK, width=2, fill=WHT)
    d.ellipse([54, 540, 74, 560], fill=BLK)
    draw_state_box(d, 265, 550, 220, 72, ["Завершение сеанса", "и затирание памяти"])
    draw_state_box(d, 690, 550, 225, 72, ["Активный сеанс", "хранилища"])
    draw_state_box(d, 1095, 550, 230, 72, ["Вход временно", "ограничен (2..30 с)"])
    draw_connector(d, 1465, 550, "А")
    draw_connector(d, 265, 650, "А", r=15)

    # Transitions
    # Start -> Prep
    h_arrow(d, 80, 160, 115)
    draw_label_pill(d, 120, 92, "[запуск]", F12I)

    # Prep -> Wait
    h_arrow(d, 370, 635, 115, "[форма готова]")

    # Wait -> A (закрытие окна)
    h_arrow(d, 855, 1162, 115, "[закрытие приложения]")

    # Wait -> Check
    d.line([785, 149, 785, 230, 1020, 230, 1020, 299], fill=BLK, width=2)
    draw_filled_arrow(d, 1020, 230, 1020, 299, size=10)
    draw_label_pill(d, 905, 214, "[введены мастер-пароль и файл]", F12I)

    # Check -> Wait (ошибка < 3)
    d.line([960, 299, 960, 255, 720, 255, 720, 149], fill=BLK, width=2)
    draw_filled_arrow(d, 720, 255, 720, 149, size=10)
    draw_label_pill(d, 830, 272, "[неверный пароль, ошибок < 3]", F12I)

    # Check -> Backup (файл повреждён)
    h_arrow(d, 905, 627, 322, "[файл повреждён]")

    # Backup -> Check (выбрана резервная копия)
    h_arrow(d, 627, 905, 355, "[открыть резервную копию]")

    # Backup -> Close (отмена)
    d.line([402, 335, 265, 335, 265, 514], fill=BLK, width=2)
    draw_filled_arrow(d, 265, 335, 265, 514, size=10)
    draw_label_pill(d, 265, 425, "[отмена]", F12I)

    # Check -> Active (данные расшифрованы)
    d.line([965, 371, 965, 445, 690, 445, 690, 514], fill=BLK, width=2)
    draw_filled_arrow(d, 690, 445, 690, 514, size=10)
    draw_label_pill(d, 825, 445, "[данные расшифрованы]", F12I)

    # Check -> Delay (ошибок >= 3)
    d.line([1095, 371, 1095, 514], fill=BLK, width=2)
    draw_filled_arrow(d, 1095, 371, 1095, 514, size=10)
    draw_label_pill(d, 1095, 445, "[ошибок >= 3]", F12I)

    # Delay -> Wait (таймер истёк)
    d.line([1210, 535, 1345, 535, 1345, 185, 815, 185, 815, 149], fill=BLK, width=2)
    draw_filled_arrow(d, 815, 185, 815, 149, size=10)
    draw_label_pill(d, 1345, 335, "[таймер истёк]", F12I)

    # Delay -> A (прерывание)
    h_arrow(d, 1210, 1447, 550, "[закрытие]")

    # Active -> Close (блокировка / таймер / сон ОС)
    h_arrow(d, 577, 375, 550, "[блокировка / таймер / сон ОС]")

    # Connector A -> Close
    v_arrow(d, 265, 635, 586)

    # Close -> End
    h_arrow(d, 155, 82, 550)
    draw_label_pill(d, 118, 526, "[очищено]", F12I)

    save_png_pdf(img, IMG_DIR / "state-unlock-session.png", UML_DIR / "Диаграмма состояний.pdf")

    snodes = [
        ("s_prep", "Подготовка окна разблокировки", 160, 81, 210, 68),
        ("s_wait", "Ожидание ввода мастер-пароля", 635, 81, 220, 68),
        ("s_check", "Проверка заголовка и расшифровка файла", 905, 299, 230, 72),
        ("s_backup", "Предложение резервной копии", 402, 299, 225, 72),
        ("s_active", "Активный сеанс хранилища", 577, 514, 225, 72),
        ("s_delay", "Вход временно ограничен (2..30 с)", 980, 514, 230, 72),
        ("s_close", "Завершение сеанса и затирание памяти", 155, 514, 220, 72),
    ]
    cells = [
        {
            "id": i, "value": v,
            "style": "rounded=1;arcSize=20;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;",
            "x": x, "y": y, "w": w, "h": h,
        }
        for i, v, x, y, w, h in snodes
    ]
    for k, (a, b, lb) in enumerate([
        ("s_prep", "s_wait", "[форма готова]"),
        ("s_wait", "s_check", "[введены пароль и файл]"),
        ("s_check", "s_wait", "[неверный пароль, ошибок < 3]"),
        ("s_check", "s_delay", "[ошибок >= 3]"),
        ("s_check", "s_backup", "[файл повреждён]"),
        ("s_backup", "s_check", "[открыть копию]"),
        ("s_check", "s_active", "[данные расшифрованы]"),
        ("s_active", "s_close", "[блокировка / таймер / сон ОС]"),
    ], 1):
        cells.append({
            "id": f"se{k}", "edge": True, "source": a, "target": b, "value": lb,
            "style": "html=1;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;",
        })
    write_drawio(UML_DIR / "Диаграмма состояний.drawio", "st-unlock-1", "Диаграмма состояний", W, H, cells)


# ============================================================ 4. SEQUENCE (7 участников, 3 этапа)

def build_sequence():
    parts = [
        ("U", ["Пользователь"]),
        ("UI", ["Окно", "разблокировки"]),
        ("C", ["Контроллер", "сеанса"]),
        ("W", ["Поток", "криптографии"]),
        ("S", ["Хранилище", "KNV1"]),
        ("M", ["Главное окно"]),
        ("L", ["Служба", "журналирования"]),
    ]
    colw = 225
    W = colw * len(parts) + 230
    steps = [
        ("stage", "Этап 1. Проверка файла, ключевого файла и успешная разблокировка"),
        ("msg", "U", "UI", "Выбор файла и ввод мастер-пароля", False),
        ("msg", "UI", "C", "Запрос разблокировки хранилища", False),
        ("msg", "C", "S", "Чтение заголовка и проверка версии", False),
        ("msg", "S", "C", "Заголовок, соль и признак ключа", True),
        ("msg", "C", "W", "Выработка ключа и расшифровка в фоне", False),
        ("self", "W", "W", "Хеширование ключевого файла и Argon2id", False),
        ("self", "W", "W", "Проверка тега подлинности и расшифровка", False),
        ("msg", "W", "C", "Сеанс хранилища и затирание пароля", True),
        ("msg", "C", "L", "Запись успешного открытия в журнал", False),
        ("self", "L", "L", "Сохранение строки в файл журнала", False),
        ("msg", "L", "C", "Событие входа зафиксировано", True),

        ("stage", "Этап 2. Очистка просроченной корзины и открытие главного окна"),
        ("self", "C", "C", "Сброс счётчика ошибок и поиск корзины > 30 дн.", False),
        ("msg", "C", "S", "Атомарное сохранение очищенного хранилища", False),
        ("msg", "S", "C", "Сохранение подтверждено", True),
        ("msg", "C", "M", "Передача записей и запуск таймера бездействия", False),
        ("msg", "M", "U", "Отображение раздела «Все записи»", True),

        ("stage", "Этап 3. Ошибка мастер-пароля с задержкой и фиксация в журнале"),
        ("msg", "U", "UI", "Ввод неверного мастер-пароля", False),
        ("msg", "UI", "C", "Повторный запрос разблокировки", False),
        ("msg", "C", "W", "Попытка расшифровки хранилища", False),
        ("msg", "W", "C", "Ошибка проверки подлинности данных", True),
        ("self", "C", "C", "Увеличение счётчика и расчёт задержки (2..30 с)", False),
        ("msg", "C", "L", "Запись отказа входа в журнал", False),
        ("msg", "L", "C", "Событие отказа сохранено", True),
        ("msg", "C", "UI", "Сообщение об ошибке и таймер задержки", True),
        ("msg", "UI", "U", "Очистка поля и обратный отсчёт", True),
    ]

    top = 100
    row = 40
    H = top + row * len(steps) + 75
    img = Image.new("RGB", (W, H), WHT)
    d = ImageDraw.Draw(img)

    px = {pid: 35 + colw * i + colw // 2 for i, (pid, _) in enumerate(parts)}
    # Lifelines
    for pid, lbl in parts:
        x = px[pid]
        d.rectangle([x - 86, 24, x + 86, 74], outline=BLK, width=2, fill=WHT)
        center_multiline(d, x, 48, lbl, F13I, lh=17)
        draw_dashed(d, x, 74, x, H - 36, dash=7, gap=5, width=1.4)
        # Termination X
        d.line([x - 7, H - 43, x + 7, H - 29], fill=BLK, width=2)
        d.line([x - 7, H - 29, x + 7, H - 43], fill=BLK, width=2)

    # Activation bars (focus of control) per stage
    def act_bar(pid, s0, s1):
        x = px[pid]
        y0 = top + s0 * row - 6
        y1 = top + s1 * row + 10
        d.rectangle([x - 7, y0, x + 7, y1], outline=BLK, width=1, fill=WHT)

    act_bar("U", 1, 11)
    act_bar("UI", 1, 11)
    act_bar("C", 2, 11)
    act_bar("W", 5, 8)
    act_bar("S", 3, 4)
    act_bar("L", 9, 11)
    act_bar("C", 13, 17)
    act_bar("S", 14, 15)
    act_bar("M", 16, 17)
    act_bar("U", 19, 27)
    act_bar("UI", 19, 27)
    act_bar("C", 20, 26)
    act_bar("W", 21, 22)
    act_bar("L", 24, 25)

    for idx, st in enumerate(steps):
        y = top + idx * row
        if st[0] == "stage":
            d.rectangle([28, y - 14, W - 28, y + 14], outline=BLK, width=1, fill="#f4f4f4")
            center_multiline(d, W / 2, y - 1, [st[1]], F13I)
        elif st[0] == "self":
            _, a, _, text, _ = st
            xa = px[a] + 7
            d.line([xa, y - 6, xa + 34, y - 6, xa + 34, y + 10, xa + 2, y + 10], fill=BLK, width=2)
            draw_filled_arrow(d, xa + 34, y + 10, xa, y + 10, size=8)
            d.text((xa + 40, y - 8), text, font=F12I, fill=BLK)
        else:
            _, a, b, text, dashed = st
            xa, xb = px[a], px[b]
            x0 = xa + 7 if xb > xa else xa - 7
            x1 = xb - 7 if xb > xa else xb + 7
            if dashed:
                draw_dashed(d, x0, y + 4, x1, y + 4, dash=7, gap=4, width=1.6)
                draw_open_arrow(d, x0, y + 4, x1, y + 4, size=9)
            else:
                d.line([x0, y + 4, x1, y + 4], fill=BLK, width=2)
                draw_filled_arrow(d, x0, y + 4, x1, y + 4, size=9)
            mx = (x0 + x1) / 2
            draw_label_pill(d, mx, y - 9, text, F12I)

    save_png_pdf(img, IMG_DIR / "sequence-unlock.png", UML_DIR / "Диаграмма последовательности.pdf")

    cells = []
    for pid, lbl in parts:
        cells.append({
            "id": f"p_{pid}", "value": " ".join(lbl),
            "style": "shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;",
            "x": px[pid] - 80, "y": 24, "w": 160, "h": H - 60,
        })
    mid = 1
    for st in steps:
        if st[0] in ("msg", "self"):
            _, a, b, text, dashed = st
            cells.append({
                "id": f"m{mid}", "edge": True, "source": f"p_{a}", "target": f"p_{b}", "value": text,
                "style": ("dashed=1;endArrow=open;" if dashed else "endArrow=block;") + "html=1;strokeColor=#000000;fontFamily=GOSTRUS Type A;fontStyle=2;",
            })
            mid += 1
    write_drawio(UML_DIR / "Диаграмма последовательности.drawio", "seq-unlock-1", "Диаграмма последовательности", W, H, cells)


# ============================================================ 5. PREVIEW XML + DIAGRAM (Рис. 2.2)

def build_xml_preview():
    xml_lines = (UML_DIR / "Диаграмма прецедентов.drawio").read_text(encoding="utf-8").splitlines()[:30]
    uc_img = Image.open(IMG_DIR / "use-cases.png")

    W, H = 1520, 660
    img = Image.new("RGB", (W, H), "#1e1e1e")
    d = ImageDraw.Draw(img)

    # Top header bars
    d.rectangle([0, 0, 760, 36], fill="#2d2d2d")
    d.text((16, 9), "Диаграмма прецедентов.drawio (XML)", font=F14B, fill="#e0e0e0")
    d.rectangle([760, 0, W, 36], fill="#383838")
    d.text((776, 9), "Диаграмма прецедентов.pdf / .png", font=F14B, fill="#ffffff")

    # Left XML code pane
    y = 48
    for i, ln in enumerate(xml_lines, 1):
        d.text((10, y), f"{i:2d}", font=FMONO, fill="#858585")
        shown = ln if len(ln) <= 92 else ln[:89] + "..."
        col = "#9cdcfe" if "mxCell" in shown else "#ce9178" if "mxGeometry" in shown else "#d4d4d4"
        d.text((40, y), shown, font=FMONO, fill=col)
        y += 20

    # Right diagram preview on white background
    d.rectangle([760, 36, W, H], fill=WHT)
    tw, th = W - 784, H - 60
    scale = min(tw / uc_img.width, th / uc_img.height)
    nw, nh = int(uc_img.width * scale), int(uc_img.height * scale)
    resized = uc_img.resize((nw, nh), Image.Resampling.LANCZOS)
    img.paste(resized, (760 + (W - 760 - nw) // 2, 36 + (H - 36 - nh) // 2))
    d.line([760, 0, 760, H], fill="#555555", width=2)

    img.save(IMG_DIR / "xml-and-diagram-preview.png", "PNG")


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    build_use_cases()
    build_activity()
    build_state()
    build_sequence()
    build_xml_preview()
    print("OK: 4 ГОСТ UML-диаграммы (.drawio, .png, .pdf) и превью XML созданы")


if __name__ == "__main__":
    main()
