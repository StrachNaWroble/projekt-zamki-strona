
from PIL import Image

def make_square_favicon(input_path, output_path):
    img = Image.open(input_path)
    w, h = img.size
    new_size = max(w, h)
    
    # Create new square image with transparent background
    new_img = Image.new("RGBA", (new_size, new_size), (0, 0, 0, 0))
    
    # Paste original image in center
    offset_x = (new_size - w) // 2
    offset_y = (new_size - h) // 2
    new_img.paste(img, (offset_x, offset_y))
    
    new_img.save(output_path)
    print(f"Saved square favicon to {output_path} ({new_size}x{new_size})")

make_square_favicon('/home/duch/projekt-zamki/public/logo_pl_ang_bez_tla.png', '/home/duch/projekt-zamki/public/favicon.png')
