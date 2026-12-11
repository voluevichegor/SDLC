#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Строит plan/plan.md и диаграммы Ганта plan/images/plan-v*.png из plan_data.py.

Запуск из корня репозитория:
    python plan/tools/plan.py

Зависимости: Pillow (pip install pillow).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from plan_data import *  # noqa: E402,F401

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IMG = os.path.join(ROOT, "plan", "images")
FEAT = {f[0]: f for f in FEATURES}
VERSIONS = ("v1", "v2", "v3")
PRIO_COLOR = {
    10: "#2f6db3",
    20: "#4f9a5c",
    30: "#d08c2c",
    40: "#9a6fb0",
    50: "#9a9a9a",
}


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


def num(x):
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return ("%.1f" % x).replace(".", ",")


def money(x):
    return "{:,}".format(int(round(x))).replace(",", " ")


def tasks(v):
    out = []
    for tid, fid, title, est, it, who in TASKS:
        e, i = est[v], it[v]
        if e is None:
            continue
        w = who if v == 2 else "M"
        h = e * JUNIOR_FACTOR if w == "J" else e
        out.append((tid, fid, title, e, i, w, h))
    return out


def iterations(v):
    return sorted({t[4] for t in tasks(v)})


def capacity(i):
    days = ITERATIONS[i][2]
    return days * HOURS_PER_DAY - OVERHEAD


def load(v):
    res = {}
    for t in tasks(v):
        res[(t[4], t[5])] = res.get((t[4], t[5]), 0) + t[6]
    if v == 2:
        for i in JUNIOR_ITERATIONS:
            res[(i, "M")] = res.get((i, "M"), 0) + MENTORING
            res[(i, "J")] = res.get((i, "J"), 0) + (
                JUNIOR_ONBOARDING if i == JUNIOR_ITERATIONS[0] else 0
            )
    return res


def check(v):
    ld = load(v)
    for (i, w), h in ld.items():
        cap = capacity(i) if w == "M" else JUNIOR_HOURS
        assert h <= cap + 1e-9, f"Overflow in v{v+1} iter {i} {w}: {h} > {cap}"
    first = {}
    for t in tasks(v):
        first[t[1]] = min(first.get(t[1], 99), t[4])
    for fid, f in FEAT.items():
        if fid not in first or f[4] in ("—", "все"):
            continue
        for dep in f[4].split(", "):
            if dep in first:
                assert first[fid] >= first[dep], f"Dep violation v{v+1}: {fid} before {dep}"


def cost(v):
    its = iterations(v)
    middle_hours = sum(ITERATIONS[i][2] * HOURS_PER_DAY for i in its)
    junior_hours = JUNIOR_HOURS * len(JUNIOR_ITERATIONS) if v == 2 else 0
    return (
        middle_hours,
        junior_hours,
        middle_hours * MIDDLE_RATE + junior_hours * JUNIOR_RATE,
    )


def feature_hours(v):
    res = {}
    for t in tasks(v):
        res[t[1]] = res.get(t[1], 0) + t[3]
    return res


def draw_hatched_rect(d, x0, y0, x1, y1, color):
    d.rectangle([x0, y0, x1, y1], fill="white", outline=color, width=2)
    step = 9
    h = y1 - y0
    for sx in range(int(x0 - h), int(x1), step):
        lx0, ly0 = sx, y1
        lx1, ly1 = sx + h, y0
        # clip to [x0, x1]
        if lx0 < x0:
            ly0 -= (x0 - lx0)
            lx0 = x0
        if lx1 > x1:
            ly1 += (lx1 - x1)
            lx1 = x1
        if lx0 < lx1 and ly1 < ly0:
            d.line([lx0, ly0, lx1, ly1], fill=color, width=1)


def center_text(d, cx, cy, txt, f, fill, bg=None):
    bbox = d.textbbox((0, 0), txt, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = cx - tw / 2, cy - th / 2 - bbox[1]
    if bg:
        d.rectangle([cx - tw / 2 - 4, cy - th / 2 - 2, cx + tw / 2 + 4, cy + th / 2 + 2], fill=bg)
    d.text((tx, ty), txt, font=f, fill=fill)


def gantt(v, path, title):
    its = iterations(v)
    feats = [f for f in FEATURES if f[0] in feature_hours(v)]
    cell = {}
    for t in tasks(v):
        key = (t[1], t[4])
        m, j = cell.get(key, (0, 0))
        if t[5] == "J":
            j += t[6]
        else:
            m += t[6]
        cell[key] = (m, j)

    ftitle = font(18, True)
    fhead = font(13, True)
    fsub = font(12, False)
    flabel = font(13, False)
    fbar = font(12, True)
    fleg = font(12, False)

    left_w = 345
    col_w = 175
    row_h = 40
    top_h = 92
    load_h = 46
    leg_h = 46
    pad_r = 24

    W = left_w + col_w * len(its) + pad_r
    H = top_h + row_h * len(feats) + load_h + leg_h
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    # Title
    center_text(d, W / 2, 22, title, ftitle, "#1f2933")

    # Column headers & vertical grid
    for c, i in enumerate(its):
        x0 = left_w + c * col_w
        cx = x0 + col_w / 2
        d.line([x0, top_h - 10, x0, top_h + row_h * len(feats) + load_h], fill="#d9e2ec", width=1)
        center_text(d, cx, 52, f"Итерация {i}", fhead, "#1f2933")
        center_text(d, cx, 71, f"{ITERATIONS[i][0][:5]}–{ITERATIONS[i][1][:5]}", fsub, "#52606d")
    x_end = left_w + col_w * len(its)
    d.line([x_end, top_h - 10, x_end, top_h + row_h * len(feats) + load_h], fill="#d9e2ec", width=1)

    # Rows
    for r, f in enumerate(feats):
        y0 = top_h + r * row_h
        cy = y0 + row_h / 2
        if r % 2 == 1:
            d.rectangle([left_w, y0, x_end, y0 + row_h], fill="#f8fafc")
        lbl = f"{f[0]} {f[1]} ({f[5][v]})"
        bbox = d.textbbox((0, 0), lbl, font=flabel)
        tw = bbox[2] - bbox[0]
        d.text((left_w - tw - 12, cy - (bbox[3] - bbox[1]) / 2 - bbox[1]), lbl, font=flabel, fill="#1f2933")

        prio = f[5][v]
        color = PRIO_COLOR[prio]
        for c, i in enumerate(its):
            if (f[0], i) not in cell:
                continue
            m, j = cell[(f[0], i)]
            bx0 = left_w + c * col_w + 8
            bx1 = left_w + (c + 1) * col_w - 8
            by0 = y0 + 4
            by1 = y0 + row_h - 4
            if m and j:
                mid_y = (by0 + by1) // 2
                draw_hatched_rect(d, bx0, by0, bx1, mid_y - 1, color)
                center_text(d, (bx0 + bx1) / 2, (by0 + mid_y) / 2, f"J {num(j)} ч", fbar, "#1f2933", bg="white")
                d.rectangle([bx0, mid_y + 1, bx1, by1], fill=color)
                center_text(d, (bx0 + bx1) / 2, (mid_y + by1) / 2, f"M {num(m)} ч", fbar, "white")
            elif j:
                draw_hatched_rect(d, bx0, by0, bx1, by1, color)
                center_text(d, (bx0 + bx1) / 2, cy, f"J {num(j)} ч", fbar, "#1f2933", bg="white")
            else:
                d.rectangle([bx0, by0, bx1, by1], fill=color)
                center_text(d, (bx0 + bx1) / 2, cy, f"{num(m)} ч", fbar, "white")

    # Deadline line in v1
    if v == 0 and len(its) > 5:
        dx = left_w + 5 * col_w
        d.line([dx, top_h - 12, dx, top_h + row_h * len(feats) + load_h], fill="#c0392b", width=3)
        d.text((dx + 6, top_h - 16), "срок 25.12", font=fbar, fill="#c0392b")

    # Load row
    ly = top_h + row_h * len(feats)
    d.line([left_w, ly, x_end, ly], fill="#7b8794", width=2)
    bbox = d.textbbox((0, 0), "Загрузка, ч", font=fhead)
    d.text((left_w - (bbox[2] - bbox[0]) - 12, ly + 14), "Загрузка, ч", font=fhead, fill="#1f2933")
    ld = load(v)
    for c, i in enumerate(its):
        cx = left_w + c * col_w + col_w / 2
        mtxt = f"M {num(ld.get((i, 'M'), 0))}/{capacity(i)}"
        if v == 2 and i in JUNIOR_ITERATIONS:
            center_text(d, cx, ly + 14, mtxt, fsub, "#1f2933")
            jtxt = f"J {num(ld.get((i, 'J'), 0))}/{JUNIOR_HOURS}"
            center_text(d, cx, ly + 32, jtxt, fsub, "#1f2933")
        else:
            center_text(d, cx, ly + 22, mtxt, fsub, "#1f2933")

    # Legend
    leg_y = ly + load_h + 14
    items = [(PRIO_COLOR[10], "приоритет 10", False),
             (PRIO_COLOR[20], "20", False),
             (PRIO_COLOR[30], "30", False),
             (PRIO_COLOR[40], "40", False)]
    if v == 2:
        items.append(("#52606d", "junior (J), ч с учётом ×1,5", True))
    total_lw = sum(26 + d.textlength(lbl, font=fleg) + 22 for _, lbl, _ in items) - 22
    lx = (W - total_lw) / 2
    for col, lbl, hatched in items:
        if hatched:
            draw_hatched_rect(d, lx, leg_y, lx + 20, leg_y + 14, col)
        else:
            d.rectangle([lx, leg_y, lx + 20, leg_y + 14], fill=col)
        d.text((lx + 26, leg_y - 1), lbl, font=fleg, fill="#1f2933")
        lx += 26 + d.textlength(lbl, font=fleg) + 22

    img.save(path)


def iteration_table(v):
    rows = ["| Итерация | Даты | Задачи | Часы |", "|----------|------|--------|------|"]
    ld = load(v)
    for i in iterations(v):
        a, b, _ = ITERATIONS[i]
        ts = [t for t in tasks(v) if t[4] == i]
        mid = ", ".join(t[0] for t in ts if t[5] == "M")
        hours = "%s из %s" % (num(ld.get((i, "M"), 0)), capacity(i))
        if v == 2 and i in JUNIOR_ITERATIONS:
            jun = ", ".join(t[0] for t in ts if t[5] == "J")
            mid = mid + "; наставничество %d ч" % MENTORING
            jextra = "знакомство с проектом %d ч; " % JUNIOR_ONBOARDING if i == JUNIOR_ITERATIONS[0] else ""
            mid = "middle: " + mid + "<br>junior: " + jextra + jun
            hours = "M: %s из %s<br>J: %s из %s" % (
                num(ld.get((i, "M"), 0)), capacity(i),
                num(ld.get((i, "J"), 0)), JUNIOR_HOURS,
            )
        rows.append("| %d | %s–%s | %s | %s |" % (i, a[:5], b, mid, hours))
    return "\n".join(rows)


def feature_table(v):
    fh = feature_hours(v)
    first, last = {}, {}
    for t in tasks(v):
        first[t[1]] = min(first.get(t[1], 99), t[4])
        last[t[1]] = max(last.get(t[1], 0), t[4])
    head = "| ID | Function | Функция | Приоритет | Требования SRS | Зависит от | Оценка, ч | Итерации |"
    rows = [head, "|----|----------|---------|-----------|----------------|------------|-----------|----------|"]
    for f in FEATURES:
        p = f[5][v]
        if f[0] not in fh:
            if p is None and (v == 0 or FEAT[f[0]][5][v - 1] is None):
                continue
            rows.append("| %s | %s | %s | %s | %s | %s | — | вне релиза 1.0 |" % (
                f[0], f[1], f[2], p if p else "—", f[3], f[4]))
            continue
        its = "%d" % first[f[0]] if first[f[0]] == last[f[0]] else "%d–%d" % (first[f[0]], last[f[0]])
        prio = str(p)
        if v > 0 and FEAT[f[0]][5][v - 1] not in (None, p):
            prio = "%s (было %s)" % (p, FEAT[f[0]][5][v - 1])
        rows.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            f[0], f[1], f[2], prio, f[3], f[4], num(fh[f[0]]), its))
    rows.append("| | **Итого** | | | | | **%s** | |" % num(sum(fh.values())))
    return "\n".join(rows)


def task_table():
    rows = [
        "| Задача | Функция | Содержание | v1, ч | v2, ч | v3, ч | Исполнитель v3 |",
        "|--------|---------|------------|-------|-------|-------|----------------|",
    ]
    for tid, fid, title, est, it, who in TASKS:
        e = ["—" if x is None else num(x) for x in est]
        w = "—" if est[2] is None else ("junior" if who == "J" else "middle")
        rows.append("| %s | %s | %s | %s | %s | %s | %s |" % (tid, fid, title, e[0], e[1], e[2], w))
    tot = [num(sum(t[3] for t in tasks(v))) for v in range(3)]
    rows.append("| | | **Итого** | **%s** | **%s** | **%s** | |" % tuple(tot))
    return "\n".join(rows)


def summary():
    rows = [
        "| Версия | Дата | Объём, ч | Итераций | Выпуск 1.0 | Middle, ч × 40 BYN | Junior, ч × 15 BYN | Стоимость, BYN |",
        "|--------|------|----------|----------|------------|--------------------|--------------------|----------------|",
    ]
    dates = ("12.11.2026", "14.11.2026", "16.11.2026")
    for v in range(3):
        its = iterations(v)
        mh, jh, c = cost(v)
        rows.append("| %s | %s | %s | %d | %s | %s | %s | %s |" % (
            VERSIONS[v], dates[v], num(sum(t[3] for t in tasks(v))), len(its), ITERATIONS[its[-1]][1],
            mh, jh if jh else "—", money(c)))
    return "\n".join(rows)


def main():
    for v in range(3):
        check(v)
    os.makedirs(IMG, exist_ok=True)
    gantt(0, os.path.join(IMG, "plan-v1.png"), "План v1 (12.11.2026): исходная оценка, один middle-разработчик")
    gantt(1, os.path.join(IMG, "plan-v2.png"), "План v2 (14.11.2026): после первого раунда обсуждения")
    gantt(2, os.path.join(IMG, "plan-v3.png"), "План v3 (16.11.2026): согласованный, middle + junior с итерации 3")

    with open(os.path.join(os.path.dirname(__file__), "plan_template.md"), encoding="utf-8") as f:
        tpl = f.read()

    c_v1 = cost(0)[2]
    c_v2 = cost(1)[2]
    c_v3 = cost(2)[2]
    ld2 = load(1)
    ld3 = load(2)
    m_v2 = sum(h for (i, w), h in ld2.items() if w == "M")
    m_v3 = sum(h for (i, w), h in ld3.items() if w == "M")
    j_v3 = sum(h for (i, w), h in ld3.items() if w == "J")

    repl = {
        "{{FEATURES_V1}}": feature_table(0),
        "{{ITER_V1}}": iteration_table(0),
        "{{TOTAL_V1}}": num(sum(t[3] for t in tasks(0))),
        "{{COST_V1}}": money(c_v1),
        "{{FEATURES_V2}}": feature_table(1),
        "{{ITER_V2}}": iteration_table(1),
        "{{TOTAL_V2}}": num(sum(t[3] for t in tasks(1))),
        "{{MIDDLE_TOTAL_V2}}": num(m_v2),
        "{{COST_V2}}": money(c_v2),
        "{{FEATURES_V3}}": feature_table(2),
        "{{ITER_V3}}": iteration_table(2),
        "{{TOTAL_V3}}": num(sum(t[3] for t in tasks(2))),
        "{{MIDDLE_TOTAL_V3}}": num(m_v3),
        "{{JUNIOR_TOTAL_V3}}": num(j_v3),
        "{{COST_V3}}": money(c_v3),
        "{{COST_SHIFT}}": money(c_v1),
        "{{DELTA_SHIFT}}": money(c_v1 - c_v2),
        "{{PCT_SHIFT}}": num((c_v1 - c_v2) * 100.0 / c_v2),
        "{{DELTA_V3}}": money(c_v3 - c_v2),
        "{{PCT_V3}}": ("%.2f" % ((c_v3 - c_v2) * 100.0 / c_v2)).replace(".", ","),
        "{{SUMMARY}}": summary(),
        "{{TASKS}}": task_table(),
    }
    for k, val in repl.items():
        tpl = tpl.replace(k, val)
    out = os.path.join(ROOT, "plan", "plan.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(tpl)
    print("OK: plan.md и plan-v1..v3.png созданы")
    print(f"v1={sum(t[3] for t in tasks(0))}ч ({money(c_v1)} BYN), v2={sum(t[3] for t in tasks(1))}ч (M {num(m_v2)}/190), v3={sum(t[3] for t in tasks(2))}ч (M {num(m_v3)}/190, J {num(j_v3)}/60, {money(c_v3)} BYN)")


if __name__ == "__main__":
    main()
