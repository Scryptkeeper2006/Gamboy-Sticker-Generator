#!/usr/bin/env python3
"""
GBC Sticker Generator
Generates Game Boy Color cartridge label reference sheets with
gray side bands and an L-bracket scale ruler (left + bottom only).
"""

from __future__ import annotations

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageFont, ImageTk

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DPI           = 300
PX_PER_INCH   = DPI
PX_PER_MM     = DPI / 25.4
PX_PER_CM     = DPI / 2.54

# Total printed label size (the full physical label including both gray bands)
LABEL_W_MM    = 42.0
LABEL_H_MM    = 37.0

# Gray side band width (each side)
BAND_W_MM     = 6.0
BAND_W        = int(round(BAND_W_MM * PX_PER_MM))
BAND_COLOR    = (183, 186, 200)          # blue-gray matching original scans

# Sticker art area (derived — the space between the two bands)
ART_W_MM      = LABEL_W_MM - 2 * BAND_W_MM   # 30.0 mm
ART_H_MM      = LABEL_H_MM                    # 37.0 mm
ART_W_PX      = int(round(ART_W_MM * PX_PER_MM))
ART_H_PX      = int(round(ART_H_MM * PX_PER_MM))

# Outer canvas padding
PAD_TOP       = int(6  * PX_PER_MM)
PAD_RIGHT     = int(6  * PX_PER_MM)
PAD_BOTTOM    = int(22 * PX_PER_MM)     # room for ruler ticks + labels below
PAD_LEFT      = int(22 * PX_PER_MM)     # room for ruler ticks + labels left

# Ruler geometry
RULER_OFFSET  = int(4  * PX_PER_MM)     # gap between label edge and ruler line
TICK_LEN      = int(3  * PX_PER_MM)     # length of each tick mark
LABEL_GAP     = int(1.5 * PX_PER_MM)    # gap between tick end and text

WHITE         = (255, 255, 255)
BLACK         = (  0,   0,   0)
BAND_TEXT_COL = ( 50,  50,  50)
RULER_COL     = (  0,   0,   0)


# ---------------------------------------------------------------------------
# Font helper  (Windows Arial -> DejaVu -> built-in fallback)
# ---------------------------------------------------------------------------
def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    candidates = (
        ["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"]
        if bold else
        ["arial.ttf",   "Arial.ttf",      "DejaVuSans.ttf"]
    )
    for name in candidates:
        for base in (win_fonts, ""):
            try:
                return ImageFont.truetype(
                    os.path.join(base, name) if base else name, size)
            except (OSError, IOError):
                pass
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Gray band text helper
# ---------------------------------------------------------------------------
def _band_text(canvas: Image.Image, text: str, font,
               bx: int, by: int, bw: int, bh: int,
               y_frac: float, clockwise: bool = False) -> None:
    """
    Stamp text rotated into a (bw x bh) band at canvas position (bx, by).

    clockwise=False  -> 90 deg CCW  -> text reads bottom-to-top  (left band)
    clockwise=True   -> 90 deg CW   -> text reads top-to-bottom  (right band)

    y_frac: 0.0 = text centred at top of band, 1.0 = centred at bottom.
    """
    tmp = Image.new("RGBA", (bh, bw), (0, 0, 0, 0))
    d   = ImageDraw.Draw(tmp)
    bb  = d.textbbox((0, 0), text, font=font)
    tw  = bb[2] - bb[0]
    th  = bb[3] - bb[1]
    # For CCW rotation (+90°): pixel at x in tmp ends up at y = (bh-1-x) in
    # the rotated band, so to place text at y_frac from the TOP we need
    # tx = (1 - y_frac) * bh.  CW rotation (-90°): y = tx directly.
    if clockwise:
        tx = max(4, min(int(y_frac * bh) - tw // 2, bh - tw - 4))
    else:
        tx = max(4, min(int((1.0 - y_frac) * bh) - tw // 2, bh - tw - 4))
    ty  = (bw - th) // 2
    d.text((tx, ty), text, fill=BAND_TEXT_COL + (255,), font=font)
    angle   = -90 if clockwise else 90
    rotated = tmp.rotate(angle, expand=True)
    canvas.paste(rotated, (bx, by), rotated)


# ---------------------------------------------------------------------------
# L-bracket ruler  (left + bottom only, matching original format)
# ---------------------------------------------------------------------------
def _draw_ruler(draw: ImageDraw.ImageDraw, sf,
                lx: int, ly: int, lw: int, lh: int) -> None:
    """
    Draw an L-bracket ruler just outside the label.
    Origin corner = bottom-left of label.
    Annotates "1inch" and "2cm" on both axes.
    """
    lw2 = 2

    rx = lx - RULER_OFFSET
    ry = ly + lh + RULER_OFFSET

    r = 4
    draw.ellipse([rx - r, ry - r, rx + r, ry + r], fill=RULER_COL)
    draw.line([(rx, ry), (rx, ly)], fill=RULER_COL, width=lw2)
    draw.line([(rx, ry), (lx + lw, ry)], fill=RULER_COL, width=lw2)

    def tsize(t: str):
        bb = draw.textbbox((0, 0), t, font=sf)
        return bb[2] - bb[0], bb[3] - bb[1]

    # Vertical ticks — measured UPWARD from the corner dot (ry)
    for dist_px, label in [
        (int(PX_PER_INCH),   "1inch"),
        (int(2 * PX_PER_CM), "2cm"),
    ]:
        ty = ry - dist_px
        if ty < ly:
            continue
        draw.line([(rx - TICK_LEN, ty), (rx, ty)], fill=RULER_COL, width=lw2)
        tw, th = tsize(label)
        draw.text(
            (rx - TICK_LEN - LABEL_GAP - tw, ty - th // 2),
            label, fill=RULER_COL, font=sf,
        )

    # Horizontal ticks — measured RIGHTWARD from the corner dot (rx)
    for dist_px, label in [
        (int(PX_PER_INCH),   "1inch"),
        (int(2 * PX_PER_CM), "2cm"),
    ]:
        tx = rx + dist_px
        if tx > lx + lw:
            continue
        draw.line([(tx, ry), (tx, ry + TICK_LEN)], fill=RULER_COL, width=lw2)
        tw, th = tsize(label)
        draw.text(
            (tx - tw // 2, ry + TICK_LEN + LABEL_GAP),
            label, fill=RULER_COL, font=sf,
        )


# ---------------------------------------------------------------------------
# Core image builder
# ---------------------------------------------------------------------------
def build_label_image(
    sticker_path:  str,
    text_left_top: str,
    text_left_bot: str,
    text_right:    str,
    game_title:    str,
    region:        str,
    product_code:  str,
    date_str:      str,
) -> Image.Image:

    # ── Load and auto-scale sticker art to target physical dimensions ────
    sticker = Image.open(sticker_path).convert("RGBA")
    if sticker.size != (ART_W_PX, ART_H_PX):
        sticker = sticker.resize((ART_W_PX, ART_H_PX), Image.LANCZOS)
    sw, sh  = sticker.size   # now guaranteed == ART_W_PX, ART_H_PX

    label_w = BAND_W + sw + BAND_W
    label_h = sh

    total_w = PAD_LEFT  + label_w + PAD_RIGHT
    total_h = PAD_TOP   + label_h + PAD_BOTTOM

    # ── Build label (plain rectangle — corners punched manually at print) ─
    label = Image.new("RGBA", (label_w, label_h), BAND_COLOR + (255,))
    ldraw = ImageDraw.Draw(label)

    # Sticker art (centered between the two bands)
    label.paste(sticker, (BAND_W, 0), sticker)

    # Thin outline around the whole label
    ldraw.rectangle([0, 0, label_w - 1, label_h - 1],
                    outline=BLACK + (255,), width=2)

    # Band text (coordinates relative to the label origin)
    bf = _font(int(0.082 * PX_PER_INCH))
    if text_left_top:
        _band_text(label, text_left_top, bf,
                   0, 0, BAND_W, label_h, y_frac=0.25, clockwise=True)
    if text_left_bot:
        _band_text(label, text_left_bot, bf,
                   0, 0, BAND_W, label_h, y_frac=0.72, clockwise=True)
    if text_right:
        _band_text(label, text_right, bf,
                   BAND_W + sw, 0, BAND_W, label_h, y_frac=0.50, clockwise=False)

    # ── Composite onto white canvas ────────────────────────────────────────
    canvas = Image.new("RGB", (total_w, total_h), WHITE)
    draw   = ImageDraw.Draw(canvas)
    lx, ly = PAD_LEFT, PAD_TOP
    canvas.paste(label, (lx, ly), label)

    sf = _font(int(0.082 * PX_PER_INCH))
    _draw_ruler(draw, sf, lx, ly, label_w, label_h)

    nf   = _font(int(0.062 * PX_PER_INCH))
    note = (
        f"{game_title}  |  GBC-Sticker()  {region}({product_code})"
        f"  {date_str}  |  {DPI} DPI 1:1"
    )
    bb   = draw.textbbox((0, 0), note, font=nf)
    draw.text(
        (total_w - PAD_RIGHT - (bb[2] - bb[0]),
         total_h - PAD_BOTTOM // 2 - (bb[3] - bb[1]) // 2),
        note, fill=(160, 160, 160), font=nf,
    )

    return canvas.convert("RGB")


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("GBC Sticker Generator")
        self.minsize(960, 600)
        self.resizable(True, True)
        self._img:    Image.Image | None = None
        self._tk_img: ImageTk.PhotoImage | None = None
        self._build()

    def _build(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        left = ttk.Frame(self, padding=10)
        left.grid(row=0, column=0, sticky="ns")

        frm = ttk.LabelFrame(left, text=" Label Settings ", padding=10)
        frm.pack(fill="x")
        frm.columnconfigure(1, weight=1)

        self.v: dict[str, tk.StringVar] = {
            k: tk.StringVar(value=val)
            for k, val in {
                "img":      "",
                "title":    "GameTitle",
                "region":   "EUR",
                "code":     "DMG-XXXX-XXX",
                "date":     "20260509",
                "left_top": "",
                "left_bot": "MADE IN JAPAN",
                "right":    "THIS SIDE OUT",
            }.items()
        }

        imgrow = ttk.Frame(frm)
        imgrow.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        ttk.Label(imgrow, text="Image:").pack(side="left")
        ttk.Entry(imgrow, textvariable=self.v["img"], width=22).pack(
            side="left", padx=4, expand=True, fill="x")
        ttk.Button(imgrow, text="Browse...", command=self._browse).pack(side="left")

        def _row(label: str, key: str, row: int,
                 opts=None) -> None:
            ttk.Label(frm, text=label).grid(
                row=row, column=0, sticky="w", pady=3)
            if opts:
                ttk.Combobox(frm, textvariable=self.v[key], values=opts,
                             width=26, state="readonly").grid(
                    row=row, column=1, sticky="ew", padx=(6, 0))
            else:
                ttk.Entry(frm, textvariable=self.v[key], width=28).grid(
                    row=row, column=1, sticky="ew", padx=(6, 0))

        _row("Game Title:",      "title",  1)
        _row("Region:",          "region", 2, ["EUR", "USA", "JPN", "AUS"])
        _row("Product Code:",    "code",   3)
        _row("Date (YYYYMMDD):", "date",   4)

        ttk.Separator(frm, orient="horizontal").grid(
            row=5, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Label(frm, text="Gray Band Text",
                  font=("TkDefaultFont", 9, "bold")).grid(
            row=6, column=0, columnspan=2, sticky="w")

        _row("Left (top):",    "left_top", 7)
        _row("Left (bottom):", "left_bot", 8)
        _row("Right band:",    "right",    9)

        ttk.Label(
            frm,
            text="Left (top) auto-fills from Product Code if blank.",
            foreground="gray", font=("TkDefaultFont", 8),
        ).grid(row=10, column=0, columnspan=2, sticky="w", pady=(4, 0))

        btns = ttk.Frame(left)
        btns.pack(pady=12)
        ttk.Button(btns, text="Preview",    command=self._preview, width=13).pack(
            side="left", padx=4)
        ttk.Button(btns, text="Save Image", command=self._save,    width=13).pack(
            side="left", padx=4)
        ttk.Button(btns, text="Print…",     command=self._print,   width=13).pack(
            side="left", padx=4)

        right = ttk.Frame(self, padding=(0, 10, 10, 10))
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(right, bg="#5a5a5a", cursor="crosshair")
        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._canvas.bind("<Configure>", lambda _: self._redraw())

    def _browse(self) -> None:
        p = filedialog.askopenfilename(
            title="Select sticker image",
            filetypes=[
                ("Images", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"),
                ("All files", "*.*"),
            ],
        )
        if p:
            self.v["img"].set(p)

    def _make_image(self) -> Image.Image | None:
        path = self.v["img"].get()
        if not path or not os.path.isfile(path):
            messagebox.showerror("No image", "Please select a valid sticker image.")
            return None
        left_top = self.v["left_top"].get() or self.v["code"].get()
        try:
            return build_label_image(
                sticker_path  = path,
                text_left_top = left_top,
                text_left_bot = self.v["left_bot"].get(),
                text_right    = self.v["right"].get(),
                game_title    = self.v["title"].get(),
                region        = self.v["region"].get(),
                product_code  = self.v["code"].get(),
                date_str      = self.v["date"].get(),
            )
        except Exception as exc:
            messagebox.showerror("Generation Error", str(exc))
            return None

    def _preview(self) -> None:
        img = self._make_image()
        if img is None:
            return
        self._img = img
        self._redraw()

    def _redraw(self) -> None:
        if self._img is None:
            return
        cw = self._canvas.winfo_width()  or 600
        ch = self._canvas.winfo_height() or 600
        thumb = self._img.copy()
        thumb.thumbnail((cw, ch), Image.LANCZOS)
        self._tk_img = ImageTk.PhotoImage(thumb)
        self._canvas.delete("all")
        self._canvas.create_image(cw // 2, ch // 2,
                                   anchor="center", image=self._tk_img)

    def _save(self) -> None:
        if self._img is None:
            img = self._make_image()
            if img is None:
                return
            self._img = img

        title  = re.sub(r"[^A-Za-z0-9\-]", "",
                        self.v["title"].get().replace(" ", ""))
        region = self.v["region"].get()
        code   = self.v["code"].get()
        date   = self.v["date"].get()
        fname  = f"{title}_GBC-Sticker()_{region}({code})_{date}.jpg"

        path = filedialog.asksaveasfilename(
            title="Save label sheet",
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png")],
            initialfile=fname,
        )
        if not path:
            return

        fmt    = "PNG" if path.lower().endswith(".png") else "JPEG"
        kw: dict = {"dpi": (DPI, DPI)}
        if fmt == "JPEG":
            kw["quality"] = 95
        self._img.save(path, format=fmt, **kw)
        messagebox.showinfo("Saved", f"Image saved to:\n{path}")

    def _print(self) -> None:
        if self._img is None:
            img = self._make_image()
            if img is None:
                return
            self._img = img

        try:
            import win32print
            import win32ui
            from PIL import ImageWin
        except ImportError:
            messagebox.showerror(
                "Print Error",
                "Printing requires pywin32.\n"
                "Install it with:\n  pip install pywin32",
            )
            return

        printer_name = win32print.GetDefaultPrinter()

        # Ask Windows to show the standard print dialog
        pdc = win32ui.CreateDC()
        pdc.CreatePrinterDC(printer_name)

        # Printer resolution and printable area in printer pixels
        printer_dpi_x = pdc.GetDeviceCaps(88)   # LOGPIXELSX
        printer_dpi_y = pdc.GetDeviceCaps(90)   # LOGPIXELSY
        page_w_px     = pdc.GetDeviceCaps(110)  # HORZRES (printable width)
        page_h_px     = pdc.GetDeviceCaps(111)  # VERTRES (printable height)

        # Map image pixels (at DPI=300) to printer pixels so it prints 1:1
        img_w, img_h  = self._img.size
        print_w       = int(img_w * printer_dpi_x / DPI)
        print_h       = int(img_h * printer_dpi_y / DPI)

        # Centre on the printable area
        x0 = max(0, (page_w_px - print_w) // 2)
        y0 = max(0, (page_h_px - print_h) // 2)

        try:
            pdc.StartDoc("GBC Sticker Label")
            pdc.StartPage()
            dib = ImageWin.Dib(self._img)
            dib.draw(pdc.GetHandleOutput(),
                     (x0, y0, x0 + print_w, y0 + print_h))
            pdc.EndPage()
            pdc.EndDoc()
        except Exception as exc:
            messagebox.showerror("Print Error", str(exc))
        finally:
            pdc.DeleteDC()


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app = App()
    app.mainloop()
