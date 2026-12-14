import pygame
import numpy as np
import math
import random

ASCII_CHARS = " .:-=+*#%@"
GLITCH_CHARS = "01#$%&@?/\\|[]"
COLOR_STEP = 12


class Spring:
    def __init__(self, value=0.0):
        self.value = value
        self.speed = 0.0

    def track(self, target, rate, dt):
        decay_rate = 0.30 * rate
        frequency = 0.88 * rate
        decay = math.exp(-decay_rate * dt)
        cosine = math.cos(frequency * dt)
        sine = math.sin(frequency * dt)
        delta = self.value - target
        v_term = (self.speed + decay_rate * delta) / frequency
        self.value = target + (delta * cosine + v_term * sine) * decay
        self.speed = (self.speed * cosine - (delta * frequency + v_term * decay_rate) * sine) * decay


def create_sounds():
    try:
        sample_rate = 44100
        pygame.mixer.init(frequency=sample_rate, size=-16, channels=2, buffer=1024)

        def to_sound(wave_mono):
            wave_int16 = np.clip(wave_mono * 32767, -32768, 32767).astype(np.int16)
            stereo = np.column_stack((wave_int16, wave_int16))
            return pygame.sndarray.make_sound(stereo)

        t_d = np.linspace(0, 2.0, int(sample_rate * 2.0), endpoint=False)
        drone = (
            0.55 * np.sin(2 * np.pi * 52.0 * t_d) +
            0.30 * np.sin(2 * np.pi * 53.5 * t_d) +
            0.15 * np.sin(2 * np.pi * 104.0 * t_d)
        ) * 0.13

        t_g = np.linspace(0, 0.32, int(sample_rate * 0.32), endpoint=False)
        freq_sweep = 480.0 * np.exp(-t_g * 14.0) + 45.0
        phase = 2 * np.pi * np.cumsum(freq_sweep) / sample_rate
        noise = np.random.uniform(-1.0, 1.0, len(t_g))
        crushed = np.round(np.sin(phase) * 4.0) / 4.0
        glitch_wave = (0.65 * crushed + 0.35 * noise) * np.exp(-t_g * 9.0) * 0.42

        t_b = np.linspace(0, 0.14, int(sample_rate * 0.14), endpoint=False)
        blink_wave = np.sin(2 * np.pi * (90.0 - 40.0 * (t_b / 0.14)) * t_b) * np.exp(-t_b * 28.0) * 0.16

        return to_sound(drone), to_sound(glitch_wave), to_sound(blink_wave)
    except Exception:
        return None, None, None


def build_grid(width, height):
    # Масштабируем размер сетки под экран телефона (~90 строк по высоте для стабильных 60 FPS)
    cell_h = max(6, height // 90)
    cell_w = max(4, int(cell_h * 0.65))
    cols = width // cell_w
    rows = height // cell_h
    x_1d = np.linspace(-1.0, 1.0, cols, dtype=np.float32)
    y_1d = np.linspace(-1.0, 1.0, rows, dtype=np.float32)
    base_nx, base_ny = np.meshgrid(x_1d, y_1d)
    px_grid, py_grid = np.meshgrid(
        np.arange(0, cols * cell_w, cell_w, dtype=np.int32),
        np.arange(0, rows * cell_h, cell_h, dtype=np.int32)
    )
    return cols, rows, base_nx, base_ny, px_grid, py_grid, cell_h


def main():
    pygame.init()
    snd_drone, snd_glitch, snd_blink = create_sounds()
    if snd_drone:
        snd_drone.play(loops=-1)

    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    cur_w, cur_h = screen.get_size()
    clock = pygame.time.Clock()

    COLS, ROWS, BASE_NX, BASE_NY, PX_GRID, PY_GRID, cell_h = build_grid(cur_w, cur_h)
    font = pygame.font.SysFont("monospace", max(8, cell_h + 1), bold=True)
    glyph_cache = {}

    def get_glyph(char, r, g, b):
        key = (char, int(r), int(g), int(b))
        surf = glyph_cache.get(key)
        if surf is None:
            surf = font.render(char, False, (key[1], key[2], key[3])).convert_alpha()
            glyph_cache[key] = surf
        return surf

    rng = np.random.default_rng()
    spring_x = Spring(0.0)
    spring_y = Spring(0.0)
    pupil_spring = Spring(1.0)

    blink_timer = 0.0
    next_blink = 3.5
    blink_sound_played = False
    glitch_timer = 0.0
    ascii_len = len(ASCII_CHARS) - 1
    eye_width = 0.88
    eye_height = 0.62

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        dt = min(dt, 0.05)
        time_sec = pygame.time.get_ticks() / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                glitch_timer = 0.35
                if snd_glitch:
                    snd_glitch.play()

        mouse_pressed = pygame.mouse.get_pressed()[0]
        if glitch_timer > 0:
            glitch_timer = max(0.0, glitch_timer - dt)
        glitch_power = max(glitch_timer / 0.35, 0.45 if mouse_pressed else 0.0)

        target_pupil = 0.42 if mouse_pressed else 1.0
        pupil_spring.track(target_pupil, rate=24.0, dt=dt)

        mx, my = pygame.mouse.get_pos()
        spring_x.track((mx / cur_w) * 2.0 - 1.0, rate=18.0, dt=dt)
        spring_y.track((my / cur_h) * 2.0 - 1.0, rate=18.0, dt=dt)

        blink_timer += dt
        blink = 1.0
        if blink_timer > next_blink:
            if not blink_sound_played and snd_blink:
                snd_blink.play()
                blink_sound_played = True
            t_b = (blink_timer - next_blink) / 0.18
            if t_b < 1.0:
                blink = abs(math.cos(t_b * math.pi))
            else:
                blink_timer = 0.0
                next_blink = random.uniform(3.0, 6.5)
                blink_sound_played = False

        screen.fill((4, 2, 2))
        if blink > 0.02:
            nx = BASE_NX.copy()
            if glitch_power > 0.05:
                shift_mask = rng.random(ROWS) < (glitch_power * 0.45)
                if np.any(shift_mask):
                    shifts = rng.uniform(-0.10, 0.10, size=np.sum(shift_mask)).astype(np.float32) * glitch_power
                    nx[shift_mask] += shifts[:, None]

            ny_eye = BASE_NY / blink
            abs_nx = np.abs(nx)
            abs_ny_eye = np.abs(ny_eye)
            lid_curve = eye_height * np.power(np.maximum(0.0, 1.0 - (nx / eye_width) ** 2), 1.15)
            inside_eye = (abs_nx <= eye_width) & (abs_ny_eye <= lid_curve)

            brightness = np.zeros((ROWS, COLS), dtype=np.float32)
            R = np.zeros((ROWS, COLS), dtype=np.float32)
            G = np.zeros((ROWS, COLS), dtype=np.float32)
            B = np.zeros((ROWS, COLS), dtype=np.float32)

            outside_eye = ~inside_eye
            bx = np.floor(nx * 28.0) / 28.0
            by = np.floor(BASE_NY * 22.0) / 22.0
            block_wave = np.sin(bx * 31.0 + np.floor(time_sec * 8.0) * 1.7) * np.cos(by * 27.0 - np.floor(time_sec * 6.0) * 2.3)
            fine_wave = np.sin(nx * 65.0 - time_sec * 10.0) * np.cos(BASE_NY * 45.0 + time_sec * 7.0)

            dist_center = np.sqrt((nx * 0.9) ** 2 + (BASE_NY * 1.1) ** 2)
            proximity = np.clip(1.35 - dist_center, 0.1, 1.0)
            spawn_chance = (0.14 * proximity) + glitch_power * 0.25

            rand_bg = rng.random((ROWS, COLS), dtype=np.float32)
            bg_active = outside_eye & (rand_bg < spawn_chance) & ((block_wave + fine_wave * 0.5) > 0.22)

            if np.any(bg_active):
                b_bg = rng.uniform(0.25, 0.85, size=np.sum(bg_active)).astype(np.float32)
                is_bright_block = (block_wave[bg_active] > 0.55) & (rng.random(np.sum(bg_active)) < 0.35)
                brightness[bg_active] = b_bg

                r_vals = np.where(is_bright_block, 235.0 * b_bg, (165.0 + glitch_power * 80.0) * b_bg)
                g_vals = np.where(is_bright_block, 195.0 * b_bg, 22.0 * b_bg)
                b_vals = np.where(is_bright_block, 200.0 * b_bg, 32.0 * b_bg)

                R[bg_active] = np.minimum(255.0, r_vals)
                G[bg_active] = np.minimum(255.0, g_vals)
                B[bg_active] = np.minimum(255.0, b_vals)

            aspect = (cur_w / cur_h) * 0.82
            ix = nx - spring_x.value * 0.32
            iy = ny_eye - spring_y.value * 0.22
            dist = np.sqrt((ix * aspect) ** 2 + iy ** 2)

            safe_lid = np.maximum(lid_curve, 0.001)
            top_shadow = np.clip(1.0 - np.maximum(0.0, -ny_eye / safe_lid) ** 2.2 * 0.65, 0.2, 1.0)
            bottom_shadow = np.clip(1.0 - np.maximum(0.0, ny_eye / safe_lid) ** 2.8 * 0.55, 0.25, 1.0)
            corner_shadow = np.clip(1.0 - (abs_nx / eye_width) ** 2.6 * 0.75, 0.15, 1.0)
            edge_shadow = top_shadow * bottom_shadow * corner_shadow

            ps = pupil_spring.value
            pupil_radius = 0.20 * ps
            iris_radius = 0.52

            is_pupil = inside_eye & (dist < pupil_radius)
            is_iris = inside_eye & (~is_pupil) & (dist < iris_radius)
            is_sclera = inside_eye & (~is_pupil) & (~is_iris)

            if np.any(is_sclera):
                warp_x = nx + 0.07 * np.sin(ny_eye * 14.0 + nx * 6.0)
                warp_y = ny_eye + 0.07 * np.cos(nx * 16.0 - ny_eye * 8.0)

                v1 = np.abs(np.sin(warp_x * 19.0 + warp_y * 11.0))
                v2 = np.abs(np.cos(warp_x * 27.0 - warp_y * 17.0))
                v3 = np.abs(np.sin(warp_y * 34.0 + np.sin(warp_x * 20.0) * 1.4))

                vein_mask = (v1 > 0.968) | (v2 > 0.974) | ((v3 > 0.98) & (abs_nx > 0.25))
                is_vein = is_sclera & vein_mask & (dist > iris_radius + 0.01)
                is_white = is_sclera & (~is_vein)

                sphere_shade = np.clip(1.12 - 0.45 * (nx ** 2 + ny_eye ** 2), 0.45, 1.0)
                b_white = 0.86 * sphere_shade * edge_shadow
                val = 228.0 * b_white
                tint = 1.0 - glitch_power * 0.30

                brightness[is_white] = b_white[is_white]
                R[is_white] = val[is_white]
                G[is_white] = val[is_white] * 0.88 * tint
                B[is_white] = val[is_white] * 0.88 * tint

                b_vein = (0.68 + glitch_power * 0.25) * sphere_shade * edge_shadow
                brightness[is_vein] = np.minimum(1.0, b_vein[is_vein])
                R[is_vein] = np.minimum(255.0, 195.0 * b_vein[is_vein])
                G[is_vein] = 28.0 * b_vein[is_vein]
                B[is_vein] = 35.0 * b_vein[is_vein]

            if np.any(is_iris):
                angle = np.arctan2(iy, ix * aspect)
