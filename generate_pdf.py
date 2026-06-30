#!/usr/bin/env python3
"""
Generate the Step 1 design PDF using macOS's built-in webkit print engine.
Falls back to a pure-Python reportlab approach if webkit is unavailable.
"""
import subprocess
import os
import sys

HTML_FILE = os.path.join(os.path.dirname(__file__), "design_doc.html")
PDF_FILE  = os.path.join(os.path.dirname(__file__), "ParneetKaur_parneetkaur_Eightfold.pdf")

def try_webkit():
    """Use macOS's cupsfilter / safari headless print approach."""
    # Try wkhtmltopdf first (if installed)
    try:
        result = subprocess.run(
            ["wkhtmltopdf",
             "--page-size", "A4",
             "--margin-top", "0mm", "--margin-bottom", "0mm",
             "--margin-left", "0mm", "--margin-right", "0mm",
             "--enable-local-file-access",
             HTML_FILE, PDF_FILE],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return False

def try_chrome():
    """Use headless Chrome/Chromium if available."""
    chrome_paths = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "google-chrome", "chromium",
    ]
    for chrome in chrome_paths:
        try:
            result = subprocess.run(
                [chrome,
                 "--headless=new",
                 "--disable-gpu",
                 "--print-to-pdf=" + PDF_FILE,
                 "--print-to-pdf-no-header",
                 "--no-margins",
                 "--landscape",
                 "file://" + HTML_FILE],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0 and os.path.exists(PDF_FILE):
                return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return False

def try_cupsfilter():
    """macOS built-in cupsfilter HTML→PDF (system-level)."""
    try:
        result = subprocess.run(
            ["cupsfilter", "-o", "media=A4", HTML_FILE],
            capture_output=True, timeout=30
        )
        if result.returncode == 0 and result.stdout:
            with open(PDF_FILE, "wb") as f:
                f.write(result.stdout)
            return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return False

if __name__ == "__main__":
    print("Generating Step 1 Design PDF...")
    print(f"  Source : {HTML_FILE}")
    print(f"  Output : {PDF_FILE}")

    if try_webkit():
        print(f"\n✓ PDF generated via wkhtmltopdf → {PDF_FILE}")
    elif try_chrome():
        print(f"\n✓ PDF generated via Chrome headless → {PDF_FILE}")
    elif try_cupsfilter():
        print(f"\n✓ PDF generated via cupsfilter → {PDF_FILE}")
    else:
        print("\n⚠  No headless PDF engine found (wkhtmltopdf / Chrome / cupsfilter).")
        print("   Please open design_doc.html in any browser and print → Save as PDF.")
        print(f"   Name the saved file: ParneetKaur_parneetkaur_Eightfold.pdf")
        sys.exit(1)

    if os.path.exists(PDF_FILE):
        size_kb = os.path.getsize(PDF_FILE) / 1024
        print(f"   File size: {size_kb:.1f} KB")
