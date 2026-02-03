from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from ursina.prefabs.health_bar import HealthBar 
from PIL import Image
import random
import math
import os
from ursina import *

app = Ursina(
    title='HELLGRID: THE TRUE ARENA',
    icon='assets/icon256.ico',
    borderless=False,
    fullscreen=False,
    editor_ui_enabled=False
)

def final_fix():
    window.title = 'HELLGRID: THE TRUE ARENA'
    print(f"Aktualny tytuł w pamięci: {window.title}")

invoke(final_fix, delay=1.0)


# --- 0. PARTICLE ---
# Dodaj to poza jakąkolwiek klasą, najlepiej zaraz pod importami
def spawn_blood(position, color=color.red, count=10, scale=0.15, duration=0.6):
    for i in range(count):
        # Tworzymy mały sześcian (krew)
        blood_particle = Entity(
            model='cube',
            color=color,
            scale=scale,
            position=position + Vec3(random.uniform(-0.5, 0.5), random.uniform(0, 1), random.uniform(-0.5, 0.5)),
            collider=None # Cząsteczki nie powinny mieć kolizji
        )
        
        # Nadajemy jej losowy ruch i sprawiamy, że znika
        blood_particle.animate_position(
            blood_particle.position + Vec3(random.uniform(-2, 2), random.uniform(1, 3), random.uniform(-2, 2)),
            duration=duration,
            curve=curve.out_circ
        )
        blood_particle.fade_out(duration=duration) # Cząsteczka blednie
        destroy(blood_particle, delay=duration + 0.1) # Niszczymy po zaniknięciu

# --- 1. TEKSTURY ---
def create_tex(color_base, var=0.1):
    img = Image.new('RGB', (64, 64), color_base)
    pix = img.load()
    for x in range(64):
        for y in range(64):
            n = random.uniform(-var, var) * 255
            pix[x,y] = tuple(min(255, max(0, int(c + n))) for c in color_base)
    return Texture(img)


tex_floor = create_tex((10, 10, 10))
tex_wall = create_tex((80, 5, 5), var=0.3)
tex_pillar = create_tex((30, 30, 30), var=0.2)

# --- 2. DANE GRY ---
game_data = {
    'wave': 0, 'ammo': 50, 'dmg_mult': 1.0, 'vamp': 0,
    'is_leveling': False, 'next_fire': 0, 'fire_rate': 0.22
}

# --- 3. KLASY ---

class Player(FirstPersonController):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.health = 100
        self.speed = 17
        self.jump_height = 3.5
        
        # PISTOLET
        self.gun = Entity(
            parent=camera,             # Przypięte do kamery 3D
            model='cube',
            color=color.dark_gray,
            scale=(0.1, 0.15, 0.4),    # Wąski i krótki
            position=(0.5, -0.4, 0.8), # W rogu ekranu
            rotation=(10, -5, 0),      # Pochylony do przodu i do środka
            on_cooldown=False
        )
        # Lufa
        Entity(parent=self.gun, model='cube', color=color.black, 
               scale=(0.8, 0.6, 1.1), position=(0, 0.2, 0.5))
        # Detal neonowy
        Entity(parent=self.gun, model='cube', color=color.cyan, 
               scale=(0.2, 0.1, 0.9), position=(0, 0.6, 0.1))
        





# NÓŻ - Teraz startuje w dłoni, nie na środku
        self.knife = Entity(
            parent=camera,
            model='cube',
            color=color.black,          # Zmieniłem na czarny, żeby wyglądał jak rękojeść
            scale=(0.1, 0.1, 0.1),
            position=(0.6, -0.5, 1.2),  # Pozycja w prawym dolnym rogu
            rotation=(-20, -10, 10),    # Kąt trzymania w dłoni
            enabled=False               # Ukryty na starcie (czekamy na klawisz '2')
        )
        
        # Ostrze
        self.knife_blade = Entity(
            parent=self.knife, 
            model='cube', 
            color=color.light_gray, 
            scale=(0.4, 4.0, 0.6),      # Proporcje ostrza
            position=(0, 2.0, 0.5)      # Wystaje z rękojeści do przodu
        )

        




        self.boss_health_bar = HealthBar(
            max_value=1000,      # Boss ma dużo HP
            value=1000,
            position=(0, 0.45),   # Środek góry ekranu
            scale=(0.8, 0.04),    # Szeroki, ale cienki pasek
            color=color.red,
            bar_color=color.dark_gray,
            enabled=False        # Domyślnie ukryty!
        )
        self.boss_label = Text(
            text='BOSS: ANNIHILATOR', 
            parent=self.boss_health_bar, 
            y=1.5, x=0, 
            origin=(0,0), 
            scale=2, 
            enabled=False
        )
        # UI
        self.hp_bar = HealthBar(bar_color=color.red, position=(-0.85, -0.45), scale=(0.4, 0.02))
        self.stats = Text(text='', position=(-0.88, 0.46), scale=1.1, color=color.white)
        self.crosshair = Text(text='+', origin=(0,0), scale=2, color=color.red)
        
        # Modele Broni
        self.update_ui()

    def update_ui(self):
        self.hp_bar.value = self.health
        self.stats.text = f"WAVE: {game_data['wave']} | AMMO: {game_data['ammo']} | DMG: x{game_data['dmg_mult']:.1f}\nHP: {int(self.health)}"

    def damage_indicator(self):
        # Tworzymy obiekt, który domyślnie jest niewidoczny (alpha=0)
        inf = Entity(
            parent=camera.ui, 
            model='quad', 
            scale=100, 
            color=color.rgba(255, 0, 0, 0),
            add_to_scene_base=False
        )
        # Błyskawicznie pokazujemy go na 5% i każemy mu zniknąć
        inf.alpha = 0.05
        inf.fade_out(duration=0.2) 
        destroy(inf, delay=0.25)

    def input(self, key):
            super().input(key)
            
                # Ratunkowy teleport na środek mapy (klawisz R)
            if key == 'r':
                self.position = Vec3(0, 2, 0)
                self.rotation = Vec3(0, 0, 0)
                Audio('assets/sound/teleport', volume=0.4) 
                print("System: Gracz zresetowany na środek mapy.")

            # Dźwięk skoku
            if key == 'space':
                Audio('assets/sound/jump', volume=0.5)

            # Dźwięk Dasha
            if key == 'shift':
                Audio('assets\sound\dash.wav', volume=0.6)
                self.speed = 45
                invoke(setattr, self, 'speed', 17, delay=0.15)
                
            if key == '1': self.gun.visible, self.knife.visible = True, False
            if key == '2': self.gun.visible, self.knife.visible = False, True
            if key == 'left mouse down' and self.enabled: self.attack()

            if key == '1':
                self.gun.enabled = True
                self.knife.enabled = False
            if key == '2':
                self.gun.enabled = False
                self.knife.enabled = True
    def attack(self):
        if time.time() < game_data['next_fire']: return
        
        if self.gun.visible and game_data['ammo'] > 0:
            Audio('assets/sound/shoot.wav', volume=0.4)
            game_data['ammo'] -= 1
            game_data['next_fire'] = time.time() + game_data['fire_rate']
            self.gun.blink(color.white, duration=0.05)
            camera.shake(duration=0.1, magnitude=0.05)
            
            hit = raycast(camera.world_position, camera.forward, distance=100, ignore=(self,))
            if hit.hit and hasattr(hit.entity, 'take_damage'):
                hit.entity.take_damage(38 * game_data['dmg_mult'], self.world_position, power=1.5)
                self.health = min(100, self.health + game_data['vamp'])
            self.update_ui()
            
        elif self.knife.visible:
            Audio('assets/sound/knife', volume=0.1)
            game_data['next_fire'] = time.time() + 0.4
            self.knife.animate_position((0.5, -0.2, 1.3), duration=0.1)
            invoke(setattr, self.knife, 'position', (0.5, -0.4, 0.6), delay=0.15)
            hit = raycast(camera.world_position, camera.forward, distance=4, ignore=(self,))
            if hit.hit and hasattr(hit.entity, 'take_damage'):
                # Nóż odrzuca
                # To sprawi, że nóż nie będzie sztywny przy ataku
                hit.entity.take_damage(55 * game_data['dmg_mult'], self.world_position, power=4.0)
                self.health = min(100, self.health + game_data['vamp'] * 2)
            self.update_ui()

    def take_damage(self, amt):
        self.health -= amt
        spawn_blood(self.position, color=color.red)
        self.update_ui()
        self.damage_indicator()
        camera.shake(duration=0.1, magnitude=0.1)
        if self.health <= 0:
            self.enabled = False; mouse.locked = False
            Text("YOU DIED IN THE GRID", origin=(0,0), scale=4, color=color.red, background=True)

class Enemy(Entity):
    def __init__(self, target, etype="std", **kwargs):
        super().__init__(model='cube', collider='box', **kwargs)
        self.attack_timer = 0  # <--- DODAJ TO
        self.active_ring = None
        self.target = target
        self.etype = etype # Zapamiętujemy typ
        
        wave_mod = 1.0 + (game_data['wave'] * 0.12)
        cfg = {
            "std":  {'hp':65 * wave_mod, 'spd':7.5, 'dmg':4, 'col':color.red, 's':(1,1.5,1)},
            "fast": {'hp':35 * wave_mod, 'spd':13, 'dmg':3, 'col':color.yellow, 's':(0.8,1,0.8)},
            "tank": {'hp':600 * wave_mod, 'spd':4.5, 'dmg':12, 'col':color.magenta, 's':(2.2,2.8,2.2)},
            "boss": {'hp':5000 * wave_mod, 'spd':3.8, 'dmg':25, 'col':color.orange, 's':(6,10,6)}
        }[etype]
        
        self.health = cfg['hp']
        self.speed = cfg['spd']
        self.damage = cfg['dmg']
        self.color = cfg['col']
        self.scale = cfg['s'] # Usunięto przecinek z końca
        
        # Jeśli to boss, włączamy pasek na górze
        if self.etype == "boss" and hasattr(self.target, 'boss_health_bar'):
            self.target.boss_health_bar.enabled = True
            self.target.boss_health_bar.max_value = self.health
            self.target.boss_health_bar.value = self.health
            if hasattr(self.target, 'boss_label'):
                self.target.boss_label.enabled = True

    def update(self):
        # 1. Sprawdzanie czy gra nie jest wstrzymana (Level Up) lub gracz nie żyje
        if not self.target.enabled or game_data.get('is_leveling', False): 
            return
        
        dist = distance_xz(self.position, self.target.position)
        
        # 2. Logika separacji (Wrogowie nie wchodzą w siebie)
        sep = Vec3(0,0,0)
        # Optymalizacja: sprawdzamy tylko pobliskie encje
        for e in [e for e in scene.entities if isinstance(e, Enemy) and e != self]:
            d = distance_xz(self.position, e.position)
            if d < 2.0 and d > 0: # d > 0 zapobiega błędom dzielenia przez zero
                sep += (self.position - e.position).normalized() * (3.0 / d)
        
        # 3. Obliczanie kierunku ruchu
        move_dir = ((self.target.position - self.position).normalized() + sep).normalized()
        move_dir.y = 0 # Wymuszenie ruchu tylko po ziemi
        
        # 4. Ruch i rotacja
        if dist > 1.2:
            self.position += move_dir * self.speed * time.dt
            self.look_at_2d(self.target)
        
        # 5. Zadawanie obrażeń graczowi
        if dist < 2.0:
            # Używamy damage * time.dt dla płynnego zabierania HP
            self.target.take_damage(self.damage * time.dt)

        if self.etype == 'boss':
            self.attack_timer += time.dt
            
            # Boss próbuje zaatakować co 4 sekundy
            if self.attack_timer > 4.0:
                # Wywoła pierścień tylko jeśli poprzedni już zniknął (active_ring jest None)
                spawn_laser_ring(self, self.target)
                self.attack_timer = 0

    def take_damage(self, amt, origin, power):
        self.health -= amt
        
        # --- NOWE: Aktualizacja paska bosa ---
        if hasattr(self, 'etype') and self.etype == "boss":
            if hasattr(self.target, 'boss_health_bar'):
                self.target.boss_health_bar.value = self.health
        # -------------------------------------

        # Efekt wizualny trafienia
        if hasattr(self, 'blink'):
            self.blink(color.white, duration=0.1)
        
        # Logika odrzutu (Knockback)
        knock_dir = (self.world_position - origin).normalized()
        knock_dir.y = 0 
        self.position += knock_dir * power
        
        # Utrzymanie wroga na ziemi
        self.y = self.scale_y / 2 

        # Logika śmierci
        if self.health <= 0:
            Audio('assets/sound/enemy_death.wav', volume=0.2)
            
            # --- NOWE: Ukrycie paska bosa po śmierci ---
            if hasattr(self, 'etype') and self.etype == "boss":
                if hasattr(self.target, 'boss_health_bar'):
                    self.target.boss_health_bar.enabled = False
                    self.target.boss_label.enabled = False
            # -------------------------------------------

            # Szansa na drop amunicji (25%)
            if random.random() < 0.25:
                # Tworzymy paczkę amunicji
                ammo_pack = Entity(model='cube', color=color.yellow, scale=0.3, 
                                 position=self.position + Vec3(0,0.5,0))
                
                # Funkcja zbierania amunicji
                def collect():
                    if distance(ammo_pack, self.target) < 1.6: 
                        game_data['ammo'] += 20
                        if hasattr(self.target, 'update_ui'):
                            self.target.update_ui()
                        destroy(ammo_pack)
                
                ammo_pack.update = collect
                
            destroy(self)

# --- 4. LEVEL UP ---
class LevelMenu(Entity):
    def __init__(self):
        super().__init__(parent=camera.ui, model='quad', scale=(0.7, 0.5), color=color.black90, enabled=False)
        self.title = Text("LEVEL UP", parent=self, y=0.4, scale=2, origin=(0,0), color=color.red)
        self.btns = [Button(parent=self, x=(i-1)*0.25, y=-0.1, scale=(0.2, 0.3), color=color.dark_gray) for i in range(3)]

    def show(self):
        game_data['is_leveling'] = True
        self.enabled = True; player.enabled, mouse.locked = False, False
        pool = [
            ("RESTORE", "Full HP", self.h), ("SUPPLY", "+150 Ammo", self.a),
            ("POWER", "+0.2x Dmg", self.d), ("VAMP", "+1 Vamp", self.v)
        ]
        opts = random.sample(pool, 3)
        for i, o in enumerate(opts):
            self.btns[i].text = f"{o[0]}\n\n{o[1]}"
            self.btns[i].on_click = o[2]

    def close(self):
        self.enabled = False; player.enabled, mouse.locked = True, True; game_data['is_leveling'] = False; spawn_wave()
        player.cursor.enabled = False
    def h(self): player.health = 100; self.close()
    def a(self): game_data['ammo'] += 150; self.close()
    def d(self): game_data['dmg_mult'] += 0.2; self.close()
    def v(self): game_data['vamp'] += 1; self.close()

lvl_menu = LevelMenu()

# --- 5. ŚWIAT ---
def map_classic():
    player.cursor.enabled = False
    # Twoja stara, płaska mapa
    Entity(model='plane', scale=80, texture=tex_floor, texture_scale=(16,16), collider='box')
    for i in range(4):
        w = Entity(model='cube', texture=tex_wall, collider='box', scale=(80, 20, 1))
        w.rotation_y = i * 90; w.position = w.forward * 40 + Vec3(0, 10, 0)
    for _ in range(12):
        Entity(model='cube', texture=tex_pillar, collider='box', scale=(random.randint(2,4), 10, 2), 
               position=(random.uniform(-30,30), 5, random.uniform(-30,30)))

def map_vertical():
    player.cursor.enabled = False
    # Główny plac
    Entity(model='plane', scale=40, texture=tex_floor, collider='box')
    
    # Dodatkowe podesty w rogach
    for pos in [(30,2,30), (-30,2,30), (30,2,-30), (-30,2,-30)]:
        Entity(model='cube', position=pos, scale=(15,1,15), 
               texture=tex_floor, color=color.dark_gray, collider='box')




def spawn_wave():
    game_data['wave'] += 1
    count = 5 + int(game_data['wave'] * 1.5)
    if game_data['wave'] % 10 == 0:
        Enemy(player, etype="boss", position=(0, 5, 35))
    else:
        for _ in range(count):
            dist, ang = random.uniform(25, 38), random.uniform(0, 360)
            et = random.choice(["std", "fast", "tank"]) if game_data['wave'] > 3 else "std"
            Enemy(player, etype=et, position=(dist*math.cos(ang), 1, dist*math.sin(ang)))

def update():
    # 1. Sprawdzamy czy gra nie jest wstrzymana
    if not player.enabled or game_data['is_leveling']: return

    # 2. NOWE: Teleportacja jeśli gracz spadnie (np. z Mapy 2)
    if player.y < -15: 
        player.position = Vec3(0, 2, 0) # Wrzuca Cię na środek
        player.health -= 10            # Odejmuje trochę HP za upadek
        player.update_ui()
        Audio('assets/sound/teleport', volume=0.4)
        camera.shake(duration=0.2, magnitude=0.5)
        return # Przerywamy update w tej klatce, żeby nie liczyć wrogów podczas teleportu

    # 3. Logika fal (to co już miałeś)
    enemies = [e for e in scene.entities if isinstance(e, Enemy)]
    if not enemies:
        if game_data['wave'] > 0 and game_data['wave'] % 2 == 0: lvl_menu.show()
        else: spawn_wave()




#ATAKI BOSSA =============================================================
def spawn_laser_ring(boss, player):
    if hasattr(boss, 'active_ring') and boss.active_ring:
        return

    # Używamy math.cos/sin/radians, które Ursina importuje wewnętrznie
    import math
    pts = [(math.cos(math.radians(i)) * .5, 0, math.sin(math.radians(i)) * .5) for i in range(0, 361, 15)]
    
    ring = Entity(
        model=Mesh(vertices=pts, mode='line', thickness=5),
        color=color.cyan,
        position=(boss.x, 0.05, boss.z),
        scale=1,
        render_queue=1
    )
    
    boss.active_ring = ring

    def update_ring():
        # Szybkość rozszerzania (możesz zwiększyć do 30 jeśli za wolno)
        ring.scale += Vec3(25, 0, 25) * time.dt
        
        # Obliczamy dystans
        dist = distance_xz(player.position, ring.position)
        current_radius = ring.scale_x * 0.5
        
        # Jeśli gracz dotyka krawędzi (margines 0.8) i nie skoczył
        if abs(dist - current_radius) < 0.8 and player.y < 0.8:
            player.take_damage(20 * time.dt)
        
        # Usuwamy gdy przeleci 100 metrów
        if ring.scale_x > 100:
            boss.active_ring = None
            destroy(ring)

    ring.update = update_ring

#=========================================================================
# 1. NAJPIERW tworzysz gracza (to już masz w kodzie)
player = Player(position=(0,1,0))
player.cursor.enabled = False

# 2. POTEM tworzysz menu i modyfikujesz gracza
player.enabled = False  # Teraz player już istnieje, więc błąd zniknie
mouse.locked = False

selection_ui = Entity(parent=camera.ui)

def select_map(map_func):
    selection_ui.disable()
    map_func()            
    player.enabled = True 
    mouse.locked = True   
    spawn_wave()          

# 3. Przyciski
Button(text='MAPA 1: CLASSIC', parent=selection_ui, y=0.1, scale=(0.4, 0.1), 
       on_click=lambda: select_map(map_classic))

Button(text='MAPA 2: VERTICAL', parent=selection_ui, y=-0.1, scale=(0.4, 0.1), 
       on_click=lambda: select_map(map_vertical))


# --- 6. URUCHOMIENIE GRY ---
# Muzyka
bg_music = Audio('assets/sound/ambient_hell', loop=True, volume=0.1)
# Ladowanie narzedzia do debugowania
try:
    from debug_tool import DebugTool
    debug = DebugTool(player, game_data, spawn_wave, lvl_menu)
    print("System: Debug Tool aktywny.")
except ImportError:
    print("System: Tryb gracza (brak narzędzi debugowania).")

app.run()