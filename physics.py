# physics_fixed.py
import math
import pymunk
from config import *

def px_to_m(px): return px * METER_PER_PIXEL
def m_to_px(m): return m * PIXELS_PER_METER

class BallPhys:
    def __init__(self, space, x_px, y_px, color, ball_id=0):
        self.color = color
        self.id = ball_id
        self.in_pocket = False

        r_m = px_to_m(BALL_RADIUS_PX)
        moment = pymunk.moment_for_circle(BALL_MASS, 0, r_m)

        self.body = pymunk.Body(BALL_MASS, moment, body_type=pymunk.Body.DYNAMIC)
        self.body.position = (px_to_m(x_px), px_to_m(y_px))
        self.shape = pymunk.Circle(self.body, r_m)
        self.shape.elasticity = ELASTICITY
        self.shape.friction = 0.0  # Sin fricción para movimiento sin deslizamiento
        
        # Asignar objeto de datos para identificación
        self.shape.collision_type = ball_id
        self.shape.ball = self  # Referencia al objeto ball
        
        space.add(self.body, self.shape)

    @property
    def pos_px(self):
        p = self.body.position
        return (int(m_to_px(p.x)), int(m_to_px(p.y)))

    @property
    def vel_ms(self):
        v = self.body.velocity
        return (v.x, v.y)

    @property
    def speed_ms(self):
        v = self.body.velocity
        return math.sqrt(v.x*v.x + v.y*v.y)

    def kill(self, space):
        if not self.in_pocket:
            self.in_pocket = True
            space.remove(self.shape, self.body)

class TablePhys:
    def __init__(self):
        self.space = pymunk.Space()
        self.space.gravity = (0, 0)
        self.space.damping = 0.995  # Damping mínimo para mantener velocidad
        self.space.iterations = 10  # Menos iteraciones para mejor rendimiento
        self.space.idle_speed_threshold = px_to_m(STOP_THRESHOLD_MS)
        self.space.sleep_time_threshold = SLEEP_TIME

        # Configurar límites de la mesa
        self.left_px, self.right_px = 50, WIDTH - SIDE_PANEL_PX
        self.top_px,  self.bot_px   = 50, HEIGHT - 50

        # Configurar troneras ANTES de crear las paredes
        self.pockets_px = [
            (50,50),(WIDTH//2-125,45),(WIDTH-SIDE_PANEL_PX,50),
            (50,HEIGHT-50),(WIDTH//2-125,HEIGHT-45),(WIDTH-SIDE_PANEL_PX,HEIGHT-50)
        ]

        left, right = px_to_m(self.left_px), px_to_m(self.right_px)
        top, bot    = px_to_m(self.top_px), px_to_m(self.bot_px)
        
        # Crear paredes con huecos para las troneras
        wall_thickness = 0.02
        pocket_gap = px_to_m(POCKET_RADIUS_PX * 1.5)  # Espacio para las troneras
        
        # Coordenadas de las troneras en metros
        pocket_coords_m = [(px_to_m(px), px_to_m(py)) for px, py in self.pockets_px]
        
        # Pared superior con huecos para troneras
        walls = []
        # Segmento izquierdo de pared superior
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (left, top), 
                                  (pocket_coords_m[0][0] - pocket_gap, top), 
                                  wall_thickness))
        # Segmento central de pared superior
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (pocket_coords_m[0][0] + pocket_gap, top), 
                                  (pocket_coords_m[1][0] - pocket_gap, top), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (pocket_coords_m[1][0] + pocket_gap, top), 
                                  (pocket_coords_m[2][0] - pocket_gap, top), 
                                  wall_thickness))
        # Segmento derecho de pared superior
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (pocket_coords_m[2][0] + pocket_gap, top), 
                                  (right, top), 
                                  wall_thickness))
        
        # Pared derecha con hueco para tronera
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (right, top), 
                                  (right, pocket_coords_m[2][1] - pocket_gap), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (right, pocket_coords_m[2][1] + pocket_gap), 
                                  (right, pocket_coords_m[5][1] - pocket_gap), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (right, pocket_coords_m[5][1] + pocket_gap), 
                                  (right, bot), 
                                  wall_thickness))
        
        # Pared inferior con huecos para troneras
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (right, bot), 
                                  (pocket_coords_m[5][0] + pocket_gap, bot), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (pocket_coords_m[5][0] - pocket_gap, bot), 
                                  (pocket_coords_m[4][0] + pocket_gap, bot), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (pocket_coords_m[4][0] - pocket_gap, bot), 
                                  (pocket_coords_m[3][0] + pocket_gap, bot), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (pocket_coords_m[3][0] - pocket_gap, bot), 
                                  (left, bot), 
                                  wall_thickness))
        
        # Pared izquierda con hueco para tronera
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (left, bot), 
                                  (left, pocket_coords_m[3][1] + pocket_gap), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (left, pocket_coords_m[3][1] - pocket_gap), 
                                  (left, pocket_coords_m[0][1] + pocket_gap), 
                                  wall_thickness))
        walls.append(pymunk.Segment(self.space.static_body, 
                                  (left, pocket_coords_m[0][1] - pocket_gap), 
                                  (left, top), 
                                  wall_thickness))
        
        for s in walls:
            s.elasticity = ELASTICITY
            s.friction = 0.0  # Sin fricción en las paredes
        self.space.add(*walls)

        self.balls = []
        self.cue = None
        self.reset_rack()

    def reset_rack(self):
        # Limpiar bolas existentes
        for b in list(self.balls):
            if not b.in_pocket: 
                self.space.remove(b.shape, b.body)
        self.balls.clear()

        # Crear bola blanca en posición fija
        self.cue = BallPhys(self.space, 200, HEIGHT//2, WHITE, 0)
        self.balls.append(self.cue)

        # Parámetros del rack corregidos para formar triángulo perfecto
        # Distancia entre centros de bolas adyacentes (en píxeles)
        ball_spacing_px = BALL_RADIUS_PX * 2 + 2  # Diámetro + pequeño espacio
        
        # Posición del vértice del triángulo (primera bola)
        rack_apex_x_px = WIDTH - SIDE_PANEL_PX - 100  # Más cerca del borde derecho
        rack_center_y_px = HEIGHT // 2

        # Colores de las bolas numeradas (1-15)
        colors = [YELLOW, BLUE, RED, PURPLE, ORANGE, GREEN, BROWN, BLACK,
                 YELLOW, BLUE, RED, PURPLE, ORANGE, GREEN, BROWN]
        
        ball_id = 1
        # Crear triángulo de 5 filas
        for row in range(5):
            # Calcular desplazamiento horizontal para cada fila
            x_offset = row * ball_spacing_px * 0.866  # cos(30°) para triángulo equilátero
            x_px = rack_apex_x_px + x_offset
            
            # Calcular posición vertical inicial para centrar la fila
            y_start = rack_center_y_px - (row * ball_spacing_px / 2)
            
            # Crear bolas en esta fila
            for col in range(row + 1):
                if ball_id > 15:
                    break
                    
                y_px = y_start + col * ball_spacing_px
                
                # Crear la bola
                ball = BallPhys(self.space, int(x_px), int(y_px), colors[ball_id-1], ball_id)
                self.balls.append(ball)
                ball_id += 1

    def apply_realistic_friction(self):
        """Aplicar fricción para que las bolas se detengan eventualmente"""
        for ball in self.balls:
            if ball.in_pocket: 
                continue
            
            speed = ball.speed_ms
            # Aplicar fricción más agresiva para que se detengan
            if speed > 0:
                # Fricción más fuerte para parar las bolas
                friction_factor = 0.992  # Más fricción
                vx, vy = ball.body.velocity.x, ball.body.velocity.y
                
                # Aplicar fricción
                new_vx = vx * friction_factor
                new_vy = vy * friction_factor
                
                # Verificar si debe parar completamente con threshold más alto
                new_speed = math.sqrt(new_vx*new_vx + new_vy*new_vy)
                if new_speed < px_to_m(STOP_THRESHOLD_MS * 2):  # Threshold más alto
                    ball.body.velocity = (0, 0)
                    ball.body.angular_velocity = 0
                else:
                    ball.body.velocity = (new_vx, new_vy)

    def shoot(self, power_ms, angle_rad):
        """Disparar la bola blanca con verificaciones mejoradas"""
        if self.cue and not self.cue.in_pocket:
            # Verificar que la bola esté realmente parada con verificaciones múltiples
            current_speed = self.cue.speed_ms
            vx, vy = self.cue.body.velocity
            total_velocity = abs(vx) + abs(vy)
            
            # Múltiples verificaciones para asegurar que esté parada
            speed_check = current_speed < px_to_m(STOP_THRESHOLD_MS * 5)
            velocity_check = total_velocity < px_to_m(STOP_THRESHOLD_MS * 5)
            individual_check = abs(vx) < px_to_m(STOP_THRESHOLD_MS * 3) and abs(vy) < px_to_m(STOP_THRESHOLD_MS * 3)
            
            if speed_check and velocity_check and individual_check:
                # Asegurar que la bola esté completamente parada antes del disparo
                self.cue.body.velocity = (0, 0)
                self.cue.body.angular_velocity = 0
                
                # Pequeña pausa para asegurar el estado
                import time
                time.sleep(0.01)
                
                # Aplicar la nueva velocidad - velocidades más altas
                max_speed = px_to_m(800)  # Velocidad máxima aumentada
                actual_speed = min(power_ms * px_to_m(120), max_speed)  # Factor aumentado
                
                vx = actual_speed * math.cos(angle_rad)
                vy = actual_speed * math.sin(angle_rad)
                self.cue.body.velocity = (vx, vy)
                
                return True  # Disparo exitoso
        return False  # No se pudo disparar

    def step(self, dt):
        """Paso de simulación mejorado"""
        # Verificar troneras ANTES del paso de física y corrección de límites
        for b in self.balls:
            if b.in_pocket: 
                continue
                
            x, y = b.pos_px
            for (px, py) in self.pockets_px:
                distance = math.hypot(x - px, y - py)
                # Radio de tronera más generoso para mejor captura
                if distance < POCKET_RADIUS_PX - BALL_RADIUS_PX * 0.5:
                    b.kill(self.space)
                    break
            
            # Si la bola ya cayó en tronera, no seguir procesando
            if b.in_pocket:
                break
        
        # Aplicar fricción mínima antes del paso de física
        self.apply_realistic_friction()
        
        # Paso de pymunk con delta time más estable
        self.space.step(dt)

        # Corrección de posición dentro de límites (sin perder energía)
        # Pero solo si NO están cerca de una tronera
        r_px = BALL_RADIUS_PX
        for b in self.balls:
            if b.in_pocket: 
                continue
                
            x, y = b.pos_px
            
            # Verificar si está cerca de alguna tronera antes de corregir límites
            near_pocket = False
            for (px, py) in self.pockets_px:
                distance = math.hypot(x - px, y - py)
                if distance < POCKET_RADIUS_PX + BALL_RADIUS_PX:
                    near_pocket = True
                    break
            
            # Solo corregir límites si NO está cerca de una tronera
            if not near_pocket:
                corrected = False
                new_x, new_y = x, y
                
                if x < self.left_px + r_px:
                    new_x = self.left_px + r_px
                    corrected = True
                elif x > self.right_px - r_px:
                    new_x = self.right_px - r_px
                    corrected = True
                    
                if y < self.top_px + r_px:
                    new_y = self.top_px + r_px
                    corrected = True
                elif y > self.bot_px - r_px:
                    new_y = self.bot_px - r_px
                    corrected = True
                
                if corrected:
                    # Corregir posición sin perder velocidad (rebote perfecto)
                    b.body.position = (px_to_m(new_x), px_to_m(new_y))