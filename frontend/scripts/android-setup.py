"""CI uchun: `npx cap add android` dan keyin ikonka, rang va imzo sozlamalarini qo'llaydi.
Ishlatish (frontend/ papkasidan): python3 scripts/android-setup.py
"""
import re
from pathlib import Path
from PIL import Image, ImageDraw

RES = Path("android/app/src/main/res")
SRC = Image.open(Path(__file__).with_name("icon.png")).convert("RGBA")  # shaffof fon, markazda logotip
BG = (75, 46, 131, 255)  # #4B2E83

for dens, size in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    d = RES / f"mipmap-{dens}"
    fg = SRC.resize((size * 108 // 48,) * 2, Image.LANCZOS)
    fg.save(d / "ic_launcher_foreground.png")
    for name, mask in (("ic_launcher.png", "round_rect"), ("ic_launcher_round.png", "circle")):
        base = Image.new("RGBA", (size * 4,) * 2, (0, 0, 0, 0))
        dr = ImageDraw.Draw(base)
        box = [0, 0, size * 4, size * 4]
        dr.rounded_rectangle(box, radius=size * 4 // 5, fill=BG) if mask == "round_rect" else dr.ellipse(box, fill=BG)
        logo = SRC.resize((size * 4 * 2 // 3,) * 2, Image.LANCZOS)
        base.alpha_composite(logo, ((size * 4 - logo.width) // 2,) * 2)
        base.resize((size, size), Image.LANCZOS).save(d / name)

bg_xml = RES / "values/ic_launcher_background.xml"
bg_xml.write_text(re.sub(r"#[0-9A-Fa-f]{6}", "#4B2E83", bg_xml.read_text()))

g = Path("android/app/build.gradle")
s = g.read_text()
assert "versionCode 1" in s and 'versionName "1.0"' in s, "build.gradle shabloni o'zgargan"
s = s.replace('versionCode 1', 'versionCode Integer.parseInt(System.getenv("VERSION_CODE") ?: "1")')
s = s.replace('versionName "1.0"', 'versionName System.getenv("VERSION_NAME") ?: "1.0"')
s = s.replace("    buildTypes {\n        release {", '''    signingConfigs {
        release {
            if (System.getenv("KEYSTORE_PATH")) {
                storeFile file(System.getenv("KEYSTORE_PATH"))
                storePassword System.getenv("KEYSTORE_PASSWORD")
                keyAlias System.getenv("KEY_ALIAS")
                keyPassword System.getenv("KEY_PASSWORD")
            }
        }
    }
    buildTypes {
        release {
            if (System.getenv("KEYSTORE_PATH")) { signingConfig signingConfigs.release }''', 1)
g.write_text(s)
print("android sozlamalari qo'llandi")
