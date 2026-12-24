# Side-by-side reference vs render. Output goes under refs/ because it contains Google imagery.
import sys, os
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
v = sys.argv[1]; a = Image.open(f'{R}/refs/anchors/estacio_117/{v}.png').convert('RGB'); b = Image.open(f'{R}/anchors/estacio_117/RENDER_{v}.png').convert('RGB')
s = Image.new('RGB', (a.width + b.width + 16, a.height), (255, 0, 255)); s.paste(a, (0, 0)); s.paste(b, (a.width + 16, 0)); s.save(f'{R}/refs/anchors/estacio_117/_cmp_{v}.jpg', quality=90)
