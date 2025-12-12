import pygame
import math
pygame.init()
pygame.mixer.init()  # Initialise le système audio

# =======================
# 🎵 Gestionnaire Audio
# =======================
class AudioManager:
    def __init__(self):
        self.music_volume = 0.7
        self.sfx_volume = 0.8
        self.sounds = {}
        self.current_music = None
        self.load_sounds()
    
    def load_sounds(self):
        """Charge tous les effets sonores"""
        try:
            # Musiques de fond
            self.sounds['music_menu'] = pygame.mixer.Sound('assets/audio/music_menu.wav')
            self.sounds['music_level'] = pygame.mixer.Sound('assets/audio/music_level.wav')
            self.sounds['music_boss'] = pygame.mixer.Sound('assets/audio/music_boss.wav')
            self.sounds['music_victory'] = pygame.mixer.Sound('assets/audio/music_victory.wav')
            
            # Effets sonores du joueur
            self.sounds['jump1'] = pygame.mixer.Sound('assets/audio/jump1.wav')
            self.sounds['jump2'] = pygame.mixer.Sound('assets/audio/jump2.wav')
            self.sounds['jumpland'] = pygame.mixer.Sound('assets/audio/jumpland.wav')
            self.sounds['glide'] = pygame.mixer.Sound('assets/audio/glide.wav')
            
            # Collectibles et progression
            self.sounds['letter_collect'] = pygame.mixer.Sound('assets/audio/letter_collect.wav')
            self.sounds['level_complete'] = pygame.mixer.Sound('assets/audio/level_complete.wav')
            
            # Combat
            self.sounds['arrow_shoot'] = pygame.mixer.Sound('assets/audio/arrow_shoot.wav')
            self.sounds['arrow_hit'] = pygame.mixer.Sound('assets/audio/arrow_hit.wav')
            self.sounds['enemy_die'] = pygame.mixer.Sound('assets/audio/enemy_die.wav')
            self.sounds['take_damage'] = pygame.mixer.Sound('assets/audio/take_damage.wav')
            
            # UI
            self.sounds['ui_select'] = pygame.mixer.Sound('assets/audio/ui_select.wav')
            self.sounds['ui_confirm'] = pygame.mixer.Sound('assets/audio/ui_confirm.wav')
            
            # Défaite
            self.sounds['death'] = pygame.mixer.Sound('assets/audio/death.wav')
            
            print("✓ Sons chargés avec succès")
        except FileNotFoundError as e:
            print(f"⚠️ Fichier audio manquant: {e}")
            print("Les sons seront désactivés")
    
    def play_sfx(self, sound_name, volume_mult=1.0):
        """Joue un effet sonore"""
        if sound_name in self.sounds:
            sound = self.sounds[sound_name]
            sound.set_volume(self.sfx_volume * volume_mult)
            sound.play()
    
    def play_music(self, music_name, loops=-1):
        """Joue une musique en boucle"""
        if music_name in self.sounds:
            if self.current_music != music_name:
                pygame.mixer.music.load(f'assets/audio/{music_name}.wav')
                pygame.mixer.music.set_volume(self.music_volume)
                pygame.mixer.music.play(loops)
                self.current_music = music_name
    
    def stop_music(self):
        """Arrête la musique"""
        pygame.mixer.music.stop()
        self.current_music = None
    
    def set_music_volume(self, volume):
        """Ajuste le volume de la musique (0.0 à 1.0)"""
        self.music_volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.music_volume)
    
    def set_sfx_volume(self, volume):
        """Ajuste le volume des effets sonores (0.0 à 1.0)"""
        self.sfx_volume = max(0.0, min(1.0, volume))

# Créer l'instance du gestionnaire audio
audio_manager = AudioManager()

# =======================
# 📜 Police pour la lettre
# =======================
LETTER_FONT = pygame.font.SysFont('Arial', 64, bold=True)

# =======================
# 🎮 Paramètres du jeu
# =======================
WIDTH, HEIGHT = 1200, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# =======================
# ⚙️ Variables globales
# =======================
gravity = 0.8
friction = 0.8
glide_unlocked = False
camera_x = 0
jump_was_pressed = False
death_count = 0 # Ajout du compteur de morts global
ignore_deaths_during_transition = False  
# Nouveaux globals pour bandeau / bravo / écran final
level_banner_text = ""
level_banner_timer = 0.0
show_level_bravo = False
level_bravo_timer = 0.0
final_screen = False
final_time = 0.0
final_screen_timer = 0.0  # Timer pour l'affichage du "press R"
show_press_r = False  # Flag pour afficher "press R"
game_start_time = None
has_started_moving = False  # Nouveau flag pour détecter le premier mouvement
show_start_screen = True  # Flag pour afficher l'écran d'accueil
respawn_timer = 0.0
is_respawning = False
bravo_fade_timer = 0.0
BRAVO_FADE_DURATION = 0.5
# =======================
# 🧍 Classe Joueur
# =======================
class Player:
    def __init__(self):
        self.w, self.h = 40, 70
        self.x = 100
        self.y = 50
        self.vx = 0 
        self.vy = 0
        self.on_ground = False
        self.jumps_remaining = 1
        self.land_cooldown = 0.0
        self.color = (155, 89, 182)
        self.speed = 4
        self.jump_power = 14
        self.cape_angle = 0
  
    def reset(self):
        self.x = 100
        self.y = 50
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.jumps_remaining = 1
        self.land_cooldown = 0.0
player = Player()

# =======================
# 🧱 Structure des niveaux
# =======================
class Level:
    def __init__(self, length, letter, platforms, letter_pos=None, background_path=None):
        # Accept either:
        #   Level(length, letter, platforms, (x,y), "bg.png")
        # or mistakenly: Level(length, letter, platforms, "bg.png")
        # In the latter case treat the 4th arg as background_path.
        if isinstance(letter_pos, str) and background_path is None:
            background_path = letter_pos
            letter_pos = None

        self.length = length
        self.letter = letter
        self.platforms = platforms
        # default letter position near the right/bottom if not provided
        if letter_pos is None:
            self.letter_pos = (max(100, length - 150), max(100, HEIGHT - 150))
        else:
            self.letter_pos = letter_pos

        self.letter_collected = False
        self.letter_animation_y = 0
        
        self.background_path = background_path
        self.background = None
        if background_path:
            try:
                self.background = pygame.image.load(background_path).convert()
                self.background = pygame.transform.scale(self.background, (WIDTH, HEIGHT))
            except Exception as e:
                print(f"⚠️ Impossible de charger le fond : {background_path}  — {e}")
def reset_level(level):
    """Réinitialise l'état d'un niveau"""
    level.letter_collected = False
    level.letter_animation_y = 0

def reset_all_levels():
    """Réinitialise tous les niveaux"""
    for level in levels:
        reset_level(level)
# =======================
# 🌍 Liste des niveaux
# =======================
levels = [
    Level(2200, 'P', [pygame.Rect(0, 620, 1750, 40), pygame.Rect(0, 120, 160, 16), pygame.Rect(1800, 520, 400, 40)], (2200 - 150, 620 - 130),"assets/backgrounds/forest1.png"),
    Level(2400, 'E', [pygame.Rect(0, 620, 1750, 40), pygame.Rect(0, 120, 160, 16), pygame.Rect(1800, 520, 400, 40)], (2200 - 150, 620 - 130),"assets/backgrounds/forest2.png"),
    Level(2200, 'S', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest.png"),
    Level(2200, 'U', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest10.png"),
    Level(2200, 'R', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest3.png"),
    Level(3000, 'T', [pygame.Rect(0, 620, 1750, 40), pygame.Rect(0, 120, 160, 16), pygame.Rect(1800, 520, 400, 40)], (2200 - 150, 520 - 130), "assets/backgrounds/forest4.png"),
    Level(3200, 'A', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest7.png"),
    Level(3400, 'E', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest8.png"),
    Level(3600, 'O', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest9.png"),
    Level(3800, 'M', [pygame.Rect(0, 620, 2200, 40)], (2200 - 150, 620 - 130), "assets/backgrounds/forest6.png")
]

# Normalise letter_pos pour tous les niveaux (protège contre string/typo)
def _normalize_levels_letter_pos():
    for lvl in levels:
        lp = getattr(lvl, "letter_pos", None)
        if isinstance(lp, (tuple, list)) and len(lp) >= 2:
            try:
                x = int(lp[0])
                y = int(lp[1])
                lvl.letter_pos = (x, y)
                continue
            except Exception:
                pass
        # fallback par défaut si invalide
        lvl.letter_pos = (max(100, lvl.length - 150), max(100, HEIGHT - 100))

_normalize_levels_letter_pos()

current_level_index = 0
current_level = levels[current_level_index]
# =======================
# écran d'accueil
# =======================
def draw_start_screen(screen):
    screen.fill((0, 0, 0))  # Fond noir

    # Titre
    font_title = pygame.font.Font("assets/fonts/PLANK.ttf", 96)
    title_text = font_title.render("Bienvenue", True, (180, 20, 20))
    screen.blit(title_text, (WIDTH//2 - title_text.get_width()//2, HEIGHT//2 - 100))

    # Prompt clignotant
    font_prompt = pygame.font.SysFont("Arial", 36, bold=True)
    prompt_text = font_prompt.render("Appuyez sur une touche pour commencer", True, (255, 255, 255))

    # Animation clignotante
    alpha = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 255
    prompt_surface = pygame.Surface(prompt_text.get_size(), pygame.SRCALPHA)
    prompt_surface.blit(prompt_text, (0, 0))
    prompt_surface.set_alpha(alpha)
    screen.blit(prompt_surface, (WIDTH//2 - prompt_text.get_width()//2, HEIGHT//2 + 50))

    # Contrôles fixes
    controls_font = pygame.font.SysFont("Arial", 28)
    controls_lines = [
        "← et → ou Q et D",
        "Espace, Z ou ↑ pour sauter ",
        " (double saut possible)",
        "R pour recommencer"
    ]
    for i, line in enumerate(controls_lines):
        control_text = controls_font.render(line, True, (255, 255, 255))
        screen.blit(control_text, (WIDTH//2 - control_text.get_width()//2, HEIGHT//2 + 100 + i*30))

# =======================
# 🧍‍♂️ Dessin joueur
# =======================
def draw_player_with_cape(screen, player, direction, walk_time):
    global camera_x  # variable existante dans ton code

    # Taille doublée
    px = player.x - camera_x
    py = player.y - player.h  # ajuste y pour que le dessin soit aligné au sol
    w = player.w * 2
    h = player.h * 2

    is_rising = player.vy < -1
    is_falling = player.vy > 1
    speed_abs = abs(player.vx)

    # --- Cape ---
    target_sway = 0.0
    if player.on_ground:
        target_sway = math.sin(walk_time) * 0.08
    elif player.vy < 0:
        target_sway = math.sin(walk_time * 0.5) * 0.05
    elif player.vy > 0:
        target_sway = math.sin(walk_time * 0.8) * 0.01

    target_tilt = 0.0
    if player.vy < -1:
        target_tilt = -0.25
    elif player.vy > 1:
        target_tilt = 1.5

    if not hasattr(player, "cape_angle"):
        player.cape_angle = 0.0

    speed_factor = 0.01 if player.vy < -1 else 0.15
    player.cape_angle += (target_sway + target_tilt - player.cape_angle) * speed_factor

    dir_sign = 1 if direction == 'right' else -1
    cape_angle = player.cape_angle * dir_sign

    # Positions cape
    neck_y = py + h * 0.35
    back_x = px + (w * 0.25 if direction == 'right' else w * 0.75)
    gap = w * 0.05
    cape_len = h * 0.63
    cape_width = w * 0.55

    # Points cape
    local_pts = [
        (-gap * dir_sign, 0),
        (-cape_width * 0.6 * dir_sign, cape_len * 0.35),
        (-cape_width * 0.45 * dir_sign, cape_len),
        (cape_width * 0.08 * dir_sign, cape_len),
        (-cape_width * 0.35 * dir_sign, cape_len * 0.42),
        (-gap * dir_sign, h * 0.01)
    ]

    cos_a = math.cos(cape_angle)
    sin_a = math.sin(cape_angle)

    def rot_translate(pt):
        x0, y0 = pt
        xr = x0 * cos_a - y0 * sin_a
        yr = x0 * sin_a + y0 * cos_a
        return (int(back_x + xr), int(neck_y + yr))

    cape_points = [rot_translate(p) for p in local_pts]
    pygame.draw.polygon(screen, (192, 57, 43), cape_points)

    # Col
    collar_top = py + h * 0.32
    collar_bottom = py + h * 0.39
    collar_pts = [
        (px + w * 0.25, collar_bottom),
        (px + w * 0.5, collar_top),
        (px + w * 0.75, collar_bottom)
    ]
    pygame.draw.polygon(screen, (168, 50, 50), collar_pts)

    # Corps
    body_rect = pygame.Rect(int(px + w * 0.25), int(py + h * 0.38), int(w * 0.50), int(h * 0.4))
    pygame.draw.rect(screen, player.color, body_rect)

    # "M" rouge
    mX = px + w * 0.38
    mY = py + h * 0.45
    mW = w * 0.24
    mH = h * 0.18
    m_pts = [
        (mX, mY + mH),
        (mX + mW * 0.15, mY),
        (mX + mW * 0.5, mY + mH * 0.5),
        (mX + mW * 0.85, mY),
        (mX + mW, mY + mH),
        (mX + mW * 0.85, mY + mH),
        (mX + mW * 0.5, mY + mH * 0.45),
        (mX + mW * 0.15, mY + mH)
    ]
    pygame.draw.polygon(screen, (229, 9, 20), [(int(x), int(y)) for (x, y) in m_pts])

    # --- Jambes rallongées ---
    legY = py + h * 0.76  # Point d'attache juste sous la ceinture
    legH = h * 0.35  # rallonge 
    legW = w * 0.16
    legFrontX = px + (w * 0.66 if direction == 'right' else w * 0.34)
    legBackX = px + (w * 0.34 if direction == 'right' else w * 0.66)

    # Amplitude qui se cale moins vite à la vitesse de marche
    target_legAmp = 0.25 if (player.on_ground and abs(player.vx) > 0.1) else 0.0
    if not hasattr(player, 'current_legAmp'):
        player.current_legAmp = 0.0
    player.current_legAmp += (target_legAmp - player.current_legAmp) * 0.1  # Transition progressive
    
    # Jambe avant avec plus d'amplitude et désynchronisée
    baseFront = math.sin(walk_time * 0.25 + 0.25)  # Déphasage de 0.25 pour désynchroniser
    baseBack = math.sin(walk_time * 0.25)
    
    angFront = baseFront * player.current_legAmp * 1.15  # 15% d'amplitude en plus
    angBack = -baseBack * player.current_legAmp

    draw_rotated_rect(screen, (37, 52, 68), legBackX, legY, legW, legH, angBack, anchor='top')
    draw_rotated_rect(screen, (44, 62, 80), legFrontX, legY, legW, legH, angBack, anchor='top')
    
# Ceinture - descendue pour coller aux jambes
    belt_rect = pygame.Rect(int(px + w * 0.25), int(py + h * 0.76), int(w * 0.5), int(h * 0.08))
    pygame.draw.rect(screen, (212, 167, 106), belt_rect)
    if direction == 'right':
        pygame.draw.rect(screen, (139, 90, 43), (int(px + w * 0.58), int(py + h * 0.76), int(w * 0.10), int(h * 0.08)))
    else:
        pygame.draw.rect(screen, (139, 90, 43), (int(px + w * 0.32), int(py + h * 0.76), int(w * 0.10), int(h * 0.08)))

    # Tête
    pygame.draw.circle(screen, (241, 194, 125), (int(px + w / 2), int(py + h * 0.25)), int(w * 0.2))

    # Cheveux
    hair_pts = [
        (px + w * 0.28, py + h * 0.15),
        (px + w * 0.40, py + h * 0.05),
        (px + w * 0.55, py + h * 0.10),
        (px + w * 0.70, py + h * 0.12),
        (px + w * 0.72, py + h * 0.22),
        (px + w * 0.60, py + h * 0.18),
        (px + w * 0.48, py + h * 0.22),
        (px + w * 0.35, py + h * 0.25)
    ]
    pygame.draw.polygon(screen, (227, 165, 91), [(int(x), int(y)) for x, y in hair_pts])

    # Yeux
    eye_w = int(w * 0.045)
    if direction == 'right':
        pygame.draw.rect(screen, (34, 34, 34), (int(px + w * 0.56), int(py + h * 0.23), eye_w, eye_w))
    else:
        pygame.draw.rect(screen, (34, 34, 34), (int(px + w * 0.40), int(py + h * 0.23), eye_w, eye_w))

    # Bouche
    mouth_radius = w * 0.05
    mouthY = py + h * 0.30 # Position verticale
    mouthX = px + (w * 0.61 if direction == 'right' else w * 0.39) # Décalage latéral
    mouth_pts = []
    for i in range(8):
        t = (i / 7.0) * math.pi
        mx = mouthX + math.cos(t) * mouth_radius
        my = mouthY + math.sin(t) * mouth_radius * 0.3
        mouth_pts.append((int(mx), int(my)))
    pygame.draw.lines(screen, (226, 158, 138), False, mouth_pts, 2)

# =======================
# 🌄 Dessin des bras
# =======================
def draw_arms_py(screen, player, direction, walk_time, is_rising, is_falling, camera_x_local):
    px = player.x - camera_x_local
    py = player.y - player.h  # Ajusté pour correspondre au système de draw_player_with_cape
    w = player.w * 2  # Largeur du bras
    h = player.h * 2.1  # Longueur du bras
    shoulderY = py + h * 0.36  # Position Y des épaules
    armWidth = w * 0.10  # Largeur du bras
    armLen = h * 0.22  # Longueur du bras

    # Vitesse de balancement des bras (indépendante des jambes)
    arm_walk_speed = 0.35  # Plus rapide que les jambes (jambes = 0.25)
    
    # Oscillation des bras pendant la marche (alternance naturelle)
    if player.on_ground and abs(player.vx) > 0.1:
        # Bras avant et arrière inversés avec un déphasage de π
        armFrontOscillation = math.sin(walk_time * arm_walk_speed) * 0.5
        armBackOscillation = math.sin(walk_time * arm_walk_speed + math.pi) * 0.5  # Déphasé de 180°
    else:
        armFrontOscillation = 0.0
        armBackOscillation = 0.0

    # Transition fluide pour le saut/chute avec interpolation
    if not hasattr(player, 'current_arm_angle_front'):
        player.current_arm_angle_front = 0.0
        player.current_arm_angle_back = 0.0

    if is_rising:
        target_front = -0.9
        target_back = -0.7
        lerp_speed = 0.2  # Transition rapide vers le haut
    elif is_falling:
        target_front = -0.3  # Moins bas pour plus de fluidité
        target_back = -0.2
        lerp_speed = 0.07  # Transition lente = plus fluide
    else:
        target_front = armFrontOscillation
        target_back = armBackOscillation
        lerp_speed = 0.1  # Transition modérée pour la marche

    # Interpolation pour des mouvements fluides
    player.current_arm_angle_front += (target_front - player.current_arm_angle_front) * lerp_speed
    player.current_arm_angle_back += (target_back - player.current_arm_angle_back) * lerp_speed

    # Position des épaules selon la direction
    if direction == 'right':
        shoulderFrontX = px + w * 0.65
        shoulderBackX = px + w * 0.30
        frontAngle = player.current_arm_angle_front
        backAngle = player.current_arm_angle_back
    else:
        shoulderFrontX = px + w * 0.30
        shoulderBackX = px + w * 0.70
        frontAngle = -player.current_arm_angle_front
        backAngle = -player.current_arm_angle_back

    # Bras arrière et avant
    draw_rotated_rect(screen, (232, 185, 122), shoulderBackX, shoulderY, armWidth, armLen, frontAngle, anchor='top')
    draw_rotated_rect(screen, (241, 194, 125), shoulderFrontX, shoulderY, armWidth, armLen, frontAngle, anchor='top')
# =======================
# 🌄 utilitaire : dessine un rectangle centré puis le tourne 
# =======================
# (approximation pour jambe/bras)

def draw_rotated_rect(surface, color, cx, cy, w, h, angle_rad, anchor='center'):
    rect_surf = pygame.Surface((int(w), int(h)), pygame.SRCALPHA)
    rect_surf.fill(color)
    # rotation
    ang_deg = -math.degrees(angle_rad)  # pygame rotate tourne sens inverse
    rotated = pygame.transform.rotate(rect_surf, ang_deg)
    rw, rh = rotated.get_size()
    if anchor == 'center':
        dest = (int(cx - rw // 2), int(cy - rh // 2))
    else:  # top anchor
        dest = (int(cx - rw // 2), int(cy))
    surface.blit(rotated, dest)

# =======================
# 🌄 Dessin du niveau
# =======================
def draw_level(screen, level):
    # Fond défilant
    if level.background:
        bg_width = level.background.get_width()
        rel_x = camera_x * 0.5 % bg_width
        screen.blit(level.background, (-rel_x, 0))
        screen.blit(level.background, (-rel_x + bg_width, 0))
    else:
        screen.fill((135, 206, 235))  # bleu ciel par défaut

    # Plateformes stylisées
    for platform in level.platforms:
        x = platform.x - camera_x
        y = platform.y
        w = platform.width
        h = platform.height
        
        # Couleur principale (brun/terre)
        main_color = (139, 90, 43)
        dark_color = (101, 67, 33)
        light_color = (160, 110, 60)
        grass_color = (34, 139, 34)
        grass_dark = (20, 100, 20)
        
        # Dessiner la terre (corps principal)
        pygame.draw.rect(screen, main_color, (x, y, w, h))
        
        # Bordure supérieure claire (effet 3D)
        pygame.draw.rect(screen, light_color, (x, y, w, 3))
        
        # Bordure sombre en bas et à droite (ombre)
        pygame.draw.rect(screen, dark_color, (x, y + h - 3, w, 3))
        pygame.draw.rect(screen, dark_color, (x + w - 3, y, 3, h))
        
        # Herbe sur le dessus
        pygame.draw.rect(screen, grass_color, (x, y - 6, w, 6))
        
        # Détails d'herbe (petites pointes)
        for i in range(int(x), int(x + w), 12):
            # Brins d'herbe alternés
            pygame.draw.polygon(screen, grass_dark, [
                (i, y),
                (i + 4, y - 8),
                (i + 8, y)
            ])
        
        # Texture de la terre (petits points)
        for i in range(int(x + 10), int(x + w - 10), 20):
            for j in range(int(y + 8), int(y + h - 8), 15):
                pygame.draw.circle(screen, dark_color, (i, j), 2)
                pygame.draw.circle(screen, light_color, (i + 8, j + 5), 1)

    # Lettre finale
    if not level.letter_collected or level.letter_animation_y < 50:
        letter_x = level.letter_pos[0] - camera_x
        letter_y = level.letter_pos[1] - level.letter_animation_y
        text = LETTER_FONT.render(level.letter, True, (255, 215, 0))
        screen.blit(text, (letter_x, letter_y))
        
# =======================
# 🔁 Mise à jour du joueur
# =======================
def update(keys, dt):
    global bravo_fade_timer, bravo_fade_active
    global camera_x, jump_was_pressed, death_count, ignore_deaths_during_transition
    global show_level_bravo, level_bravo_timer, final_screen, final_time
    global game_start_time, has_started_moving
    global is_respawning, respawn_timer, glide_unlocked

    # ==============================
    # 🚫 Blocage mouvement pendant BRAVO
    # ==============================
    if show_level_bravo:
        bravo_fade_timer += dt
        player.vx = 0
        player.vy = 0
        
    # ==============================
    # 🏁 Détection du premier mouvement
    # ==============================
    if not has_started_moving and not final_screen:
        if any([keys[pygame.K_LEFT], keys[pygame.K_RIGHT], keys[pygame.K_q], 
                keys[pygame.K_d], keys[pygame.K_SPACE], keys[pygame.K_UP], keys[pygame.K_z]]):
            has_started_moving = True
            game_start_time = pygame.time.get_ticks() / 1000.0
            audio_manager.play_music('music_level')
    # ==============================
    # ⚙️ Constantes gameplay
    # ==============================
    ACCEL = 0.5
    MAX_SPEED = 6
    AIR_CONTROL = 0.6
    JUMP_POWER = 18
    GRAVITY = 0.65
    FALL_MULT = 0.75
    FRICTION = 0.8
    COYOTE_TIME = 0.12        # délai pour sauter après avoir quitté le sol
    JUMP_BUFFER = 0.12        # délai pour prendre en compte un saut appuyé avant d'atterrir

    jump_pressed = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_z]

    # ==============================
    # 🧠 Timers de saut
    # ==============================
    if not hasattr(player, "coyote_timer"):
        player.coyote_timer = 0.0
        player.jump_buffer = 0.0

    # mise à jour du coyote time
    if player.on_ground:
        player.coyote_timer = COYOTE_TIME
    else:
        player.coyote_timer = max(0.0, player.coyote_timer - dt)

    # mise à jour du buffer d’entrée
    if jump_pressed:
        player.jump_buffer = JUMP_BUFFER
    else:
        player.jump_buffer = max(0.0, player.jump_buffer - dt)
    # ==============================
    # 🏃 Mouvement horizontal
    # ==============================
    if keys[pygame.K_LEFT] or keys[pygame.K_q]:
        if player.on_ground:
            player.vx = max(player.vx - ACCEL, -MAX_SPEED)
        else:
            player.vx = max(player.vx - ACCEL * AIR_CONTROL, -MAX_SPEED)
    elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        if player.on_ground:
            player.vx = min(player.vx + ACCEL, MAX_SPEED)
        else:
            player.vx = min(player.vx + ACCEL * AIR_CONTROL, MAX_SPEED)
    else:
        player.vx *= FRICTION

        # ==============================
    # 🦘 Gestion du saut + double saut fiable
    # ==============================
    was_on_ground = player.on_ground

    can_jump = player.on_ground or player.coyote_timer > 0 or player.jumps_remaining > 0

    if jump_pressed and not jump_was_pressed and can_jump:
        if player.on_ground or player.coyote_timer > 0:
            # Premier saut
            player.vy = -JUMP_POWER
            player.on_ground = False
            player.jumps_remaining = 1  # autorise le double saut
            player.coyote_timer = 0.0
            audio_manager.play_sfx('jump1')
        elif player.jumps_remaining > 0:
            # Deuxième saut
            player.vy = -JUMP_POWER * 0.7
            player.jumps_remaining -= 1
            player.on_ground = False
            audio_manager.play_sfx('jump2')

    # 🌪️ Gravité et planage amélioré
    if player.vy < 0:
        if not jump_pressed:
         player.vy += gravity * 1.2
        else:
         player.vy += gravity
    elif player.vy > 0:
        if glide_unlocked and jump_pressed:
         player.vy += gravity * 0.1
        else:
         player.vy += gravity * FALL_MULT
    else:
     player.vy += gravity


    # ==============================
    # 🔁 Reset du double saut fiable
    # ==============================
    if player.on_ground and not was_on_ground:
        # atterrissage
        player.jumps_remaining = 1
    elif not player.on_ground and was_on_ground:
        # saut quitté
        player.jumps_remaining = 1


    # ==============================
    # 🌪️ Gravité et planage
    # ==============================
    if player.vy < 0 and not jump_pressed:
        player.vy += GRAVITY
    elif player.vy > 0:
        if glide_unlocked and jump_pressed:
            player.vy += GRAVITY * 0.001
        else:
            player.vy += GRAVITY * FALL_MULT
    else:
        player.vy += GRAVITY

    # ==============================
    # 🧱 Déplacement et collisions X
    # ==============================
    player.x += player.vx
    for platform in current_level.platforms:
        if pygame.Rect(player.x, player.y, player.w, player.h).colliderect(platform):
            if player.vx > 0:
                player.x = platform.x - player.w
            elif player.vx < 0:
                player.x = platform.x + platform.width
            player.vx = 0

    # ==============================
    # 🧱 Déplacement et collisions Y
    # ==============================
    player.y += player.vy
    player.on_ground = False
    for platform in current_level.platforms:
        if pygame.Rect(player.x, player.y, player.w, player.h).colliderect(platform):
            if player.vy > 0:
                player.y = platform.y - player.h
                player.vy = 0
                player.on_ground = True
                player.land_cooldown = 0.0  # petit délai pour stabilité
                if player.vy > 5:
                    audio_manager.play_sfx('jumpland', volume_mult=0.5)
            elif player.vy < 0:
                player.y = platform.y + platform.height
                player.vy = 0

    # ==============================
    # 🔁 Gestion du reset de double saut
    # ==============================
    if player.on_ground and player.land_cooldown <= 0:
        player.jumps_remaining = 1
    elif not player.on_ground and was_on_ground:
        # il vient de quitter le sol → possible double saut
        player.jumps_remaining = 1

    if player.land_cooldown > 0:
        player.land_cooldown = max(0.0, player.land_cooldown - dt)

    # ==============================
    # 🚫 Limites du niveau
    # ==============================
    if player.x < 0:
        player.x = 0
        player.vx = 0
    if player.x > current_level.length - player.w:
        player.x = current_level.length - player.w
        player.vx = 0

    # ==============================
    # ☠️ Respawn en cas de chute
    # ==============================
    if player.y > HEIGHT and not is_respawning:
        if not ignore_deaths_during_transition:
            death_count += 1
            audio_manager.play_sfx('death')
            reset_level(current_level)
        is_respawning = True
        respawn_timer = 1.5

    if is_respawning:
        respawn_timer -= dt
        if respawn_timer <= 0:
            player.reset()
            is_respawning = False

    # ==============================
    # 🎥 Caméra
    # ==============================
    center_margin = WIDTH * 0.4
    target_camera_x = player.x - center_margin
    camera_x += (target_camera_x - camera_x) * 0.1
    camera_x = max(0, min(camera_x, current_level.length - WIDTH))

    # ==============================
    # 🔤 Lettre de fin et BRAVO
    # ==============================
    letter_rect = pygame.Rect(
        current_level.letter_pos[0] - 24,
        current_level.letter_pos[1] - 24 - current_level.letter_animation_y,
        48, 48
    )
    player_rect = pygame.Rect(player.x, player.y, player.w, player.h)

    if player_rect.colliderect(letter_rect) and not current_level.letter_collected:
        current_level.letter_collected = True
        ignore_deaths_during_transition = True
        audio_manager.play_sfx('letter')
        
        if current_level_index == len(levels) - 1:
            final_screen = True
            final_time = pygame.time.get_ticks() / 1000.0 - game_start_time
            audio_manager.play_music('music_victory')
            pygame.time.set_timer(pygame.USEREVENT, 0)
        else:
            show_level_bravo = True
            level_bravo_timer = 2.0
            audio_manager.play_sfx('level_complete')
            pygame.time.set_timer(pygame.USEREVENT, 1000)

    # Animation montée lettre collectée
    if current_level.letter_collected and current_level.letter_animation_y < 50:
        current_level.letter_animation_y = min(50, current_level.letter_animation_y + 2)

    # ==============================
    # 🔄 Mise à jour du flag de saut
    # ==============================
    jump_was_pressed = jump_pressed

# =======================
#  Draw ui
# =======================
def draw_ui(screen, dt):
    global level_banner_timer, level_banner_text, show_level_bravo, level_bravo_timer
    global final_screen_timer, show_press_r
    global bravo_fade_timer
    # ==================== HUD ====================
    if not final_screen:
        # Texte lettres collectées
        if current_level_index < 5:
            letters_collected_text = "".join(
                lvl.letter if lvl.letter_collected else ""
                for lvl in levels[:5]
            )
        else:
            letters_collected_text = "SUPER"

        # 5 dernières lettres (niveau 6 à 10)
        last_letters_text = "".join(
            lvl.letter if lvl.letter_collected else ""
            for lvl in levels[5:]
        )

        # Fond HUD agrandi
        hud_surface = pygame.Surface((300, 140), pygame.SRCALPHA)
        hud_surface.fill((0, 0, 0, 150))
        screen.blit(hud_surface, (WIDTH - 310, 10))

        font = pygame.font.SysFont('Arial', 20)
        y_offset = 15

        # Niveau
        level_text = f"Niveau: {current_level_index + 1}"
        screen.blit(font.render(level_text, True, (255, 255, 255)), (WIDTH - 300, y_offset))

        # Morts
        death_text = f"Morts: {death_count}"
        screen.blit(font.render(death_text, True, (255, 80, 80)), (WIDTH - 300, y_offset + 25))

        # Temps
        if has_started_moving and game_start_time is not None:
            current_time = pygame.time.get_ticks() / 1000.0 - game_start_time
            time_text = f"Temps: {current_time:.1f}s"
            screen.blit(font.render(time_text, True, (255, 255, 255)), (WIDTH - 300, y_offset + 50))

        # Lettres collectées / SUPER
        if current_level_index < 5:
            text_letters = f"{letters_collected_text}"
            screen.blit(font.render(text_letters, True, (255, 215, 0)), (WIDTH - 300, y_offset + 75))
        else:
            # Mot "SUPER" en rouge, le reste en jaune
            text_super = font.render("SUPER", True, (180, 20, 20))  # rouge sang
            text_rest = font.render(" Tu gagnes la cape", True, (255, 215, 0))  # jaune

            # Affichage côte à côte
            screen.blit(text_super, (WIDTH - 300, y_offset + 75))
            screen.blit(text_rest, (WIDTH - 300 + text_super.get_width(), y_offset + 75))

        # 5 dernières lettres (niveau 6 à 10)
        screen.blit(font.render(f"{last_letters_text}", True, (255, 215, 0)), (WIDTH - 300, y_offset + 100))

    # ==================== Bandeau niveau ====================
    if level_banner_timer > 0:
        level_banner_timer = max(0.0, level_banner_timer - dt)
        s = pygame.Surface((WIDTH, 80), pygame.SRCALPHA)
        s.fill((0, 0, 0, 180))
        screen.blit(s, (0, 40))
        font_banner = pygame.font.SysFont('Arial', 36, bold=True)
        text = font_banner.render(level_banner_text, True, (255, 255, 255))
        screen.blit(text, (WIDTH//2 - text.get_width()//2, 60))

        # ==================== BRAVO overlay avec fondu ====================
    if show_level_bravo:
        global bravo_fade_timer  # pour pouvoir modifier la variable globale

        # On incrémente le timer du fondu
        bravo_fade_timer += dt
        fade_progress = min(bravo_fade_timer / BRAVO_FADE_DURATION, 1.0)

        # Calcul alpha du fond et du texte
        alpha_bg = int(fade_progress * 160)
        alpha_text = int(fade_progress * 255)

        # Fond semi-transparent
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        s.fill((0, 0, 0, alpha_bg))
        screen.blit(s, (0, 0))

        # Texte "BRAVO !"
        font_bravo = pygame.font.SysFont('Arial', 96, bold=True)
        text = font_bravo.render('BRAVO !', True, (255, 215, 0))
        text_surface = pygame.Surface(text.get_size(), pygame.SRCALPHA)
        text_surface.blit(text, (0, 0))
        text_surface.set_alpha(alpha_text)
        screen.blit(text_surface, (WIDTH // 2 - text.get_width() // 2, HEIGHT // 2 - 40))

        # Décrément du timer général d’affichage
        level_bravo_timer = max(0.0, level_bravo_timer - dt)
        if level_bravo_timer <= 0:
            show_level_bravo = False
            bravo_fade_timer = 0.0  # Reset pour le prochain fondu


    # ==================== Écran final GG ====================
    if final_screen:
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        s.fill((0, 0, 0, 220))
        screen.blit(s, (0, 0))

        font_big = pygame.font.SysFont('Arial', 140, bold=True)
        font_small = pygame.font.SysFont('Arial', 36, bold=True)
        font_death = pygame.font.Font("assets/fonts/Creepster-Regular.ttf", 36)

        # GG
        gg = font_big.render('Super Matéo', True, (180, 255, 180))
        screen.blit(gg, (WIDTH//2 - gg.get_width()//2, HEIGHT//2 - 120))

        # Temps final
        time_text = f"Temps : {final_time:.2f} s"
        t = font_small.render(time_text, True, (255, 255, 255))
        screen.blit(t, (WIDTH//2 - t.get_width()//2, HEIGHT//2 + 30))

        # Morts totales en rouge sang
        death_text = f"Vies perdues : {death_count}"
        d = font_death.render(death_text, True, (180, 20, 20))
        screen.blit(d, (WIDTH//2 - d.get_width()//2, HEIGHT//2 + 70))

        # Timer pour "Press R"
        if not show_press_r:
            final_screen_timer += dt
            if final_screen_timer >= 3.0:
                show_press_r = True

        if show_press_r:
            alpha = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 255
            press_r_text = font_small.render("Appuyez sur R pour recommencer", True, (255, 255, 255))
            press_r_surface = pygame.Surface(press_r_text.get_size(), pygame.SRCALPHA)
            press_r_surface.blit(press_r_text, (0, 0))
            press_r_surface.set_alpha(alpha)
            screen.blit(press_r_surface, (WIDTH//2 - press_r_text.get_width()//2, HEIGHT//2 + 120))

# =======================
# 🎬 Boucle principale
# =======================
def main():
    global current_level_index, current_level, glide_unlocked
    global level_banner_text, level_banner_timer, game_start_time, has_started_moving
    global final_screen, final_screen_timer, show_press_r, death_count, ignore_deaths_during_transition
    global show_start_screen
    global bravo_fade_timer, bravo_fade_duration, bravo_fade_active

    # Initialisation variables locales / globales de fade (sécurise au cas où elles n'existeraient pas)
    bravo_fade_timer = 0.0
    bravo_fade_duration = 1.0  # durée du fondu en secondes (modifiable)
    bravo_fade_active = False

    running = True

    # Initialiser le bandeau du niveau initial
    level_banner_text = f"Niveau {current_level_index + 1}"
    level_banner_timer = 2.5

    while running:
        dt = clock.tick(60) / 1000.0
        keys = pygame.key.get_pressed()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                # Si on est sur l'écran de démarrage, n'importe quelle touche lance le jeu
                if show_start_screen:
                    show_start_screen = False
                # Touche R -> reset complet (toujours possible si tu veux)
                elif event.key == pygame.K_r:
                    # Reset complet du jeu
                    current_level_index = 0
                    current_level = levels[current_level_index]
                    final_screen = False
                    final_screen_timer = 0.0
                    show_press_r = False
                    game_start_time = None
                    has_started_moving = False
                    glide_unlocked = False
                    death_count = 0
                    ignore_deaths_during_transition = False
                    reset_all_levels()  # Réinitialise toutes les lettres
                    player.reset()
                    level_banner_text = f"Niveau {current_level_index + 1}"
                    level_banner_timer = 2.5
                    # reset fade si besoin
                    bravo_fade_timer = 0.0
                    bravo_fade_active = False

            elif event.type == pygame.USEREVENT:
                # Passage au niveau suivant
                current_level_index += 1
                pygame.time.set_timer(pygame.USEREVENT, 0)
                ignore_deaths_during_transition = False  # réactive le comptage des morts
                if current_level_index < len(levels):
                    current_level = levels[current_level_index]
                    player.reset()
                    glide_unlocked = (current_level_index >= 5)
                    level_banner_text = f"Niveau {current_level_index + 1}"
                    level_banner_timer = 2.5
                    current_level.letter_animation_y = 0

        # ======================
        # Affichage selon l'état
        # ======================
        if show_start_screen:
            draw_start_screen(screen)
        else:
            screen.fill((0, 0, 0))  # fond noir pour tout le jeu

            # Si on est sur l'écran BRAVO, on veut bloquer le mouvement :
            # la logique de blocage doit être implémentée côté update() en lisant show_level_bravo
            if not final_screen:
                update(keys, dt)

            # Si BRAVO actif, on incrémente le timer de fondu ici (si tu préfères le faire dans update(),
            # déplace la logique)
            if show_level_bravo:
                bravo_fade_active = True
                bravo_fade_timer = min(bravo_fade_timer + dt, bravo_fade_duration)
            else:
                # si BRAVO n'est pas actif on s'assure que le timer est réinitialisé pour la prochaine fois
                bravo_fade_timer = 0.0
                bravo_fade_active = False

            # ⭐ DÉFINIR LES VARIABLES ICI ⭐
            walk_time = pygame.time.get_ticks() * 0.01
            direction = 'right' if player.vx >= 0 else 'left'
            is_rising = player.vy < -1
            is_falling = player.vy > 1

            # Draw level + player + UI
            draw_level(screen, current_level)
            draw_player_with_cape(screen, player, direction, walk_time)
            draw_arms_py(screen, player, direction, walk_time, is_rising, is_falling, camera_x)
            draw_ui(screen, dt)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
