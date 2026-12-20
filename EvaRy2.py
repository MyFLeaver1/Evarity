import pygame
import sys
import math
import random
import array

# Inisialisasi mixer suara untuk efek burung (8% volume)
pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT = 854, 480
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("EvaRy2 - Open World")
clock = pygame.time.Clock()

font_ui = pygame.font.SysFont(None, 22)
font_title = pygame.font.SysFont(None, 30)
font_name = pygame.font.SysFont(None, 23)

# --- GENERATOR SUARA BURUNG PANTAI (VOLUME 8%) ---
def create_bird_chirp():
    try:
        sample_rate = 22050
        duration = 0.28
        n_samples = int(sample_rate * duration)
        buf = array.array("h")
        for i in range(n_samples):
            t = i / sample_rate
            # Nada kicauan naik lalu turun
            freq = 2400 + math.sin(t * 28) * 650 - (t * 1800)
            env = math.sin(math.pi * (t / duration))
            val = int(12000 * env * math.sin(2 * math.pi * freq * t))
            buf.append(max(-32767, min(32767, val)))
        snd = pygame.mixer.Sound(buffer=buf)
        snd.set_volume(0.08)  # Volume 8% dari 100%
        return snd
    except Exception:
        return None

bird_sound = create_bird_chirp()

# --- KONFIGURASI OPEN WORLD & 3 MAP ---
WORLD_WIDTH = 2600
GROUND_Y = 375
current_map = 0  # 0: Pantai, 1: Senja 16.00, 2: Kota Malam
map_menu_open = False

MAPS = [
    {"id": 0, "name": "1. Pantai Cerah", "desc": "Pesisir, Ombak & Camar"},
    {"id": 1, "name": "2. Taman Senja (16.00)", "desc": "Daun Gugur & Rumput Kilau"},
    {"id": 2, "name": "3. Kota Malam", "desc": "Lampu Jalan & Lalu Lintas"}
]

# --- DATA KARAKTER UTAMA: LOISA (SESUAI REFERENSI GAMBAR) ---
player = {
    "name": "Loisa",
    "x": 350.0,
    "y": float(GROUND_Y),
    "vy": 0.0,
    "speed": 5.0,
    "jump_power": -13.5,
    "facing": 1,
    "on_ground": True,
    "crouching": False,
    "punch_timer": 0,
    "step_distance": 0.0,
    "hp": 100,
    "max_hp": 100,
    "hurt_timer": 0,
    "level": 1,
    "exp": 0,
    # Palet warna sesuai gambar referensi Loisa
    "skin": (255, 224, 205),
    "hair_pink": (242, 145, 215),
    "hair_shadow": (205, 105, 180),
    "eye_blue": (45, 155, 255),
    "shirt_white": (248, 250, 255),
    "tie_red": (215, 45, 65),
    "skirt_navy": (55, 65, 95)
}

# --- OBJEK DINAMIS DI DUNIA ---
birds = [{"x": random.randint(100, WORLD_WIDTH), "y": random.randint(45, 145), "vx": random.uniform(1.2, 2.4), "wing": random.uniform(0, 6)} for _ in range(7)]
falling_leaves = [{"x": random.randint(0, WORLD_WIDTH), "y": random.randint(0, GROUND_Y), "vx": random.uniform(-0.8, 0.8), "vy": random.uniform(0.8, 1.8), "color": random.choice([(235, 110, 35), (245, 165, 45), (200, 75, 30)])} for _ in range(45)]
night_cars = [
    {"x": 200.0, "vx": 4.2, "color": (220, 60, 60)},
    {"x": 1100.0, "vx": -3.8, "color": (70, 140, 230)},
    {"x": 1950.0, "vx": 5.0, "color": (240, 200, 60)}
]
enemies = []

def spawn_random_enemies():
    enemies.clear()
    for i in range(6):
        ex = random.randint(600, WORLD_WIDTH - 150)
        enemies.append({
            "x": float(ex),
            "y": float(GROUND_Y),
            "vx": random.choice([-1.5, 1.5]),
            "hp": 30 + (player["level"] * 5),
            "hit_timer": 0,
            "patrol_origin": ex
        })

spawn_random_enemies()

# --- PENGATURAN DOUBLE-TAP (KETUK 2X) ---
last_tap_time = 0
last_tap_pos = (0, 0)
DOUBLE_TAP_DELAY = 320
TAP_RADIUS_LIMIT = 75
STEP_AMOUNT = 65.0
tap_effects = []

# --- KONTROL UI (ABU-ABU & TRANSPARAN 30% SAAT DIAM) ---
joy_center = (105, 390)
joy_radius = 48
joy_knob = list(joy_center)
joy_finger = None
joy_dx = 0.0

btn_jump = pygame.Rect(745, 280, 68, 68)
btn_punch = pygame.Rect(655, 340, 68, 68)
btn_crouch = pygame.Rect(745, 370, 68, 68)
btn_map = pygame.Rect(WIDTH - 115, 14, 98, 34)

jump_pressed = False
punch_pressed = False
crouch_finger = None

# Kotak pilihan dalam menu Map
map_card_rects = [
    pygame.Rect(140, 130, 574, 65),
    pygame.Rect(140, 210, 574, 65),
    pygame.Rect(140, 290, 574, 65)
]

def draw_palm_tree(sx, ground_y):
    if sx < -120 or sx > WIDTH + 120:
        return
    # Batang melengkung
    for i in range(7):
        bx = sx + int(math.sin(i * 0.25) * 14)
        by = ground_y - (i * 22)
        pygame.draw.rect(screen, (130, 85, 45), (bx - 7, by - 22, 14, 24), border_radius=3)
    top_x = sx + int(math.sin(6 * 0.25) * 14)
    top_y = ground_y - 148
    # Daun kelapa
    for angle in (-2.6, -2.0, -1.1, -0.4, 0.3):
        ex = top_x + int(math.cos(angle) * 62)
        ey = top_y + int(math.sin(angle) * 38) + 18
        pygame.draw.line(screen, (40, 155, 65), (top_x, top_y), (ex, ey), 7)
    # Buah kelapa
    pygame.draw.circle(screen, (95, 60, 25), (top_x - 5, top_y + 6), 6)
    pygame.draw.circle(screen, (95, 60, 25), (top_x + 6, top_y + 6), 6)

def draw_relaxing_npc(sx, ground_y):
    if sx < -100 or sx > WIDTH + 100:
        return
    # Payung pantai
    pygame.draw.line(screen, (220, 220, 220), (sx + 25, ground_y), (sx + 25, ground_y - 85), 4)
    pygame.draw.arc(screen, (255, 70, 70), (sx - 20, ground_y - 110, 90, 50), 0, math.pi, 18)
    # Kursi santai & orang nyantai
    pygame.draw.line(screen, (240, 240, 240), (sx - 25, ground_y - 14), (sx + 20, ground_y - 4), 5)
    pygame.draw.circle(screen, (235, 190, 155), (sx - 18, ground_y - 24), 8)  # Kepala
    pygame.draw.line(screen, (60, 160, 240), (sx - 12, ground_y - 18), (sx + 14, ground_y - 8), 8)  # Badan santai

def draw_map_beach(cam_x, tick):
    # Langit biru cerah
    screen.fill((65, 185, 255))
    pygame.draw.rect(screen, (165, 230, 255), (0, 145, WIDTH, 140))
    # Matahari menyinari
    pygame.draw.circle(screen, (255, 245, 175), (710, 75), 56)
    pygame.draw.circle(screen, (255, 230, 75), (710, 75), 38)

    # Laut biru & animasi ombak realistis berlapis
    pygame.draw.rect(screen, (0, 155, 205), (0, 265, WIDTH, 75))
    for layer in range(3):
        wave_y = 282 + layer * 16
        shift = math.sin(tick * 0.045 + layer * 1.4) * 18
        for wx in range(-80, WIDTH + 120, 90):
            pygame.draw.arc(screen, (225, 250, 255), (wx + shift, wave_y, 95, 18), 0, math.pi, 3)

    # Pasir pantai
    pygame.draw.rect(screen, (250, 224, 150), (0, 335, WIDTH, HEIGHT - 335))
    pygame.draw.rect(screen, (232, 198, 118), (0, 425, WIDTH, HEIGHT - 425))

    # Pohon kelapa & orang nyantai di sepanjang pantai
    for tx in (260, 820, 1450, 2100):
        draw_palm_tree(tx - int(cam_x), GROUND_Y)
    for nx in (520, 1680):
        draw_relaxing_npc(nx - int(cam_x), GROUND_Y)

    # Burung camar terbang
    for b in birds:
        bx = int(b["x"] - cam_x)
        by = int(b["y"])
        if -40 <= bx <= WIDTH + 40:
            flap = int(math.sin(b["wing"]) * 7)
            pygame.draw.line(screen, (255, 255, 255), (bx - 10, by - flap), (bx, by), 2)
            pygame.draw.line(screen, (255, 255, 255), (bx, by), (bx + 10, by - flap), 2)

def draw_map_sunset(cam_x, tick):
    # Langit sore jam 16.00 WIB (oranye keemasan hangat)
    screen.fill((250, 130, 55))
    pygame.draw.rect(screen, (255, 180, 80), (0, 130, WIDTH, 140))
    pygame.draw.rect(screen, (255, 215, 125), (0, 240, WIDTH, 95))
    # Matahari senja besar mengkilat
    pygame.draw.circle(screen, (255, 230, 140), (650, 195), 75)
    pygame.draw.circle(screen, (255, 245, 200), (650, 195), 52)

    # Siluet bukit jauh
    for hx in range(-100, WIDTH + 200, 260):
        pygame.draw.circle(screen, (195, 105, 50), (hx - int(cam_x * 0.25) % 260, 335), 140)

    # Pohon-pohon musim gugur di latar
    for px in range(180, WORLD_WIDTH, 340):
        sx = px - int(cam_x)
        if -120 <= sx <= WIDTH + 120:
            pygame.draw.rect(screen, (105, 60, 35), (sx - 10, GROUND_Y - 135, 20, 135))
            pygame.draw.circle(screen, (225, 105, 35), (sx, GROUND_Y - 155), 58)
            pygame.draw.circle(screen, (245, 155, 45), (sx - 28, GROUND_Y - 135), 42)
            pygame.draw.circle(screen, (210, 85, 30), (sx + 28, GROUND_Y - 135), 42)

    # Rumput hijau yang terkena sinar matahari mengkilat warna oranye senja
    pygame.draw.rect(screen, (65, 145, 55), (0, 335, WIDTH, HEIGHT - 335))
    # Pantulan kilau oranye senja di atas rumput
    shimmer = int(math.sin(tick * 0.06) * 15)
    for gx in range(-40, WIDTH + 60, 38):
        rx = gx - (int(cam_x) % 38)
        pygame.draw.line(screen, (255, 185, 65), (rx, 340), (rx + 18 + shimmer // 3, 356), 3)
        pygame.draw.line(screen, (125, 195, 65), (rx + 10, 365), (rx + 24, 385), 2)

    # Daun-daun berguguran
    for lf in falling_leaves:
        lx = int(lf["x"] - cam_x)
        ly = int(lf["y"])
        if -20 <= lx <= WIDTH + 20:
            pygame.draw.ellipse(screen, lf["color"], (lx, ly, 9, 5))

def draw_map_night_city(cam_x, tick):
    # Langit malam perkotaan
    screen.fill((14, 18, 36))
    # Bulan & bintang
    pygame.draw.circle(screen, (245, 245, 215), (730, 68), 26)

    # Bangunan bertingkat & bertumpuk-tumpuk (layer belakang & depan)
    random.seed(42)
    for i in range(28):
        bx = i * 110 - int(cam_x * 0.45)
        bw = 95 + (i % 3) * 25
        bh = 150 + (i * 37) % 145
        by = 335 - bh
        if -150 <= bx <= WIDTH + 150:
            col = (28, 35, 62) if i % 2 == 0 else (38, 46, 78)
            pygame.draw.rect(screen, col, (bx, by, bw, bh))
            # Jendela gedung menyala
            for wy in range(by + 16, 320, 26):
                for wx in range(bx + 12, bx + bw - 16, 22):
                    if (wx + wy + i) % 3 != 0:
                        pygame.draw.rect(screen, (255, 220, 110), (wx, wy, 10, 14))

    # Jalanan aspal perkotaan
    pygame.draw.rect(screen, (36, 38, 46), (0, 335, WIDTH, HEIGHT - 335))
    # Marka jalan putus-putus
    for mx in range(-80, WIDTH + 80, 90):
        rx = mx - (int(cam_x) % 90)
        pygame.draw.rect(screen, (235, 235, 235), (rx, 398, 48, 6))

    # Mobil-mobil yang melintas di jalanan
    for car in night_cars:
        cx = int(car["x"] - cam_x)
    # Mobil-mobil yang melintas di jalanan
    for car in night_cars:
        cx = int(car["x"] - cam_x)
        if -140 <= cx <= WIDTH + 140:
            cy = 342 if car["vx"] < 0 else 366
            pygame.draw.rect(screen, car["color"], (cx, cy, 84, 26), border_radius=6)
            pygame.draw.rect(screen, (180, 220, 250), (cx + 14, cy - 12, 54, 15), border_radius=4)
            pygame.draw.circle(screen, (15, 15, 15), (cx + 18, cy + 26), 9)
            pygame.draw.circle(screen, (15, 15, 15), (cx + 66, cy + 26), 9)
            # Sorot lampu mobil
            lamp_x = cx + 84 if car["vx"] > 0 else cx - 28
            pygame.draw.ellipse(screen, (255, 250, 180), (lamp_x, cy + 8, 28, 12))

    # Tiang lampu jalan kota dengan cahaya berpendar
    for lx in range(160, WORLD_WIDTH, 320):
        sx = lx - int(cam_x)
        if -80 <= sx <= WIDTH + 80:
            pygame.draw.rect(screen, (85, 90, 105), (sx - 3, GROUND_Y - 135, 6, 135))
            pygame.draw.circle(screen, (255, 235, 140), (sx, GROUND_Y - 138), 10)
            glow = pygame.Surface((90, 90), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 230, 120, 55), (45, 45), 42)
            screen.blit(glow, (sx - 45, GROUND_Y - 183))

def draw_loisa(p, cam_x):
    x = int(p["x"] - cam_x)
    y = int(p["y"])
    f = p["facing"]
    crouch_offset = 22 if p["crouching"] else 0

    if p["hurt_timer"] > 0 and (p["hurt_timer"] % 4 < 2):
        return

    # Bayangan di tanah
    pygame.draw.ellipse(screen, (40, 40, 40), (x - 22, GROUND_Y - 5, 44, 10))

    # Rambut panjang PINK (kuncir belakang melambai sesuai gambar referensi)
    tail_x = x - 24 if f == 1 else x + 6
    pygame.draw.ellipse(screen, p["hair_shadow"], (tail_x, y - 82 + crouch_offset, 20, 56))
    pygame.draw.ellipse(screen, p["hair_pink"], (tail_x + (2 if f == 1 else -2), y - 84 + crouch_offset, 18, 52))

    # Kaki
    leg_h = 14 if p["crouching"] else 26
    pygame.draw.rect(screen, p["skin"], (x - 10, y - leg_h, 7, leg_h))
    pygame.draw.rect(screen, p["skin"], (x + 3, y - leg_h, 7, leg_h))

    # Rok & Kemeja Putih
    body_y = y - 55 + crouch_offset
    pygame.draw.polygon(screen, p["skirt_navy"], [
        (x - 12, body_y + 16), (x + 12, body_y + 16),
        (x + 16, body_y + 28), (x - 16, body_y + 28)
    ])
    pygame.draw.rect(screen, p["shirt_white"], (x - 11, body_y, 22, 18), border_radius=4)

    # Dasi tali merah & bros (ciri khas di gambar referensi)
    tie_x = x + (3 * f)
    pygame.draw.line(screen, p["tie_red"], (tie_x, body_y + 3), (tie_x - 2, body_y + 16), 2)
    pygame.draw.line(screen, p["tie_red"], (tie_x, body_y + 3), (tie_x + 3, body_y + 16), 2)
    pygame.draw.circle(screen, (180, 40, 40), (tie_x, body_y + 5), 3)

    # Kepala
    head_y = body_y - 16
    pygame.draw.circle(screen, p["skin"], (x, head_y), 14)

    # Rambut Pink Bagian Atas & Poni Samping
    pygame.draw.arc(screen, p["hair_pink"], (x - 16, head_y - 16, 32, 28), 0, math.pi, 8)
    pygame.draw.rect(screen, p["hair_pink"], (x - 15, head_y - 6, 6, 22), border_radius=3)
    pygame.draw.rect(screen, p["hair_pink"], (x + 9, head_y - 6, 6, 22), border_radius=3)

    # Mata Biru Cerah
    eye_x = x + (5 * f)
    pygame.draw.circle(screen, (255, 255, 255), (eye_x, head_y - 2), 4)
    pygame.draw.circle(screen, p["eye_blue"], (eye_x, head_y - 2), 3)
    pygame.draw.circle(screen, (255, 255, 255), (eye_x - 1, head_y - 3), 1)

    # Lengan & Tinju
    arm_y = body_y + 5
    if p["punch_timer"] > 0:
        punch_len = 36 * f
        pygame.draw.line(screen, p["shirt_white"], (x, arm_y), (x + punch_len, arm_y), 6)
        pygame.draw.circle(screen, (255, 110, 130), (x + punch_len, arm_y), 8)
    else:
        pygame.draw.line(screen, p["shirt_white"], (x, arm_y), (x + (8 * f), arm_y + 12), 5)

    # Nama "Loisa" & Lv
    tag = font_name.render(f"{p['name']} Lv.{p['level']}", True, (255, 255, 255))
    shadow = font_name.render(f"{p['name']} Lv.{p['level']}", True, (20, 20, 35))
    screen.blit(shadow, (x - tag.get_width() // 2 + 1, head_y - 35))
    screen.blit(tag, (x - tag.get_width() // 2, head_y - 36))

def draw_enemies(cam_x):
    for en in enemies:
        ex = int(en["x"] - cam_x)
        ey = int(en["y"])
        if -60 <= ex <= WIDTH + 60:
            col = (255, 255, 255) if en["hit_timer"] > 0 else (210, 55, 75)
            pygame.draw.rect(screen, col, (ex - 16, ey - 46, 32, 46), border_radius=8)
            pygame.draw.circle(screen, (255, 230, 80), (ex - 6, ey - 32), 3)
            pygame.draw.circle(screen, (255, 230, 80), (ex + 6, ey - 32), 3)

def draw_transparent_controls():
    ui_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    # 1. Joystick: Abu-abu transparan 30% (alpha=77) saat diam
    joy_active = (joy_finger is not None)
    base_alpha = 155 if joy_active else 77
    knob_alpha = 190 if joy_active else 77
    pygame.draw.circle(ui_surf, (135, 135, 140, base_alpha), joy_center, joy_radius, 3)
    pygame.draw.circle(ui_surf, (150, 150, 155, knob_alpha), (int(joy_knob[0]), int(joy_knob[1])), 20)

    # 2. Tombol Aksi: Abu-abu transparan 30% saat tidak ditekan
    buttons = [
        (btn_jump, "LONCAT", jump_pressed),
        (btn_punch, "TINJU", punch_pressed or player["punch_timer"] > 0),
        (btn_crouch, "JONGKOK", player["crouching"]),
    ]
    for rect, label, active in buttons:
        alpha = 165 if active else 77
        fill_col = (180, 180, 190, alpha) if active else (120, 120, 125, alpha)
        pygame.draw.ellipse(ui_surf, fill_col, rect)
        pygame.draw.ellipse(ui_surf, (210, 210, 215, alpha + 30), rect, 2)
        txt = font_ui.render(label, True, (255, 255, 255, 195 if active else 120))
        ui_surf.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    # 3. Tombol MAP di kanan atas (abu-abu 30% saat diam)
    map_alpha = 175 if map_menu_open else 77
    pygame.draw.rect(ui_surf, (115, 115, 120, map_alpha), btn_map, border_radius=8)
    pygame.draw.rect(ui_surf, (210, 210, 215, map_alpha + 30), btn_map, 2, border_radius=8)
    mtxt = font_ui.render("MAP", True, (255, 255, 255, 170))
    ui_surf.blit(mtxt, (btn_map.centerx - mtxt.get_width() // 2, btn_map.centery - mtxt.get_height() // 2))

    screen.blit(ui_surf, (0, 0))

def draw_hud_and_minimap():
    hud_surf = pygame.Surface((245, 58), pygame.SRCALPHA)
    pygame.draw.rect(hud_surf, (20, 25, 35, 110), (0, 0, 245, 58), border_radius=8)
    screen.blit(hud_surf, (14, 12))

    info = font_ui.render(f"{MAPS[current_map]['name']} | Lv.{player['level']}", True, (255, 255, 255))
    screen.blit(info, (24, 18))

    # Bar HP Loisa
    pygame.draw.rect(screen, (60, 60, 70), (24, 42, 140, 12), border_radius=4)
    hp_w = int(140 * (player["hp"] / player["max_hp"]))
    pygame.draw.rect(screen, (90, 220, 120), (24, 42, hp_w, 12), border_radius=4)

    # Mini-radar posisi Loisa di dunia
    radar_x = 175
    pygame.draw.rect(screen, (80, 85, 100), (radar_x, 42, 72, 12), border_radius=3)
    dot_x = radar_x + int((player["x"] / WORLD_WIDTH) * 66)
    pygame.draw.circle(screen, (255, 145, 215), (dot_x + 3, 48), 4)

    # Pop-up Menu Pilih Map
    if map_menu_open:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 14, 24, 185))
        screen.blit(overlay, (0, 0))

        title = font_title.render("PILIH LOKASI OPEN WORLD (TANPA MISI)", True, (255, 255, 255))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 75))

        for i, rect in enumerate(map_card_rects):
            is_curr = (i == current_map)
            bg_col = (70, 130, 190) if is_curr else (45, 52, 70)
            pygame.draw.rect(screen, bg_col, rect, border_radius=10)
            pygame.draw.rect(screen, (255, 255, 255), rect, 2, border_radius=10)
            t1 = font_title.render(MAPS[i]["name"], True, (255, 255, 255))
            t2 = font_ui.render(MAPS[i]["desc"], True, (215, 225, 240))
            screen.blit(t1, (rect.x + 20, rect.y + 10))
            screen.blit(t2, (rect.x + 20, rect.y + 38))

def is_on_ui(px, py):
    if math.hypot(px - joy_center[0], py - joy_center[1]) <= joy_radius + 15:
        return True
    if btn_jump.collidepoint(px, py) or btn_punch.collidepoint(px, py) or btn_crouch.collidepoint(px, py) or btn_map.collidepoint(px, py):
        return True
    return False

def to_screen_pos(event):
    return int(event.x * WIDTH), int(event.y * HEIGHT)

tick = 0
running = True
while running:
    tick += 1
    now = pygame.time.get_ticks()
    jump_pressed = False
    punch_pressed = False

    cam_x = max(0.0, min(float(WORLD_WIDTH - WIDTH), player["x"] - WIDTH * 0.38))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.FINGERDOWN:
            px, py = to_screen_pos(event)

            if map_menu_open:
                if btn_map.collidepoint(px, py):
                    map_menu_open = False
                else:
                    for idx, rect in enumerate(map_card_rects):
                        if rect.collidepoint(px, py):
                            current_map = idx
                            map_menu_open = False
                            spawn_random_enemies()
                continue

            dist_joy = math.hypot(px - joy_center[0], py - joy_center[1])

            if btn_map.collidepoint(px, py):
                map_menu_open = True
            elif dist_joy <= joy_radius + 15 and joy_finger is None:
                joy_finger = event.finger_id
            elif btn_jump.collidepoint(px, py) and player["on_ground"] and not player["crouching"]:
                player["vy"] = player["jump_power"]
                player["on_ground"] = False
                jump_pressed = True
            elif btn_punch.collidepoint(px, py) and player["punch_timer"] == 0:
                player["punch_timer"] = 12
                punch_pressed = True
            elif btn_crouch.collidepoint(px, py):
                crouch_finger = event.finger_id
                player["crouching"] = True

            # Ketuk 2x (Double-Tap) di layar bebas untuk maju sedikit
            elif not is_on_ui(px, py):
                time_diff = now - last_tap_time
                dist_diff = math.hypot(px - last_tap_pos[0], py - last_tap_pos[1])
                if time_diff <= DOUBLE_TAP_DELAY and dist_diff <= TAP_RADIUS_LIMIT:
                    world_tap_x = px + cam_x
                    if world_tap_x >= player["x"]:
                        player["facing"] = 1
                        player["step_distance"] = STEP_AMOUNT
                    else:
                        player["facing"] = -1
                        player["step_distance"] = -STEP_AMOUNT
                    tap_effects.append([px, py, 14])
                    last_tap_time = 0
                else:
                    last_tap_time = now
                    last_tap_pos = (px, py)

        elif event.type == pygame.FINGERMOTION:
            if event.finger_id == joy_finger:
                px, py = to_screen_pos(event)
                dx = px - joy_center[0]
                dy = py - joy_center[1]
                dist = math.hypot(dx, dy)
                if dist > joy_radius:
                    dx = dx / dist * joy_radius
                    dy = dy / dist * joy_radius
                joy_knob = [joy_center[0] + dx, joy_center[1] + dy]
                joy_dx = dx / joy_radius

        elif event.type == pygame.FINGERUP:
            if event.finger_id == joy_finger:
                joy_finger = None
                joy_knob = list(joy_center)
                joy_dx = 0.0
            elif event.finger_id == crouch_finger:
                crouch_finger = None
                player["crouching"] = False

    if not map_menu_open:
        speed_mult = 0.45 if player["crouching"] else 1.0

        if abs(player["step_distance"]) > 0.5:
            step_move = player["step_distance"] * 0.25
            player["x"] += step_move
            player["step_distance"] -= step_move
        else:
            player["step_distance"] = 0.0

        if abs(joy_dx) > 0.15:
            player["x"] += joy_dx * player["speed"] * speed_mult
            player["facing"] = 1 if joy_dx > 0 else -1

        player["vy"] += 0.65
        player["y"] += player["vy"]
        if player["y"] >= GROUND_Y:
            player["y"] = float(GROUND_Y)
            player["vy"] = 0.0
            player["on_ground"] = True

        player["x"] = max(45.0, min(float(WORLD_WIDTH - 45), player["x"]))

        if player["punch_timer"] > 0:
            player["punch_timer"] -= 1
        if player["hurt_timer"] > 0:
            player["hurt_timer"] -= 1

        if current_map == 0:
            for b in birds:
                b["x"] += b["vx"]
                b["wing"] += 0.18
                if b["x"] > WORLD_WIDTH + 60:
                    b["x"] = -60
            if bird_sound and random.random() < 0.004:
                bird_sound.play()

        elif current_map == 1:
            for lf in falling_leaves:
                lf["x"] += lf["vx"] + math.sin(tick * 0.03 + lf["y"] * 0.05) * 0.6
                lf["y"] += lf["vy"]
                if lf["y"] > GROUND_Y:
                    lf["y"] = random.randint(-40, 0)
                    lf["x"] = random.randint(0, WORLD_WIDTH)

        elif current_map == 2:
            for car in night_cars:
                car["x"] += car["vx"]
                if car["x"] > WORLD_WIDTH + 150:
                    car["x"] = -150
                elif car["x"] < -150:
                    car["x"] = WORLD_WIDTH + 150

        # Interaksi musuh random
        punch_reach_x = player["x"] + (42 * player["facing"])
        for en in enemies[:]:
            en["x"] += en["vx"]
            if abs(en["x"] - en["patrol_origin"]) > 140:
                en["vx"] *= -1
            if en["hit_timer"] > 0:
                en["hit_timer"] -= 1

            # Loisa meninju musuh
            if player["punch_timer"] > 6 and abs(punch_reach_x - en["x"]) < 34 and abs(player["y"] - en["y"]) < 50:
                if en["hit_timer"] == 0:
                    en["hp"] -= 15
                    en["hit_timer"] = 10
                    en["x"] += 25 * player["facing"]
                    if en["hp"] <= 0:
                        enemies.remove(en)
                        player["exp"] += 25
                        if player["exp"] >= player["level"] * 50:
                            player["level"] += 1
                            player["hp"] = player["max_hp"]

            # Musuh menyentuh Loisa -> Loisa keserang
            elif abs(player["x"] - en["x"]) < 24 and abs(player["y"] - en["y"]) < 35 and player["hurt_timer"] == 0:
                player["hp"] = max(10, player["hp"] - 10)
                player["hurt_timer"] = 35
                player["x"] -= 30 * player["facing"]

        if len(enemies) < 3:
            spawn_random_enemies()

    # Render Scene
    if current_map == 0:
        draw_map_beach(cam_x, tick)
    elif current_map == 1:
        draw_map_sunset(cam_x, tick)
    else:
        draw_map_night_city(cam_x, tick)

    for eff in tap_effects[:]:
        pygame.draw.circle(screen, (255, 255, 255), (eff[0], eff[1]), 20 - eff[2], 2)
        eff[2] -= 1
        if eff[2] <= 0:
            tap_effects.remove(eff)

    draw_enemies(cam_x)
    draw_loisa(player, cam_x)
    draw_transparent_controls()
    draw_hud_and_minimap()

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()

