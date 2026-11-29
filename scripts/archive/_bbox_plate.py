from PIL import Image
for p in ['src/assets/scene/plate-empty.png','src/assets/scene/plate.png']:
 im=Image.open(p); print(p, im.size, im.mode, im.getchannel('A').getbbox())
