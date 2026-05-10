# Game Boy Color Sticker Generator

A Python desktop application that generates print-ready Game Boy Color cartridge replacement label sheets — matching the format and dimensions of original GBC labels — complete with gray side bands, rotated band text, and an L-bracket scale ruler.

---

## Features

- **Accurate physical dimensions** — Labels are generated at exactly 42 mm × 37 mm (the size of an original GBC cartridge label), at 300 DPI.
- **Gray side bands** — 6 mm bands on each side with rotated text, matching original label scans.
- **Auto-scaled artwork** — Source images are automatically resized to fill the 30 mm × 37 mm art area between the bands.
- **L-bracket scale ruler** — Printed alongside the label with accurate 1-inch and 2 cm tick marks so you can verify scale before cutting.
- **1:1 print output** — Uses Windows GDI printing to render the sheet at exact physical size regardless of printer DPI.
- **Save as PNG/JPEG** — Exports with embedded 300 DPI metadata and an auto-generated filename based on the game title.

---

## Requirements

- **Windows** (required for the Print button — uses Win32 GDI)
- **Python 3.10+**
- **Pillow** >= 10.0.0
- **pywin32** >= 306

Install dependencies into a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

---

## Usage

```powershell
.venv\Scripts\python.exe gbc_sticker_generator.py
```

### GUI Fields

| Field | Description |
|---|---|
| Image | Path to the source artwork (JPG, PNG, etc.) |
| Game Title | Used in the output filename |
| Region | EUR / USA / JPN / AUS dropdown |
| Product Code | Printed in the top section of the left band |
| Date | Printed below the product code |
| Left band top | Text for the upper portion of the left band |
| Left band bottom | Text for the lower portion of the left band |
| Right band | Text centered in the right band |

### Buttons

- **Preview** — Renders a preview in the right panel.
- **Save Image** — Saves a PNG or JPEG at 300 DPI to your chosen location.
- **Print…** — Sends the sheet to your Windows printer at 1:1 physical scale, centred on the page.

---

## Label Specifications

| Property | Value |
|---|---|
| Total label size | 42 mm × 37 mm |
| Side band width (each) | 6 mm |
| Art area | 30 mm × 37 mm |
| Output resolution | 300 DPI |
| Corner style | Square (use a corner punch after cutting) |

---

## Project Structure

```
Gameboy Sticker Generator/
├── gbc_sticker_generator.py   # Main application
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── input example.jpg          # Sample source artwork
```

---

## Tips

- Use **card stock** or **sticker paper** for best results.
- After printing, use a **corner punch** to round the corners to match the original label profile.
- Cut along the label outline, then verify scale against the **L-bracket ruler** — the 1-inch mark should be exactly 1 inch from the corner dot, and the 2 cm mark should be exactly 2 cm.
