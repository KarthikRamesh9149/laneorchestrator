#!/usr/bin/env python3
"""Draw the silent LaneOrchestrator 0.6.0 film, preview and press stills.

This optional production tool uses skia-python, Pillow and imageio-ffmpeg.
Brand PNGs also use resvg-py. No network, model, account or desktop is used.
All prompts and diagrams are demonstrations. The brief text is a local CLI
example and is checked separately against the released command.
"""
from __future__ import annotations

import argparse
import io
import math
import re
import subprocess
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import skia as sk
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = "laneorchestrator-product-demo"
W, H, FPS, LENGTH = 1920, 1080, 30, 78
WHITE, LIGHT, MINT = "F5F9F8", "C5F8F0", "6AE0D3"
INK, DEEP, TEAL = "06191D", "103138", "0B6574"
WARM, PAPER, DIM = "FFBD8A", "F3F5F0", "A3B9BA"
MONO, SANS = "Menlo", "Helvetica Neue"


def clamp(x):
    return min(1.0, max(0.0, x))


def ramp(t, start, duration=0.6):
    p = clamp((t - start) / duration)
    return p * p * (3 - 2 * p)


def ease(t, start, duration=0.75):
    return 1 - (1 - clamp((t - start) / duration)) ** 4


def mix(a, b, p):
    return a + (b - a) * p


def colour(value, alpha=1):
    return int(value, 16) | (int(255 * clamp(alpha) + 0.5) << 24)


def paint(value, alpha=1, stroke=0):
    brush = sk.Paint(AntiAlias=True)
    if isinstance(value, str):
        brush.setColor(colour(value, alpha))
    else:
        brush.setShader(value)
        brush.setAlphaf(clamp(alpha))
    if stroke:
        brush.setStyle(sk.Paint.kStroke_Style)
        brush.setStrokeWidth(stroke)
        brush.setStrokeCap(sk.Paint.kRound_Cap)
        brush.setStrokeJoin(sk.Paint.kRound_Join)
    return brush


def gradient(p1, p2, colours, stops=None):
    return sk.GradientShader.MakeLinear([p1, p2], [colour(c) for c in colours], stops)


def rect(c, x, y, w, h, fill, a=1.0, radius=0, stroke=0):
    if a > 0 and w > 0 and h > 0:
        c.drawRoundRect(sk.Rect.MakeXYWH(x, y, w, h), radius, radius, paint(fill, a, stroke))


def circle(c, x, y, r, fill, a=1.0, stroke=0):
    if r > 0 and a > 0:
        c.drawCircle(x, y, r, paint(fill, a, stroke))


def line(c, x, y, x2, y2, fill, a=1.0, stroke=2):
    if a > 0:
        c.drawLine(x, y, x2, y2, paint(fill, a, stroke))


def light(c, x, y, radius, fill, a=0.35, ratio=1.0):
    c.save()
    c.translate(x, y)
    c.scale(1, ratio)
    shader = sk.GradientShader.MakeRadial(
        (0, 0), radius, [colour(fill, a), colour(fill, 0.38 * a), colour(fill, 0)], [0, 0.42, 1]
    )
    circle(c, 0, 0, radius, shader)
    c.restore()


@lru_cache(maxsize=80)
def face(size, weight=500, family=SANS):
    manager = sk.FontMgr.RefDefault()
    style = sk.FontStyle(weight, 5, sk.FontStyle.kUpright_Slant)
    choices = (family, "DejaVu Sans Mono") if family == MONO else (family, "Arial", "DejaVu Sans")
    for choice in choices:
        if manager.matchFamily(choice).count():
            font = sk.Font(manager.matchFamilyStyle(choice, style), size)
            font.setSubpixel(True)
            font.setLinearMetrics(True)
            font.setHinting(sk.FontHinting.kNone)
            font.setEdging(sk.Font.Edging.kAntiAlias)
            return font
    raise RuntimeError("Install a production font for " + family)


@lru_cache(maxsize=1024)
def typeset(s, size, weight=500, family=SANS, track=None):
    font = face(size, weight, family)
    if track is None:
        track = 0 if family == MONO else (-0.028 if size >= 60 else -0.012)
    widths = font.getWidths(font.textToGlyphs(s))
    x = 0.0
    offsets = []
    for w in widths:
        offsets.append((x, 0))
        x += w + track * size
    return sk.TextBlob.MakeFromPosText(s, offsets, font), x - track * size


def text(c, x, y, s, size, fill=WHITE, a=1, weight=500, family=SANS, track=None, align="left"):
    if not s or a <= 0:
        return 0
    blob, width = typeset(s, size, weight, family, track)
    if align == "center":
        x -= width / 2
    elif align == "right":
        x -= width
    c.drawTextBlob(blob, x, y, paint(fill, a))
    return width


def label(c, x, y, value, fill=MINT, a=1, size=24, align="left"):
    return text(c, x, y, value, size, fill, a, 400, MONO, 0.045, align)


def headline(c, x, y, value, size, fill, t, start=0):
    """A masked, staggered reveal keeps the baseline and word spacing stable."""
    offset = 0
    for i, word in enumerate(value.split(" ")):
        start_at = start + i * 0.065
        rise = ease(t, start_at, 0.85)
        c.save()
        c.clipRect(sk.Rect.MakeXYWH(x + offset - 6, y - size, 1450, size * 1.28))
        text(c, x + offset, y + (1 - rise) * size, word, size, fill, ramp(t, start_at, 0.42))
        c.restore()
        offset += typeset(word + " ", size)[1] - 0.047 * size


@lru_cache(maxsize=2)
def vectors(dark):
    """Use the same two editable outlines for the flat and extruded artwork."""
    svg = ROOT / "assets" / ("logo-dark.svg" if dark else "logo.svg")
    result = []
    for node in ET.parse(svg).getroot().findall("{http://www.w3.org/2000/svg}path"):
        path = sk.Path()
        tokens = re.findall(r"[A-Za-z]|-?[0-9.]+", node.attrib["d"])
        i = 0
        while i < len(tokens):
            if tokens[i].isalpha():
                cmd = tokens[i]
                i += 1
            n = {"M": 2, "L": 2, "H": 1, "V": 1, "A": 7, "Z": 0}[cmd]
            values = list(map(float, tokens[i:i + n]))
            i += n
            if cmd == "M":
                x, y = values
                path.moveTo(x, y)
            elif cmd == "A":
                rx, ry, angle, large, sweep, x, y = values
                path.arcTo(rx, ry, angle, sk.Path.ArcSize(int(large)),
                           sk.PathDirection.kCW if sweep else sk.PathDirection.kCCW, x, y)
            elif cmd == "Z":
                path.close()
            else:
                if cmd == "H":
                    x, = values
                elif cmd == "V":
                    y, = values
                else:
                    x, y = values
                path.lineTo(x, y)
        result.append((path, node.attrib["fill"][1:]))
    return result


def mark(c, cx, cy, size, dark=True, a=1):
    c.save()
    c.translate(cx - size / 2, cy - size / 2)
    c.scale(size / 100, size / 100)
    for path, fill in vectors(dark):
        c.drawPath(path, paint(fill, a))
    c.restore()


def sculpture(c, cx, cy, size, t, entrance=1.0):
    """Orthographic camera over two independently extruded paths with moving highlights."""
    yaw = -0.28 + 0.115 * math.sin(t * 0.66) - (1 - entrance) * 0.65
    tilt = 0.33 + 0.08 * math.cos(t * 0.46)
    spin = -8 + 4 * math.sin(t * 0.5) + (1 - entrance) * 17
    sx, sy = math.cos(yaw), math.cos(tilt)
    dx, dy = math.sin(yaw), math.sin(tilt)
    c.save()
    c.translate(cx, cy + 9 * math.cos(t * 0.84))
    c.rotate(spin)
    c.scale(size / 100, size / 100)
    # Rotate each layer from the same world coordinates. Front planes stay parallel.
    for i, (path, _) in enumerate(vectors(True)):
        c.save()
        c.translate(0, (1 - entrance) * (44 if i == 0 else -55))
        c.concat(sk.Matrix.MakeAll(sx, dx * dy, 0, 0, sy, 0, 0, 0, 1))
        c.translate(-50, -50)
        wall = gradient((6, 22), (84, 60),
                        ["126474", "0C4B57", "0A3641", "157F84", "0E545F", "1A9F99"],
                        [0, 0.19, 0.47, 0.62, 0.74, 1])
        for depth in range(40, 0, -1):
            z = 0.34 * depth
            c.save()
            c.translate(dx * z, dy * z)
            c.drawPath(path, paint(wall))
            if depth in (40, 34, 28, 22, 16, 10, 4):
                c.drawPath(path, paint("82F5E7", 0.33 if depth == 40 else 0.15, 0.19))
            c.restore()
        shine = 11 * math.sin(0.8 * t) - 12 * (1 - entrance)
        colours = (["93FFF0", "40DFCB", "20ACA8", "63E4C9", "C5FFF4"] if i == 0
                   else ["E4FFFA", "BCF8EA", "70E4DC", "DBFFFA", "8BF0E0"])
        top = gradient((10 + shine, 7), (83 + shine, 74), colours, [0, 0.34, 0.57, 0.79, 1])
        c.drawPath(path, paint(top))
        c.drawPath(path, paint("EDFFFD", 0.83, 0.24))
        c.restore()
    c.restore()


@lru_cache(maxsize=5)
def backdrop(style):
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    if style == "hero":
        c.clear(colour("04171E"))
        light(c, 1560, 380, 1150, "0A545E", 0.80)
        light(c, 1460, 530, 645, "249389", 0.36)
        light(c, 760, 1070, 1050, "164743", 0.33)
    elif style == "paper":
        c.clear(colour(PAPER))
        light(c, 1600, 800, 940, "BCEBDD", 0.37)
    else:
        c.clear(colour(INK))
        light(c, 1490, 700, 1160, "0D4045", 0.57)
        light(c, 220, 60, 1060, "104148", 0.32)
    return surface.makeImageSnapshot()


def rails(c, t, center=1460, a=1.0):
    """Nested orthographic tracks behind the moving insignia."""
    c.save()
    c.translate(center, 525)
    c.rotate(-20 + 0.62 * t)
    for i in range(15):
        r = 380 + i * 27
        path = sk.Path().moveTo(-r, -1180).lineTo(-r, -85)
        path.cubicTo(-r, 105, -r + 25, 145, -r + 123, 243)
        path.lineTo(-102, r + 36)
        path.quadTo(0, r + 138, 102, r + 36)
        path.lineTo(1410, r - 1272)
        c.drawPath(path, paint(MINT, a * (0.11 if i % 4 else 0.23), 1.45 if i % 4 else 2.1))
        if i in (1, 4, 9, 12):
            tracer(c, path, (t * 0.092 + i * 0.41) % 1, LIGHT, 0.041, 2.5, 0.53 * a)
    c.restore()


def tracer(c, path, p, fill=MINT, length=0.09, width=4, a=1):
    measure = sk.PathMeasure(path, False)
    dist = measure.getLength()
    head = dist * clamp(p)
    seg = sk.Path()
    if measure.getSegment(max(0, (p - length) * dist), head, seg, True):
        c.drawPath(seg, paint(fill, a, width))


def hero(c, t, closing=False, preview=False, press=False):
    c.drawImage(backdrop("hero"), 0, 0)
    rails(c, t, 1532, 0.74)
    veil = sk.GradientShader.MakeLinear(
        [(500, 0), (1120, 0)], [colour("05191E", 0.95), colour("05191E", 0.04)]
    )
    rect(c, 500, 0, 620, H, veil)
    rect(c, 0, 0, 500, H, "05191E", 0.95)
    enter = ease(t, -0.17, 1.45)
    light(c, 1486, 878, 394, "011217", 0.82 * enter, 0.133)
    sculpture(c, 1512, 510, 702 + 62 * (1 - enter), t, enter)
    x = 115
    a = ramp(t, -0.55, 0.62)
    mark(c, x + 34, 298 + 24 * (1 - a), 72, a=a)
    label(c, x + 96, 307 + 24 * (1 - a), "CODEX PLUGIN   /   0.6.0", LIGHT, a, 26)
    headline(c, x - 5, 490, "LaneOrchestrator", 122, WHITE, t, -0.63)
    if press:
        headline(c, x, 610, "Choose who edits the code", 62, LIGHT, t)
        headline(c, x, 685, "and who checks it.", 62, LIGHT, t)
    elif not closing:
        headline(c, x, 609, "How much help does", 64, LIGHT, t, 0.54)
        headline(c, x, 685, "your coding task need?", 64, LIGHT, t, 0.66)
    else:
        headline(c, x, 602, "Start a Codex task with", 56, LIGHT, t, 0.45)
        text(c, x, 681, "$laneorchestrator", 55, MINT, ramp(t, 0.82), 400, MONO, -0.035)
    bottom = ("github.com/KarthikRamesh9149/laneorchestrator" if closing
              else "Desktop and CLI re-creations   /   78 seconds")
    if preview:
        bottom = "Desktop and CLI re-creations   /   20-second preview"
    if press:
        bottom = "One owner, parallel specialists or a fresh review."
    text(c, x, 855, bottom, 32, DIM if not press else LIGHT, ramp(t, 1.12), 400)


def frame_label(c, step, label_text, light_theme=False, example="CODEX DESKTOP RE-CREATION"):
    fg, accent = (INK, TEAL) if light_theme else (WHITE, MINT)
    mark(c, 139, 91, 58, dark=not light_theme)
    text(c, 184, 103, "LaneOrchestrator", 38, fg, track=-0.031)
    label(c, 1805, 101, example, accent, size=24, align="right")
    line(c, 115, 157, 1805, 157, fg, 0.17, 1.5)
    label(c, 115, 998, step, accent, size=24)
    line(c, 249, 989, 325, 989, accent, 0.75)
    label(c, 355, 998, label_text, accent, size=24)


def caption(c, t, title, description, light_theme=False, size=91):
    fg, shade = (INK, "36565B") if light_theme else (WHITE, "C0D3D1")
    headline(c, 110, 308, title, size, fg, t)
    text(c, 115, 396 + 28 * (1 - ease(t, 0.26)), description, 43, shade, ramp(t, 0.28), 400)


def prompt(c, t, title, lines, light_theme=False):
    """An enlarged prompt excerpt, with no invented app chrome or agent response."""
    fg, accent, bg = (INK, TEAL, "FFFFFF") if light_theme else (WHITE, MINT, "102E34")
    headline(c, 110, 322, title, 99, fg, t)
    appear = ease(t, 0.2, 0.96)
    c.save()
    c.translate(0, 82 * (1 - appear))
    rect(c, 114, 427, 1692, 393, bg, appear, 41)
    rect(c, 114, 427, 1692, 393, accent, 0.38 * appear, 41, 2)
    mark(c, 201, 528, 57, dark=not light_theme, a=appear)
    text(c, 254, 543, "$laneorchestrator", 43, accent, ramp(t, 0.40, 0.4), 400, MONO)
    total = sum(map(len, lines))
    count = int(total * clamp((t - 0.69) / 3.24))
    for j, value in enumerate(lines):
        y = 654 + j * 85
        width = text(c, 179, y, value[:max(0, count)], 55, fg, appear, 400, track=-0.017)
        if 0 <= count < len(value) or (j == 1 and count == len(value) and int(3 * t) % 2):
            if t > 0.68:
                rect(c, 185 + width, y - 48, 4, 56, accent)
        count -= len(value)
    c.restore()


def moving_point(c, path, progress, fill, r=8, a=1):
    if 0 < progress < 1:
        length = sk.PathMeasure(path, False)
        pos, _ = length.getPosTan(progress * length.getLength())
        circle(c, pos.x(), pos.y(), r * 2.1, fill, 0.16 * a)
        circle(c, pos.x(), pos.y(), r, fill, a)


def wire(c, x1, y1, x2, y2, fill, time, a=1, wide=False):
    """Parallel lanes share horizontal tangents at their endpoints."""
    d = (x2 - x1) * 0.56
    path = sk.Path().moveTo(x1, y1).cubicTo(x1 + d, y1, x2 - d, y2, x2, y2)
    c.drawPath(path, paint(fill, 0.15 * a, 18 if wide else 12))
    tracer(c, path, ramp(time, 0, 0.91), fill, 1.01, 3.4, 0.66 * a)
    phase = (time * 0.43) % 1
    if time >= 0:
        tracer(c, path, phase, fill, 0.14, 6, a)
        moving_point(c, path, phase, fill, 8, a)


def medallion(c, x, y, kind, u, fg=MINT, large=False):
    """Small hand-drawn diagram symbols, independent of any host UI."""
    a = ramp(u, 0, 0.48)
    if a <= 0:
        return
    c.save()
    c.translate(x, y)
    k = (1.32 if large else 1.0) * (0.62 + 0.38 * ease(u, 0))
    c.scale(k, k)
    circle(c, 0, 0, 64, fg, a * 0.085)
    circle(c, 0, 0, 64, fg, a * 0.52, 2)
    stroke = paint(fg, a, 4)
    if kind == "review":
        circle(c, -6, -6, 20, fg, a, 4.5)
        line(c, 10, 10, 28, 28, fg, a, 5)
        line(c, -14, -6, 2, -6, fg, a, 4)
    elif kind == "api":
        for offset in (-14, 14):
            rect(c, -27, offset - 10, 54, 20, fg, a, 5, 3.4)
            circle(c, -17, offset, 2.9, fg, a)
    elif kind == "ui":
        rect(c, -29, -23, 58, 46, fg, a, 6, 3.6)
        line(c, -29, -9, 29, -9, fg, a, 3.6)
        line(c, -10, -9, -10, 23, fg, a, 3.6)
    elif kind == "code":
        c.drawPath(sk.Path().moveTo(-16, -14).lineTo(-30, 0).lineTo(-16, 14), stroke)
        c.drawPath(sk.Path().moveTo(16, -14).lineTo(30, 0).lineTo(16, 14), stroke)
        line(c, 6, -23, -6, 23, fg, a, 3.5)
    elif kind == "filter":
        for offset, knob in ((-19, 8), (0, -10), (19, 14)):
            line(c, -27, offset, knob - 6, offset, fg, a, 3)
            circle(c, knob, offset, 5.4, fg, a, 3)
            line(c, knob + 6, offset, 27, offset, fg, a, 3)
    elif kind == "merge":
        c.drawPath(sk.Path().moveTo(-22, -20).cubicTo(3, -20, -7, 0, 15, 0), stroke)
        c.drawPath(sk.Path().moveTo(-22, 20).cubicTo(3, 20, -7, 0, 15, 0), stroke)
        circle(c, 22, 0, 7, fg, a, 3.5)
    c.restore()


def replay(c, u):
    caption(c, u, "A crash can repeat an event.",
            "What if a change takes effect before its checkpoint is saved?")
    a = ramp(u, 0.22, 0.55)
    line(c, 124, 634, 1789, 634, MINT, 0.25 * a, 4)
    progress = ramp(u, 0.64, 1.84)
    line(c, 124, 634, 124 + 1028 * progress, 634, MINT, a, 5)
    for i, (x, name) in enumerate(((295, "Read event"), (767, "Apply change"), (1572, "Save checkpoint"))):
        seen = ramp(u, 0.9 + i * 0.68, 0.30) if i < 2 else 0
        circle(c, x, 634, 23, DEEP, a)
        circle(c, x, 634, 23, MINT, a * (0.36 + 0.64 * seen), 3)
        circle(c, x, 634, 13 * seen, MINT, a)
        text(c, x, 560, name, 43, WHITE, a * (1.0 if i < 2 else 0.71), align="center")
    if 0 < progress < 1:
        circle(c, 124 + 1028 * progress, 634, 12, WHITE)
    fault = ramp(u, 2.22, 0.36)
    light(c, 1161, 634, 145, WARM, 0.21 * fault)
    for x in (1152, 1172):
        line(c, x - 11, 660, x + 11, 608, WARM, fault, 6)
    label(c, 1162, 553, "CRASH", WARM, fault, 29, "center")
    # The replay arrow returns to the same event. No successful write is depicted.
    path = (sk.Path().moveTo(1147, 679).lineTo(1147, 729)
            .quadTo(1147, 822, 1054, 822).lineTo(388, 822)
            .quadTo(295, 822, 295, 729).lineTo(295, 681))
    turn = ramp(u, 2.54, 1.11)
    tracer(c, path, turn, WARM, 1.0, 3.5, fault)
    moving_point(c, path, turn, WARM)
    for sign in (-1, 1):
        line(c, 295, 681, 295 + sign * 14, 699, WARM, ramp(u, 3.54, 0.21), 4)
    text(c, 718, 785, "Replay after reconnect", 40, WARM, ramp(u, 2.92), align="center")


def reserve(c, u):
    caption(c, u, "Reserve review before editing.",
            "In this example, the session already uses high reasoning effort.")
    a = ramp(u, 0.24)
    mark(c, 241, 685, 131, a=a)
    for i, (y, icon, title, note) in enumerate((
        (561, "code", "Recovery owner", "Check replay order, duplicates and crash recovery."),
        (812, "review", "Independent reviewer", "Keep this role separate from implementation."),
    )):
        v = u - 0.48 - (1 - i) * 0.46
        wire(c, 333, 685, 645, y, MINT, v, a, wide=True)
        medallion(c, 710, y, icon, v + 0.08)
        shift = 37 * (1 - ease(v, 0.20))
        text(c, 830 + shift, y - 8, title, 58, WHITE, ramp(v, 0.2))
        text(c, 830 + shift, y + 55, note, 37, "C0D3D1", ramp(v, 0.33), 400)


def final_review(c, u):
    caption(c, u, "Review the exact change.",
            "If the diff changes, run the checks and get a fresh review.")
    for i, note in enumerate(("Original requirements", "Verified diff + SHA-256", "Test evidence")):
        v = u - 0.29 - 0.21 * i
        y = 538 + 140 * i
        a = ramp(v, 0)
        label(c, 119, y + 7, f"0{i + 1}", MINT, a, 25)
        text(c, 211, y + 16, note, 45, WHITE, a)
        wire(c, 763, y, 1140, 678, MINT, v - 0.1, a)
        circle(c, 762, y, 8, MINT, a)
    medallion(c, 1225, 678, "review", u - 0.74, large=True)
    text(c, 1354, 665, "Independent", 56, WHITE, ramp(u, 0.99))
    text(c, 1354, 733, "reviewer", 56, MINT, ramp(u, 1.12))


def transition(c, v, duration, previous, current):
    """Move between related diagrams inside one uninterrupted scene."""
    if v < 0:
        previous()
    elif v >= duration:
        current()
    else:
        # Separate fades avoid superimposing two paragraphs at a cut.
        if v < duration * 0.45:
            draw = previous
            alpha = 1 - ramp(v, 0, duration * 0.45)
            shift = -44 * (1 - alpha)
        else:
            draw = current
            alpha = ramp(v, duration * 0.45, duration * 0.55)
            shift = 42 * (1 - alpha)
        bounds = sk.Rect.MakeXYWH(0, 164, W, 794)
        c.saveLayerAlpha(bounds, round(alpha * 255))
        c.clipRect(bounds)
        c.translate(0, shift)
        draw()
        c.restore()


def recovery(c, t):
    c.drawImage(backdrop("ink"), 0, 0)
    frame_label(c, "01 / 03", "INDEPENDENT REVIEW")
    def request():
        prompt(c, t, "Protect the checkpoint.", (
            "Fix stream recovery after reconnects.",
            "Prevent duplicate events and checkpoint gaps.",
        ))
    if t < 10.5:
        transition(c, t - 5.57, 0.69, request, lambda: replay(c, t - 5.57))
    elif t < 16.4:
        transition(c, t - 10.5, 0.72, lambda: replay(c, t - 5.57), lambda: reserve(c, t - 10.5))
    else:
        transition(c, t - 16.4, 0.72, lambda: reserve(c, t - 10.5), lambda: final_review(c, t - 16.4))


def specialists(c, t):
    c.drawImage(backdrop("paper"), 0, 0)
    frame_label(c, "02 / 03", "PARALLEL SPECIALISTS", True)
    def request():
        prompt(c, t, "One filter. Two specialists.", (
            "Add a filter to the reports page.",
            "Handle invalid values and empty results.",
        ), True)
    transition(c, t - 5.95, 0.7, request, lambda: branches(c, t - 5.95))


def branches(c, u):
    def start():
        caption(c, u, "Agree on the contract first.",
                "Route once. Give each specialist only its assigned files and checks.", True)

    def end():
        caption(c, u - 7.17, "Check both sides together.",
                "The coordinator tests invalid filters and empty results across the API and UI.", True)

    transition(c, u - 7.17, 0.70, start, end)
    slide = ramp(u, 7.19, 1.55)
    c.save()
    c.translate(-720 * slide, 0)
    medallion(c, 206, 680, "filter", u - 0.12, TEAL, True)
    text(c, 332, 672, "Filter", 54, INK, ramp(u, 0.3))
    text(c, 332, 730, "contract", 54, TEAL, ramp(u, 0.4))
    for i, (kind, title, file, check) in enumerate((
        ("api", "API specialist", "src/filters.py", "Reject invalid values."),
        ("ui", "UI specialist", "src/filter.ts", "Show an empty state."),
    )):
        v = u - 0.50 - 0.26 * i
        a = ramp(v, 0.15)
        y = 561 + 243 * i
        wire(c, 571, 680, 887, y, TEAL, v, a, wide=True)
        medallion(c, 953, y, kind, v, TEAL)
        text(c, 1060, y - 36, title, 53, INK, a)
        text(c, 1060, y + 22, file, 36, TEAL, ramp(v, 0.53), 400, MONO)
        text(c, 1060, y + 78, check, 39, "375960", ramp(v, 0.79), 400)
        if slide:
            wire(c, 1559, y, 1865, 680, TEAL, v - 6.8, slide, wide=True)
            circle(c, 1559, y, 7, TEAL, slide)
    if slide:
        medallion(c, 1949, 680, "merge", u - 7.48, TEAL, True)
        text(c, 2085, 675, "Integration", 57, INK, slide)
        text(c, 2085, 741, "check", 57, TEAL, slide)
    c.restore()


COMMAND = (
    "python3 -m laneorchestrator orchestrate --v3 --brief",
    "  --objective 'Fix the README heading' --known-area",
    "  --acceptance-criteria --files 1 --risk-assessment low",
    "  --mode economy",
)
BRIEF = (
    "v3 direct | economy | Confirm write authority before editing |",
    "check scope, representative case, failure case",
)


def terminal(c, u):
    headline(c, 110, 304, "One typo. One owner.", 97, WHITE, u)
    a = ramp(u, 0.21, 0.55)
    y0 = 385 + 72 * (1 - ease(u, 0.14))
    rect(c, 113, y0, 1694, 488, "041315", a, 29)
    rect(c, 113, y0, 1694, 488, MINT, 0.27 * a, 29, 2)
    text(c, 168, y0 + 83, "$", 38, MINT, a, 400, MONO)
    count = int(clamp((u - 0.75) / 4.42) * (sum(map(len, COMMAND)) + 6))
    for j, value in enumerate(COMMAND):
        value += " \\" if j < 3 else ""
        y = y0 + 83 + 59 * j
        width = text(c, 213, y, value[:max(0, count)], 38, MINT if j == 3 else WHITE, a, 400, MONO)
        if 0 <= count < len(value) and u >= 0.6:
            rect(c, 216 + width, y - 32, 4, 40, MINT, a)
        count -= len(value)
    line(c, 170, y0 + 308, 1744, y0 + 308, MINT, a * 0.2, 1.5)
    for i, line_text in enumerate(BRIEF):
        text(c, 170, y0 + 373 + i * 56, line_text, 37, LIGHT, ramp(u, 5.32 + i * 0.11, 0.31),
             400, MONO)


def diff(c, u):
    caption(c, u, "Check the one-line change.",
            "Once authorised, the current owner can fix the heading directly.")
    a = ramp(u, 0.31, 0.5)
    label(c, 121, 527, "EXAMPLE DIFF   /   README.md", MINT, a, 27)
    for j, (source, tone) in enumerate((("-  ## Instalation", WARM), ("+  ## Installation", MINT))):
        v = u - 0.57 - j * 0.56
        y = 574 + j * 128
        rect(c, 115, y, 1688 * ease(v, 0, 1.03), 113, tone, 0.086, 13)
        text(c, 158, y + 76, source, 54, tone, ramp(v, 0.16), 400, MONO)


def direct(c, t):
    c.drawImage(backdrop("ink"), 0, 0)
    frame_label(c, "03 / 03", "DIRECT WORK", example="CLI RE-CREATION")
    transition(c, t - 9.26, 0.68, lambda: terminal(c, t), lambda: diff(c, t - 9.26))


def settings(c, t):
    c.drawImage(backdrop("paper"), 0, 0)
    frame_label(c, "--mode", "CURRENT TASK", True, "OPERATING MODES")
    caption(c, t, "Choose a priority for this task.",
            "Workers inherit your model and reasoning effort by default.", True)
    # These four names are choices, not a sequence of inferred host settings.
    p = ease(t, 0.46, 2.35)
    line(c, 116, 617, 116 + 1688 * p, 617, TEAL, 0.43, 2)
    for i, (x, name) in enumerate(((243, "Auto"), (704, "Economy"), (1191, "Quality"), (1646, "Fast"))):
        v = t - 0.48 - i * 0.31
        a = ramp(v, 0)
        circle(c, x, 617, 11 * a, TEAL)
        circle(c, x, 617, 24 * a, TEAL, 0.32 * a, 2)
        text(c, x, 552 + (1 - ease(v, 0)) * 38, name, 62, INK, a, align="center")
        text(c, x, 697, "--mode " + name.lower(), 33, TEAL, a, 400, MONO, align="center")
    rule = "You give permission for model and effort changes separately."
    text(c, 115, 866 + 33 * (1 - ease(t, 2.58)), rule, 47, TEAL, ramp(t, 2.58))


def closing(c, t):
    hero(c, t, closing=True)


SEQUENCES = ((0, hero), (5.6, recovery), (28.0, specialists), (48.2, direct),
             (63.4, settings), (71.5, closing))
STILLS = (3.2, 10.25, 15.55, 20.50, 25.71, 32.82, 38.61, 45.95, 55.79, 61.52, 68.75, 75.62)


def film_frame(c, t):
    i = max(i for i, (start, _) in enumerate(SEQUENCES) if t >= start)
    start, draw = SEQUENCES[i]
    u = t - start
    if i == 0 or u >= 0.82:
        draw(c, u)
        return
    before, previous = SEQUENCES[i - 1]
    previous(c, t - before)
    x = mix(-140, W + 650, ramp(u, 0, 0.82))
    wipe = sk.Path().moveTo(-990, 0).lineTo(x, 0).lineTo(x - 480, H).lineTo(-990, H).close()
    c.save()
    c.clipPath(wipe, True)
    draw(c, u)
    c.restore()
    for dx, width, tone in ((0, 96, TEAL), (-57, 21, MINT), (-79, 5, MINT)):
        line(c, x + dx + 48, -108, x + dx - 528, H + 108, tone, 1, width)


def render(t, width=W, height=H):
    surface = sk.Surface(width, height)
    c = surface.getCanvas()
    c.scale(width / W, height / H)
    film_frame(c, t)
    return surface.makeImageSnapshot()


def rgb(snapshot):
    return Image.frombytes("RGBA", (snapshot.width(), snapshot.height()),
                           snapshot.tobytes(), "raw", NATIVE_PIXELS).convert("RGB")


NATIVE_PIXELS = "RGBA" if sk.ColorType.kN32_ColorType == sk.ColorType.kRGBA_8888_ColorType else "BGRA"


def encode(output, ffmpeg=None, crf=18):
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        str(ffmpeg), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", NATIVE_PIXELS.lower(), "-s:v", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-threads", "4",
        "-vf", "scale=out_color_matrix=bt709,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-colorspace", "bt709", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        try:
            for k in range(FPS * LENGTH):
                if k % (FPS * 10) == 0:
                    print(f"Rendering {k // FPS} / {LENGTH} s", flush=True)
                ff.stdin.write(render(k / FPS).tobytes())
        finally:
            ff.stdin.close()
        if ff.wait():
            raise RuntimeError("Video encoder failed")


def brand(out):
    """Export clean RGBA PNGs directly from the two SVG sources."""
    import resvg_py

    for variant in ("", "-dark"):
        svg = ROOT / "assets" / f"logo{variant}.svg"
        for name, n in (("logo", 512), ("icon", 128), ("master", 2048)):
            data = resvg_py.svg_to_bytes(svg_path=str(svg), width=n * 4, height=n * 4,
                                         skip_system_fonts=True)
            with Image.open(io.BytesIO(data)) as source:
                art = source.resize((n, n), Image.Resampling.LANCZOS)
                art.save(out / f"{name}{variant}.png", optimize=True)


# Time in the feature film and display duration in centiseconds. Hold long enough
# to read the three examples and animate the handoff and the CLI within 1 MiB.
TEASER = (
    (3.20, 175), (10.21, 200), (20.50, 190), (25.71, 180), (32.82, 150), (38.61, 175),
    (41.19, 14), (41.74, 14), (41.92, 14), (42.10, 14), (42.28, 14), (42.46, 14),
    (42.75, 148), (50.15, 34), (51.38, 34), (52.54, 34), (55.79, 205), (61.52, 128),
    (68.75, 160), (75.62, 103),
)


def teaser(output):
    first = sk.Surface(1200, 675)
    c = first.getCanvas()
    c.scale(1200 / W, 675 / H)
    hero(c, TEASER[0][0], preview=True)
    frames = [rgb(first.makeImageSnapshot())]
    frames.extend(rgb(render(t, 1200, 675)) for t, _ in TEASER[1:])
    # Shared diagram colours allow unchanged regions to survive GIF delta encoding.
    sheet = Image.new("RGB", (500, len(frames) * 280))
    for i, frame in enumerate(frames):
        sheet.paste(frame.resize((500, 280), Image.Resampling.NEAREST), (0, i * 280))
    palette = sheet.quantize(colors=120)
    images = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    for colours in (224, 180, 144):
        for j in (0, len(frames) - 1):
            images[j] = frames[j].quantize(colors=colours, dither=Image.Dither.NONE)
        images[0].save(output, save_all=True, append_images=images[1:], loop=0, disposal=1,
                       optimize=True, duration=[10 * cs for _, cs in TEASER])
        if output.stat().st_size <= 1_048_576:
            return
    raise ValueError("Preview exceeds the release limit")


def press_shot(w, h, shot):
    surface = sk.Surface(w, h)
    c = surface.getCanvas()
    scale = max(w / W, h / H)
    c.translate((w - W * scale) / 2, (h - H * scale) / 2)
    c.scale(scale, scale)
    if shot == 1:
        hero(c, 3.2, press=True)
    else:
        film_frame(c, {2: 25.71, 3: 38.61, 4: 55.79, 5: 68.75}[shot])
    return rgb(surface.makeImageSnapshot())


def press(out):
    press_shot(1280, 640, 1).save(out / "github-social.png")
    for shot in range(1, 6):
        art = press_shot(2540, 1520, shot)
        art.save(out / f"product-hunt-{shot:02}-2x.png")
        art.resize((1270, 760), Image.Resampling.LANCZOS).save(out / f"product-hunt-{shot:02}.png")
    surface = sk.Surface(1024, 1024)
    c = surface.getCanvas()
    c.clear(colour(INK))
    mark(c, 512, 512, 823)
    icon = rgb(surface.makeImageSnapshot())
    icon.save(out / "product-hunt-icon-1024.png")
    icon.resize((240, 240), Image.Resampling.LANCZOS).save(out / "product-hunt-icon.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="External production directory")
    parser.add_argument("--target", default="preview", choices=(
        "all", "preview", "film", "poster", "gif", "brand", "press",
    ))
    parser.add_argument("--ffmpeg", type=Path, help="Override the optional imageio-ffmpeg binary")
    parser.add_argument("--crf", type=int, default=18, choices=range(12, 29))
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    targets = [args.target] if args.target != "all" else ["brand", "preview", "poster", "gif", "press", "film"]
    if "brand" in targets:
        brand(out)
    if "poster" in targets:
        rgb(render(STILLS[0])).save(out / (BASE + ".png"), optimize=True)
    if "preview" in targets:
        for i, t in enumerate(STILLS):
            rgb(render(t)).save(out / f"scene-{i + 1:02}.png")
    if "press" in targets:
        press(out)
    if "gif" in targets:
        teaser(out / (BASE + ".gif"))
    if "film" in targets:
        encode(out / (BASE + ".mp4"), args.ffmpeg, args.crf)


if __name__ == "__main__":
    main()
