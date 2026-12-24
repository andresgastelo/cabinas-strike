import sys; from PIL import Image, ImageDraw
D = 'E:/Cabinas Strike - San Miguel/'; A = D+'anchors/plaza_east/'
items = [(D+'refs/anchors/big/plaza_univ_0.png','ref corner'), (A+'RENDER_corner.png','corner'), (D+'refs/anchors/big/wong_univ_0.png','ref wong'), (A+'RENDER_wong.png','wong')] + [(A+f'RENDER_{v}.png', v) for v in sys.argv[1:]]
S = Image.new('RGB', (1600, 500*((len(items)+1)//2)))
for i,(p,n) in enumerate(items):
    im = Image.open(p).convert('RGB'); im.thumbnail((800,500)); S.paste(im, (i%2*800, i//2*500)); ImageDraw.Draw(S).text((i%2*800+6, i//2*500+486), n, fill='yellow')
S.save(A+'log/sheet.jpg', quality=88)
