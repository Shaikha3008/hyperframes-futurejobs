import sys
from PIL import Image, ImageEnhance
for n in sys.argv[1:]:
    im = Image.open(f"blender/out/stills/{n}.png").convert("RGB").resize((1920, 1080), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Color(im).enhance(1.05)
    im.save(f"assets/plates/{n.replace('_','-')}.jpg", quality=92)
    print("plate", n)
