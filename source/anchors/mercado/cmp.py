import sys
from PIL import Image
R = 'E:/Cabinas Strike - San Miguel'
a = Image.open(R + '/refs/anchors/mercado/front.png').convert('RGB').resize((1400, 875)); b = Image.open(R + '/anchors/mercado/RENDER_front.png').convert('RGB').resize((1400, 875))
c = Image.new('RGB', (1400, 1750)); c.paste(a, (0, 0)); c.paste(b, (0, 875)); c.save(sys.argv[1])
