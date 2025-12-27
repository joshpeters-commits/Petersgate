"""
Utility script to generate simple, stylised images for the Petersgate D&D campaign.

This script uses the Python Pillow library to draw minimalistic icons for items,
locations, NPCs, spells, quests and a hero banner.  The resulting images are
saved into the ``static/images`` subdirectories used by the Flask app.  Running
this script is idempotent: existing files will be overwritten with the new
artwork.  To regenerate images, execute:

```
python scripts/generate_images.py
```

The colour palette and layout are chosen to match the dark fantasy aesthetic of
the site: a deep navy background with warm golden highlights.  Icons are
intentionally simple to convey the theme without clutter.
"""

from PIL import Image, ImageDraw, ImageFont
import os
import math

# Define output directories relative to this script
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
IMG_DIR = os.path.join(BASE_DIR, 'static', 'images')

def ensure_dirs():
    """Ensure that all required image subdirectories exist."""
    for sub in ['items', 'locations', 'npcs', 'players', 'quests', 'spells']:
        os.makedirs(os.path.join(IMG_DIR, sub), exist_ok=True)

def create_canvas(size=(300, 300), bg=(5, 13, 26)):
    """Create a new image canvas with a given background colour."""
    return Image.new('RGB', size, bg)

def draw_butter_knife(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Draw handle
    handle_w, handle_h = 40, 80
    handle_x = (img.width - handle_w) // 2
    handle_y = img.height//2 + 10
    draw.rectangle([handle_x, handle_y, handle_x + handle_w, handle_y + handle_h], fill=(193, 140, 76))
    # Draw blade (triangle)
    blade_length = 90
    blade_height = 20
    blade_x0 = (img.width - blade_length) // 2
    blade_y0 = handle_y - 20
    blade_x1 = blade_x0 + blade_length
    blade_y1 = blade_y0
    blade_tip = (img.width//2 + blade_length//2, blade_y0 - blade_height)
    draw.polygon([ (blade_x0, blade_y0), (blade_x1, blade_y1), blade_tip ], fill=(244, 195, 116))
    img.save(path)

def draw_cinnamon_butter(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Jar body
    body_w, body_h = 120, 140
    body_x = (img.width - body_w) // 2
    body_y = img.height//2 - body_h//2 + 30
    draw.rectangle([body_x, body_y, body_x+body_w, body_y+body_h], fill=(193, 140, 76))
    # Lid
    lid_h = 25
    draw.rectangle([body_x, body_y - lid_h, body_x+body_w, body_y], fill=(244, 195, 116))
    # Cinnamon swirl
    centre = (img.width//2, body_y + body_h//2)
    radius = 40
    for i in range(5):
        angle_start = i * 60
        angle_end = angle_start + 40
        bbox = [centre[0]-radius + i*4, centre[1]-radius + i*4,
                centre[0]+radius - i*4, centre[1]+radius - i*4]
        draw.arc(bbox, start=angle_start, end=angle_end, fill=(5, 13, 26), width=3)
    img.save(path)

def draw_glue_jar(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Body
    body_w, body_h = 110, 130
    body_x = (img.width - body_w)//2
    body_y = img.height//2 - body_h//2 + 35
    draw.rectangle([body_x, body_y, body_x+body_w, body_y+body_h], fill=(193, 140, 76))
    # Lid
    lid_h = 30
    draw.rectangle([body_x, body_y - lid_h, body_x+body_w, body_y], fill=(244, 195, 116))
    # Glue droplet
    drop_top = (img.width//2, body_y + body_h//2 - 10)
    drop_points = [ (drop_top[0], drop_top[1]),
                    (drop_top[0]-20, drop_top[1]+30),
                    (drop_top[0]+20, drop_top[1]+30) ]
    draw.polygon(drop_points, fill=(5, 13, 26))
    img.save(path)

def draw_balloon(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Balloon
    balloon_radius = 80
    centre = (img.width//2, img.height//2 - 20)
    draw.ellipse([centre[0]-balloon_radius, centre[1]-balloon_radius,
                  centre[0]+balloon_radius, centre[1]+balloon_radius], fill=(244, 195, 116))
    # Stripes
    for i in [-40, 0, 40]:
        draw.line([(centre[0]+i, centre[1]-balloon_radius), (centre[0]+i, centre[1]+balloon_radius)], fill=(193, 140, 76), width=3)
    # Basket
    basket_w, basket_h = 50, 40
    draw.rectangle([centre[0]-basket_w//2, centre[1]+balloon_radius+10,
                    centre[0]+basket_w//2, centre[1]+balloon_radius+10+basket_h], fill=(193, 140, 76))
    # Lines connecting basket
    draw.line([ (centre[0]-30, centre[1]+balloon_radius), (centre[0]-basket_w//2, centre[1]+balloon_radius+10) ], fill=(193, 140, 76), width=3)
    draw.line([ (centre[0]+30, centre[1]+balloon_radius), (centre[0]+basket_w//2, centre[1]+balloon_radius+10) ], fill=(193, 140, 76), width=3)
    img.save(path)

def draw_camp(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Tents
    tent1 = [ (90, 180), (150, 100), (210, 180) ]
    tent2 = [ (150, 180), (210, 110), (270, 180) ]
    draw.polygon(tent1, fill=(193, 140, 76))
    draw.polygon(tent2, fill=(244, 195, 116))
    # Fire
    fire_centre = (180, 210)
    fire_rad = 15
    draw.ellipse([fire_centre[0]-fire_rad, fire_centre[1]-fire_rad,
                  fire_centre[0]+fire_rad, fire_centre[1]+fire_rad], fill=(244, 195, 116))
    img.save(path)

def draw_town(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Draw three houses
    base_y = 200
    widths = [60, 70, 60]
    x_positions = [80, 160, 240]
    for i, w in enumerate(widths):
        x = x_positions[i] - w//2
        # house body
        draw.rectangle([x, base_y-40, x + w, base_y], fill=(193, 140, 76))
        # roof
        roof = [ (x-5, base_y-40), (x + w//2, base_y-70), (x + w +5, base_y-40) ]
        draw.polygon(roof, fill=(244, 195, 116))
    img.save(path)

def draw_hearthfall(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Inn building
    w, h = 140, 90
    x = (img.width - w)//2
    y = 150
    draw.rectangle([x, y, x+w, y+h], fill=(193, 140, 76))
    # Roof
    roof = [ (x-10, y), (x + w//2, y-50), (x+w+10, y) ]
    draw.polygon(roof, fill=(244, 195, 116))
    # Door
    door_w, door_h = 20, 35
    draw.rectangle([x + w//2 - door_w//2, y+h-door_h, x+w//2 + door_w//2, y+h], fill=(5, 13, 26))
    # Windows
    for dx in [-30, 30]:
        draw.rectangle([x + w//2 + dx - 10, y+25, x + w//2 + dx + 10, y+45], fill=(5, 13, 26))
    img.save(path)

def draw_llama_farm(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Llama body (simplified)
    body = [ (150, 200), (120, 250), (180, 250) ]
    draw.polygon(body, fill=(244, 195, 116))
    # Neck and head
    draw.rectangle([145, 150, 155, 200], fill=(244, 195, 116))
    draw.ellipse([135, 130, 165, 160], fill=(193, 140, 76))
    # Legs
    for lx in [135, 165]:
        draw.rectangle([lx, 250, lx+5, 280], fill=(193, 140, 76))
    img.save(path)

def draw_mill(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Building
    draw.rectangle([120, 180, 200, 250], fill=(193, 140, 76))
    # Roof
    roof = [ (110, 180), (160, 130), (210, 180) ]
    draw.polygon(roof, fill=(244, 195, 116))
    # Wheel
    centre = (240, 220)
    radius = 20
    draw.ellipse([centre[0]-radius, centre[1]-radius,
                  centre[0]+radius, centre[1]+radius], outline=(244, 195, 116), width=3)
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        x = centre[0] + radius * math.cos(rad)
        y = centre[1] + radius * math.sin(rad)
        draw.line([centre, (x, y)], fill=(244, 195, 116), width=2)
    img.save(path)

def draw_petersgate(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Draw an archway/gate
    base_y = 230
    gate_width = 140
    gate_height = 80
    x = (img.width - gate_width)//2
    # Columns
    col_w = 20
    draw.rectangle([x, base_y - gate_height, x + col_w, base_y], fill=(193, 140, 76))
    draw.rectangle([x + gate_width - col_w, base_y - gate_height, x + gate_width, base_y], fill=(193, 140, 76))
    # Arch top
    draw.arc([x, base_y - gate_height*2, x + gate_width, base_y], start=0, end=180, fill=(244, 195, 116), width=3)
    img.save(path)

def draw_road(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Road body
    draw.rectangle([80, 180, 220, 280], fill=(193, 140, 76))
    # Center dashed line
    for i in range(0, 100, 20):
        draw.rectangle([148, 185 + i, 152, 195 + i], fill=(5, 13, 26))
    img.save(path)

def draw_brigand_icon(path):
    img = create_canvas((300, 200))
    draw = ImageDraw.Draw(img)
    # Crossed swords
    sword_color = (244, 195, 116)
    draw.line([(100, 150), (200, 50)], fill=sword_color, width=10)
    draw.line([(100, 50), (200, 150)], fill=sword_color, width=10)
    # Campfire
    fire_center = (250, 160)
    draw.ellipse([fire_center[0]-10, fire_center[1]-10,
                  fire_center[0]+10, fire_center[1]+10], fill=(244, 195, 116))
    img.save(path)

def draw_festival_icon(path):
    img = create_canvas((300, 200))
    draw = ImageDraw.Draw(img)
    # Stage
    draw.rectangle([50, 140, 250, 170], fill=(193, 140, 76))
    # Flags
    for x in [80, 160, 240]:
        draw.polygon([ (x, 140), (x+20, 120), (x, 120) ], fill=(244, 195, 116))
    # Spotlights (simple circles)
    for x in [100, 200]:
        draw.ellipse([x-10, 90-10, x+10, 90+10], fill=(244, 195, 116))
    img.save(path)

def draw_butter_shield(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Shield outline
    shield = [ (150, 80), (210, 120), (190, 250), (110, 250), (90, 120) ]
    draw.polygon(shield, outline=(244, 195, 116), fill=(193, 140, 76), width=3)
    # Spiral swirl on shield
    center = (150, 160)
    for i in range(0, 5):
        bbox = [center[0]-30 + i*5, center[1]-30 + i*5, center[0]+30 - i*5, center[1]+30 - i*5]
        draw.arc(bbox, start=0 + i*30, end=180 + i*30, fill=(5, 13, 26), width=3)
    img.save(path)

def draw_cinnamon_blast(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Swirling blasts (spirals)
    center = (150, 150)
    for i in range(3):
        radius = 20 + i*20
        start_angle = i*45
        end_angle = start_angle + 200
        bbox = [center[0]-radius, center[1]-radius, center[0]+radius, center[1]+radius]
        draw.arc(bbox, start=start_angle, end=end_angle, fill=(244, 195, 116), width=5)
    img.save(path)

def draw_warm_hearth(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Hearth base
    draw.rectangle([100, 180, 200, 260], fill=(193, 140, 76))
    # Fire
    draw.polygon([ (150, 180), (170, 220), (130, 220) ], fill=(244, 195, 116))
    # Chimney smoke (small circles)
    for i in range(3):
        offset_y = 100 - i*15
        offset_x = 150 + (-1)**i * 10
        draw.ellipse([offset_x-5, offset_y-5, offset_x+5, offset_y+5], fill=(244, 195, 116))
    img.save(path)

def draw_helmford(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Book shape
    book_x, book_y = 80, 140
    book_w, book_h = 140, 80
    draw.rectangle([book_x, book_y, book_x+book_w, book_y+book_h], fill=(193, 140, 76))
    # Pages lines
    for y_off in range(book_y, book_y + book_h, 10):
        draw.line([ (book_x, y_off), (book_x+book_w, y_off) ], fill=(244, 195, 116), width=1)
    # Story swirl on cover
    center = (150, 165)
    draw.arc([center[0]-20, center[1]-20, center[0]+20, center[1]+20], start=0, end=270, fill=(5,13,26), width=3)
    img.save(path)

def draw_brigand_captain(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Masked face
    head_center = (150, 120)
    draw.ellipse([head_center[0]-40, head_center[1]-40, head_center[0]+40, head_center[1]+40], fill=(193, 140, 76))
    draw.rectangle([head_center[0]-40, head_center[1]-10, head_center[0]+40, head_center[1]+15], fill=(244, 195, 116))
    draw.ellipse([head_center[0]-15, head_center[1]-15, head_center[0]-5, head_center[1]-5], fill=(5,13,26))
    draw.ellipse([head_center[0]+5, head_center[1]-15, head_center[0]+15, head_center[1]-5], fill=(5,13,26))
    # Crossed swords
    draw.line([(100, 220), (200, 160)], fill=(244, 195, 116), width=8)
    draw.line([(100, 160), (200, 220)], fill=(244, 195, 116), width=8)
    img.save(path)

def draw_brantley(path):
    img = create_canvas()
    draw = ImageDraw.Draw(img)
    # Mug
    mug_w, mug_h = 80, 90
    x = (img.width - mug_w)//2
    y = 170
    draw.rectangle([x, y, x+mug_w, y+mug_h], fill=(193, 140, 76))
    # Handle
    draw.arc([x+mug_w-10, y+20, x+mug_w+30, y+60], start=270, end=90, fill=(244,195,116), width=8)
    # Foam
    draw.ellipse([x, y-20, x+mug_w, y], fill=(244, 195, 116))
    img.save(path)

def draw_hero_banner(path):
    """Draw a wide banner with a silhouette of Petersgate and starry sky."""
    width, height = 1200, 250
    img = Image.new('RGB', (width, height), (5, 13, 26))
    draw = ImageDraw.Draw(img)
    # Starry sky (random flecks)
    import random
    for _ in range(200):
        x = random.randint(0, width)
        y = random.randint(0, height//2)
        r = random.randint(1, 2)
        draw.ellipse([x-r, y-r, x+r, y+r], fill=(246, 193, 119))
    # Silhouette of town with gate and rooftops
    skyline_y = int(height * 0.7)
    points = [ (0, skyline_y), (100, skyline_y-30), (200, skyline_y), (300, skyline_y-50), (400, skyline_y),
               (500, skyline_y-20), (600, skyline_y), (700, skyline_y-40), (800, skyline_y), (900, skyline_y-25), (1000, skyline_y), (1200, skyline_y) ]
    # Draw shape using polygon; fill with dark brown so silhouettes appear against background
    draw.polygon(points, fill=(10, 20, 40))
    # Draw gate arch in center
    gate_w = 140
    gate_h = 80
    gate_x = (width - gate_w)//2
    gate_y_bottom = skyline_y
    gate_y_top = gate_y_bottom - gate_h
    draw.rectangle([gate_x, gate_y_top, gate_x+gate_w, gate_y_bottom], fill=(15, 30, 60))
    draw.arc([gate_x - gate_w, gate_y_top - gate_h, gate_x + 2*gate_w, gate_y_top + gate_h], start=0, end=180, fill=(15, 30, 60), width=4)
    img.save(path)

def generate_all_images():
    ensure_dirs()
    # Items
    draw_butter_knife(os.path.join(IMG_DIR, 'items', 'butter_knife.png'))
    draw_cinnamon_butter(os.path.join(IMG_DIR, 'items', 'cinnamon_butter.png'))
    draw_glue_jar(os.path.join(IMG_DIR, 'items', 'hume_glue.png'))
    # Locations
    draw_balloon(os.path.join(IMG_DIR, 'locations', 'balloon.png'))
    draw_camp(os.path.join(IMG_DIR, 'locations', 'camp.png'))
    draw_town(os.path.join(IMG_DIR, 'locations', 'town.png'))
    draw_hearthfall(os.path.join(IMG_DIR, 'locations', 'hearthfall.png'))
    draw_llama_farm(os.path.join(IMG_DIR, 'locations', 'llama_farm.png'))
    draw_mill(os.path.join(IMG_DIR, 'locations', 'mill.png'))
    draw_petersgate(os.path.join(IMG_DIR, 'locations', 'petersgate.png'))
    draw_road(os.path.join(IMG_DIR, 'locations', 'road.png'))
    # NPCs
    draw_brantley(os.path.join(IMG_DIR, 'npcs', 'brantley.png'))
    draw_brigand_captain(os.path.join(IMG_DIR, 'npcs', 'brigand_captain.png'))
    draw_helmford(os.path.join(IMG_DIR, 'npcs', 'helmford.png'))
    # Quests
    draw_brigand_icon(os.path.join(IMG_DIR, 'quests', 'brigands.png'))
    draw_festival_icon(os.path.join(IMG_DIR, 'quests', 'festival.png'))
    # Spells
    draw_butter_shield(os.path.join(IMG_DIR, 'spells', 'butter_shield.png'))
    draw_cinnamon_blast(os.path.join(IMG_DIR, 'spells', 'cinnamon_blast.png'))
    draw_warm_hearth(os.path.join(IMG_DIR, 'spells', 'warm_hearth.png'))
    # Hero banner
    draw_hero_banner(os.path.join(IMG_DIR, 'locations', 'petersgate_banner.png'))

if __name__ == '__main__':
    generate_all_images()