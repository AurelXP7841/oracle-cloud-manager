from PIL import Image, ImageDraw
S = 4096  # dessiné en grand puis réduit, pour des bords nets
BG, FG = (22, 24, 29), (255, 255, 255)
img = Image.new("RGBA", (S, S))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0, 0, S - 1, S - 1], S * 0.22, fill=BG)
c, r, w = S / 2, S * 0.27, S * 0.095
d.arc([c - r - w / 2, c - r - w / 2, c + r + w / 2, c + r + w / 2], 40, 320, fill=FG, width=int(w))
d.ellipse([c + r - w * 0.65, c - w * 0.65, c + r + w * 0.65, c + w * 0.65], fill=(76, 141, 255))
img = img.resize((1024, 1024), Image.LANCZOS)
img.save("assets/icon.png")
img.save("assets/icon.ico", sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])
