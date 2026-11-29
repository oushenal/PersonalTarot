from PIL import Image
from pathlib import Path

root = Path(r"D:\AI相关\dsh\游戏尝试3\塔罗")
plate = Image.open(root / "盘子.png").convert("RGBA")
print("plate", plate.size, plate.getchannel("A").getextrema())
base = Image.open(root / "桌面（无牌无水晶）.png").convert("RGB")
crop = base.crop((1740, 280, 2565, 1012)).resize(plate.size, Image.LANCZOS)
crop.putalpha(plate.getchannel("A"))
crop.save(root / "references" / "_plate_empty_test.png")
canvas = Image.new("RGB", (plate.width * 2, plate.height), (10, 9, 8))
canvas.paste(crop, (0, 0), crop)
canvas.paste(plate, (plate.width, 0), plate)
canvas.save(root / "references" / "_plate_empty_compare.jpg", quality=88)
print("saved")