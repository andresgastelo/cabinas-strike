from PIL import Image, ImageDraw
import sys
ref = Image.open('../../refs/anchors/big/tottus_brigida_0.png').convert('RGB').resize((960,600))
names = sys.argv[1].split(',')
tiles = [('REF', ref)] + [(n, Image.open(f'log/R_{n}.png').convert('RGB')) for n in names]
S = Image.new('RGB', (1920, 600*((len(tiles)+1)//2)))
for i,(n,im) in enumerate(tiles):
    S.paste(im, ((i%2)*960, (i//2)*600)); ImageDraw.Draw(S).text(((i%2)*960+8, (i//2)*600+8), n, fill=(255,0,0))
S.save('log/sheet.jpg', quality=92)
