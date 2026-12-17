import io, json, sys

if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
from PIL import Image

p = Path('outputs') / '白龙桌宠素材' / '素材清单.json'
m = json.loads(p.read_text('utf-8'))
idle = m['idle']
print('Idle config:', idle)
idle_file = Path('outputs') / '白龙桌宠素材' / idle['file']
print('Idle file exists:', idle_file.exists(), idle_file)
if idle_file.exists():
    im = Image.open(idle_file)
    print('Idle image size:', im.size, 'BBox:', im.getbbox())
