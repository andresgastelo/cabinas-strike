from PIL import Image
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
R = '../../refs/anchors/'
s = Image.new('RGB', (1728, 1620), 'white')
cells = [R+'shopping/v2.png', 'log/shop.png', R+'maestro/v2.png', 'log/maestro.png', 'log/south.png', 'log/close.png', 'log/shopback.png', 'log/mback.png']
pos = [(0,0),(864,0),(0,540),(864,540)]
for i, f in enumerate(cells[:4]): im = Image.open(f).convert('RGB'); im.thumbnail((864, 540)); s.paste(im, pos[i])
for i, f in enumerate(cells[4:]): s.paste(Image.open(f).convert('RGB').resize((864, 486)) if i < 2 else Image.open(f).convert('RGB').resize((864,486)), ((i % 2)*864, 1080 + (i//2)*270)) if i < 2 else None
s = s.crop((0,0,1728,1566)); s.save('log/sheet_match.png')
t = Image.new('RGB', (1728, 486), 'white')
for i, f in enumerate(cells[6:]): t.paste(Image.open(f).convert('RGB').resize((864,486)), (i*864, 0))
t.save('log/sheet_back.png')
