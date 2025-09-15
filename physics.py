import math
import pymunk
import numpy as np
import pandas as pd
import time
import matplotlib.pyplot as plt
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

def calculate_velocity(x_values, t_values):
    """
    Calcula velocidad usando diferencias finitas como en el taller Python
    """
    if len(x_values) < 2 or len(t_values) < 2:
        return np.array([])
    
    dx_dt = np.diff(x_values) / np.diff(t_values)
    return dx_dt

def calculate_kinetic_energy(mass, velocity_x, velocity_y):
    """
    Calcula energía cinética: E = 1/2 * m * v²
    """
    v_squared = velocity_x**2 + velocity_y**2
    return 0.5 * mass * v_squared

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
        
        # Sistema de tracking con Pandas
        self.tracking_data = []
        self.simulation_start_time = time.time()
        
        self.reset_rack()

    def reset_rack(self):
        # Limpiar bolas existentes
        for b in list(self.balls):
            if not b.in_pocket: 
                self.space.remove(b.shape, b.body)
        self.balls.clear()

        # Reiniciar tracking
        self.tracking_data = []
        self.simulation_start_time = time.time()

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

    def update_tracking(self):
        """Actualizar datos de tracking usando pandas como en el taller"""
        current_time = time.time() - self.simulation_start_time
        
        for ball in self.balls:
            if ball.in_pocket:
                continue
                
            x_px, y_px = ball.pos_px
            x_m, y_m = px_to_m(x_px), px_to_m(y_px)
            vx_ms, vy_ms = ball.vel_ms
            speed_ms = ball.speed_ms
            kinetic_energy = calculate_kinetic_energy(BALL_MASS, vx_ms, vy_ms)
            
            # Agregar punto de datos
            data_point = {
                'timestamp': current_time,
                'ball_id': ball.id,
                'x_m': x_m,
                'y_m': y_m,
                'x_px': x_px,
                'y_px': y_px,
                'vx_ms': vx_ms,
                'vy_ms': vy_ms,
                'speed_ms': speed_ms,
                'kinetic_energy_J': kinetic_energy
            }
            
            self.tracking_data.append(data_point)

    def get_tracking_dataframe(self):
        """Convertir datos de tracking a DataFrame de pandas"""
        if not self.tracking_data:
            return pd.DataFrame()
        
        df = pd.DataFrame(self.tracking_data)
        return df

    def export_tracking_data(self, filename='ball_tracking_data.csv'):
        """Exportar datos de tracking a CSV"""
        df = self.get_tracking_dataframe()
        if not df.empty:
            df.to_csv(filename, index=False)
            print(f"Datos exportados a {filename}")
            return True
        return False

    def generate_physics_plots(self):
        """Generar gráficos individuales por bola con mejores colores"""
        df = self.get_tracking_dataframe()
        if df.empty:
            print("No hay datos para graficar")
            return
        
        # Colores mejorados para cada bola (evitar blanco)
        colors_plot = {
            0: '#FF4444',     # Bola blanca -> Rojo brillante para gráficos
            1: '#FFD700',     # Amarillo
            2: '#4169E1',     # Azul real
            3: '#DC143C',     # Rojo carmesí
            4: '#9932CC',     # Púrpura oscuro
            5: '#FF8C00',     # Naranja oscuro
            6: '#228B22',     # Verde bosque
            7: '#8B4513',     # Marrón silla
            8: '#2F2F2F',     # Negro -> Gris muy oscuro
            9: '#FFB6C1',     # Rosa claro
            10: '#87CEEB',    # Azul cielo
            11: '#FF69B4',    # Rosa intenso
            12: '#708090',    # Gris pizarra
            13: '#00CED1',    # Turquesa oscuro
            14: '#32CD32',    # Verde lima
            15: '#800080'     # Púrpura
        }
        
        # Obtener bolas activas con datos suficientes
        active_balls = []
        for ball_id in df['ball_id'].unique():
            ball_data = df[df['ball_id'] == ball_id]
            if len(ball_data) > 5:  # Mínimo 5 puntos para graficar
                active_balls.append(ball_id)
        
        if not active_balls:
            print("No hay suficientes datos para graficar")
            return
        
        # Crear una ventana de gráficos por cada bola activa
        for ball_id in active_balls:
            ball_data = df[df['ball_id'] == ball_id]
            
            # Crear figura individual para cada bola
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
            
            # Nombre de la bola
            ball_name = "Bola Blanca" if ball_id == 0 else f"Bola {ball_id}"
            fig.suptitle(f'Análisis Físico - {ball_name}', fontsize=16, fontweight='bold')
            
            # Color para esta bola
            color = colors_plot.get(ball_id, '#000000')
            
            # 1. Trayectoria (X vs Y)
            ax1.plot(ball_data['x_m'], ball_data['y_m'], 
                    color=color, linewidth=3, alpha=0.8, marker='o', markersize=2)
            ax1.set_xlabel('Posición X (m)', fontsize=10)
            ax1.set_ylabel('Posición Y (m)', fontsize=10)
            ax1.set_title(f'Trayectoria - {ball_name}', fontsize=12, fontweight='bold')
            ax1.grid(True, alpha=0.3)
            ax1.set_aspect('equal', adjustable='box')
            
            # Marcar posición inicial y final
            if len(ball_data) > 0:
                start_x, start_y = ball_data.iloc[0]['x_m'], ball_data.iloc[0]['y_m']
                end_x, end_y = ball_data.iloc[-1]['x_m'], ball_data.iloc[-1]['y_m']
                ax1.plot(start_x, start_y, 'go', markersize=8, label='Inicio')
                ax1.plot(end_x, end_y, 'ro', markersize=8, label='Final')
                ax1.legend()
            
            # 2. Velocidad en X vs Tiempo
            ax2.plot(ball_data['timestamp'], ball_data['vx_ms'], 
                    color=color, linewidth=2, alpha=0.8)
            ax2.set_xlabel('Tiempo (s)', fontsize=10)
            ax2.set_ylabel('Velocidad X (m/s)', fontsize=10)
            ax2.set_title(f'Velocidad en X vs Tiempo - {ball_name}', fontsize=12)
            ax2.grid(True, alpha=0.3)
            ax2.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            
            # 3. Velocidad en Y vs Tiempo
            ax3.plot(ball_data['timestamp'], ball_data['vy_ms'], 
                    color=color, linewidth=2, alpha=0.8)
            ax3.set_xlabel('Tiempo (s)', fontsize=10)
            ax3.set_ylabel('Velocidad Y (m/s)', fontsize=10)
            ax3.set_title(f'Velocidad en Y vs Tiempo - {ball_name}', fontsize=12)
            ax3.grid(True, alpha=0.3)
            ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            
            # 4. Energía Cinética vs Tiempo
            ax4.plot(ball_data['timestamp'], ball_data['kinetic_energy_J'], 
                    color=color, linewidth=2, alpha=0.8)
            ax4.set_xlabel('Tiempo (s)', fontsize=10)
            ax4.set_ylabel('Energía Cinética (J)', fontsize=10)
            ax4.set_title(f'Energía Cinética vs Tiempo - {ball_name}', fontsize=12)
            ax4.grid(True, alpha=0.3)
            ax4.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            
            # Agregar estadísticas en cada gráfico
            max_speed = ball_data['speed_ms'].max()
            avg_speed = ball_data['speed_ms'].mean()
            max_energy = ball_data['kinetic_energy_J'].max()
            
            # Texto con estadísticas
            stats_text = f'Vel. máx: {max_speed:.3f} m/s\nVel. prom: {avg_speed:.3f} m/s\nE. máx: {max_energy:.4f} J'
            ax4.text(0.02, 0.98, stats_text, transform=ax4.transAxes, 
                    fontsize=9, verticalalignment='top', 
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            
            plt.tight_layout()
            plt.show()
        
        print(f"Se generaron {len(active_balls)} gráficos individuales")
        
        # Exportar automáticamente los datos
        self.export_tracking_data()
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
        """Paso de simulación mejorado con tracking automático"""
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

        # Actualizar tracking automáticamente
        self.update_tracking()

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