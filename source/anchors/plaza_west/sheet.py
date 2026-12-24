from PIL import Image, ImageDraw
import os
H = os.path.dirname(os.path.abspath(__file__)); R = H+'/../../refs/anchors/'
items = [R+'big/plaza_marina_0.png', H+'/RENDER_ripley.png', R+'cineplanet/c2.png', H+'/RENDER_park.png', H+'/RENDER_eye.png', H+'/RENDER_aerial.png', H+'/RENDER_north.png', H+'/RENDER_garden.png']
S = Image.new('RGB', (1400, 4*440), 'white')
for i, f in enumerate(items):
    im = Image.open(f).convert('RGB'); im.thumbnail((700, 440)); S.paste(im, (i % 2*700, i//2*440))
S.save(H+'/log/sheet.jpg', quality=90)
