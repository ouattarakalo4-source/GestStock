"""Génère les icônes et l'écran de démarrage de GestStock à partir du logo (fond blanc, 2000 px).

Usage (depuis mobile/) :  python3 scripts/make-icons.py assets/logo.png assets
Puis :                    python3 -c "from PIL import Image; im=Image.open('assets/splash-icon.png'); im.thumbnail((192,192)); im.save('assets/logo-tile.png')"
Dépendances : pip install pillow numpy scipy
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

SRC, OUT = sys.argv[1], sys.argv[2]
NAVY = (16, 26, 48)  # #101A30, fond de l'app

rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
h, w, _ = rgb.shape

# 1. Fond blanc relié aux bords -> transparent (les blancs intérieurs, ex. le calendrier, restent).
near_white = rgb.min(axis=2) > 232
labels, _ = ndimage.label(near_white)
border = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
bg = np.isin(labels, border[border > 0])
# Bande d'anticrénelage : « couleur vers alpha » contre le blanc, sur 3 px autour du fond.
band = ndimage.binary_dilation(bg, iterations=3) & ~bg
alpha = np.where(bg, 0.0, 1.0)
a_band = (255 - rgb.min(axis=2)) / 255.0
alpha = np.where(band, np.clip(a_band * 1.15, 0, 1), alpha)
safe = np.maximum(alpha, 1e-3)[..., None]
col = np.where(band[..., None], np.clip((rgb - 255 * (1 - safe)) / safe, 0, 255), rgb)
rgba = np.dstack([col, alpha * 255]).astype(np.uint8)
logo = Image.fromarray(rgba, "RGBA")

# 2. Séparer le pictogramme (carton + calendrier) du texte « GestStock » : plus grande bande vide.
rows = (alpha > 0.5).any(axis=1)
ys = np.where(rows)[0]
gaps = [(ys[i + 1] - ys[i], ys[i], ys[i + 1]) for i in range(len(ys) - 1)]
gap, top_end, text_start = max(gaps)
mark = logo.crop((0, 0, w, top_end + 1))
mark = mark.crop(mark.getbbox())
full = logo.crop(logo.getbbox())
print("pictogramme", mark.size, "logo complet", full.size, "écart", gap)


def fit(img, box):
    img = img.copy()
    img.thumbnail((box, box), Image.LANCZOS)
    return img


def center(canvas, img):
    canvas.alpha_composite(img, ((canvas.width - img.width) // 2, (canvas.height - img.height) // 2))
    return canvas


# 3. Icône iOS / générique : 1024, fond blanc opaque, pictogramme à ~74 %.
icon = center(Image.new("RGBA", (1024, 1024), (255, 255, 255, 255)), fit(mark, 760))
icon.convert("RGB").save(f"{OUT}/icon.png", optimize=True)

# 4. Android adaptative : premier plan transparent, pictogramme dans la zone sûre (66 % -> ~640 px).
fg = center(Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)), fit(mark, 600))
fg.save(f"{OUT}/adaptive-icon.png", optimize=True)

# 5. Android 13+ icône thématique : silhouette monochrome (blanc sur transparent).
m = fit(mark, 600)
a = np.asarray(m)[..., 3]
mono_img = Image.fromarray(np.dstack([np.full_like(a, 255)] * 3 + [a]), "RGBA")
mono = center(Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)), mono_img)
mono.save(f"{OUT}/adaptive-icon-monochrome.png", optimize=True)

# 6. Écran de démarrage : logo complet sur une tuile blanche arrondie (fond de l'app : bleu nuit).
tile = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
ImageDraw.Draw(tile).rounded_rectangle((0, 0, 1023, 1023), radius=220, fill=(255, 255, 255, 255))
center(tile, fit(full, 800))
tile.save(f"{OUT}/splash-icon.png", optimize=True)

# 7. Favicon (version web).
fit(icon, 48).save(f"{OUT}/favicon.png", optimize=True)

# Aperçus de contrôle
prev = Image.new("RGBA", (4 * 260 + 50, 300), NAVY + (255,))
x = 10
for name, bgc in [("icon.png", None), ("adaptive-icon.png", (255, 255, 255, 255)), ("adaptive-icon-monochrome.png", (60, 90, 140, 255)), ("splash-icon.png", None)]:
    im = Image.open(f"{OUT}/{name}").convert("RGBA").resize((240, 240), Image.LANCZOS)
    if bgc:
        base = Image.new("RGBA", (240, 240), bgc)
        if "adaptive" in name:  # masque circulaire, comme un lanceur Android
            mask = Image.new("L", (240, 240), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 239, 239), fill=255)
            base.alpha_composite(im)
            circ = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
            circ.paste(base, (0, 0), mask)
            im = circ
    prev.alpha_composite(im, (x, 30))
    x += 260
prev.convert("RGB").save(f"{OUT}/../icons-preview.png") if False else None  # aperçu désactivé dans le dépôt
