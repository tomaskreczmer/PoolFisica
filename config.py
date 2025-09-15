# config_fixed.py
WIDTH, HEIGHT = 1200, 700
FPS = 60

# Mesa y escala
TABLE_LENGTH_M = 2.84
SIDE_PANEL_PX = 340  # Panel más ancho para información científica
BALL_RADIUS_PX = 12
POCKET_RADIUS_PX = 30

PIXELS_PER_METER = (WIDTH - SIDE_PANEL_PX) / TABLE_LENGTH_M
METER_PER_PIXEL = 1.0 / PIXELS_PER_METER

# Física corregida
BALL_MASS = 0.17                # kg - masa real de bola de billar
ELASTICITY = 0.95               # Aumentado para mejores rebotes
FRICTION_TANGENTIAL = 0.0       # Sin fricción tangencial (sin deslizamiento)
SPACE_DAMPING = 0.99            # Damping mínimo
STOP_THRESHOLD_MS = 0.05        # m/s - umbral más alto para mejor detección
SLEEP_TIME = 0.1                # Tiempo de sleep muy reducido
G = 9.81                        # aceleración gravitacional

# Colores
WHITE=(255,255,255); BLACK=(0,0,0); GREEN=(34,139,34); RED=(220,20,60)
YELLOW=(255,215,0); BLUE=(30,144,255); BROWN=(139,69,19); ORANGE=(255,165,0)
PURPLE=(128,0,128); DARK_GREEN=(0,100,0); GRAY=(128,128,128); LIGHT_BLUE=(173,216,230)
DARK_RED=(139,0,0)