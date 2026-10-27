from PIL import Image


im = Image.open('D:/ChatGPT/codex-bailong-desktop-pet/scratch/drag_clean_v4.webp')
print('n_frames:', im.n_frames)

for f in [0, 10, 20, 38, 70, 104, 118]:
    im.seek(f)
    frame = im.convert('RGBA')
    frame.save(f'D:/ChatGPT/codex-bailong-desktop-pet/scratch/v4_frame_{f}.png')

print("Saved frames.")
