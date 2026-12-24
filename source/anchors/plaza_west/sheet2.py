from PIL import Image
import os
H = os.path.dirname(os.path.abspath(__file__))
S = Image.new('RGB', (1400, 880), 'white')
for i, f in enumerate([H+'/../../refs/anchors/big/plaza_marina_0.png', H+'/RENDER_ripley.png', H+'/RENDER_west.png', H+'/RENDER_cine.png']):
    im = Image.open(f).convert('RGB'); im.thumbnail((700, 440)); S.paste(im, (i % 2*700, i//2*440))
S.save(H+'/log/sheet2.jpg', quality=90)
