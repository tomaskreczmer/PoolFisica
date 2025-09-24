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
        """Generar los MISMOS gráficos que el video tracker: posición, velocidad y aceleración vs tiempo"""
        df = self.get_tracking_dataframe()
        if df.empty:
            print("No hay datos para graficar")
            return
        
        # Filtrar solo la bola blanca (ball_id == 0) para comparar con video
        df_cue = df[df['ball_id'] == 0].copy()
        
        if df_cue.empty:
            print("No hay datos de la bola blanca para graficar")
            return
        
        # LIMPIAR FIGURAS ANTERIORES
        plt.close('all')
        plt.clf()
        
        # Calcular aceleración usando el mismo método que el video tracker
        if len(df_cue) > 2:
            ax_list = []
            ay_list = []
            
            for i in range(1, len(df_cue) - 1):
                dt1 = df_cue.iloc[i]['timestamp'] - df_cue.iloc[i-1]['timestamp']
                dt2 = df_cue.iloc[i+1]['timestamp'] - df_cue.iloc[i]['timestamp']
                
                if dt1 > 0 and dt2 > 0:
                    v1x = df_cue.iloc[i-1]['vx_ms']
                    v2x = df_cue.iloc[i]['vx_ms']
                    v3x = df_cue.iloc[i+1]['vx_ms']
                    
                    v1y = df_cue.iloc[i-1]['vy_ms']
                    v2y = df_cue.iloc[i]['vy_ms']
                    v3y = df_cue.iloc[i+1]['vy_ms']
                    
                    # Aceleración promedio (mismo cálculo que video tracker)
                    ax = (v3x - v1x) / (dt1 + dt2)
                    ay = (v3y - v1y) / (dt1 + dt2)
                    
                    ax_list.append(ax)
                    ay_list.append(ay)
                else:
                    ax_list.append(0)
                    ay_list.append(0)
            
            # Crear DataFrame de aceleración (sin los extremos)
            df_accel = df_cue.iloc[1:-1].copy()
            df_accel['ax'] = ax_list
            df_accel['ay'] = ay_list
            df_accel['a_total'] = np.sqrt(np.array(ax_list)**2 + np.array(ay_list)**2)
        
        # CREAR FIGURA CON EL MISMO FORMATO QUE EL VIDEO TRACKER
        fig = plt.figure(figsize=(14, 12))
        fig.suptitle(f'Análisis Físico de la Simulación @{FPS}fps\nBola Blanca - Modelo Pymunk', 
                    fontsize=16, fontweight='bold')
        
        # POSICIONAR LA VENTANA
        mngr = fig.canvas.manager
        mngr.window.wm_geometry("+150+100")  # Posición diferente al video tracker
        
        # 1. POSICIÓN VS TIEMPO (mismo estilo que video tracker)
        ax1 = plt.subplot(3, 1, 1)
        ax1.plot(df_cue['timestamp'], df_cue['x_m'], 
                'r-', linewidth=2, alpha=0.8, label='Posición X Simulación', marker='o', markersize=2)
        ax1.plot(df_cue['timestamp'], df_cue['y_m'], 
                'g-', linewidth=2, alpha=0.8, label='Posición Y Simulación', marker='s', markersize=2)
        ax1.set_ylabel('Posición (m)')
        ax1.set_title('Posición vs Tiempo')
        ax1.set_xlabel('Tiempo (s)')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # 2. VELOCIDAD VS TIEMPO (mismo estilo que video tracker)
        ax2 = plt.subplot(3, 1, 2)
        ax2.plot(df_cue['timestamp'], df_cue['vx_ms'], 
                'b-', linewidth=2, alpha=0.8, label='Velocidad X Simulación', marker='o', markersize=2)
        ax2.plot(df_cue['timestamp'], df_cue['vy_ms'], 
                'c-', linewidth=2, alpha=0.8, label='Velocidad Y Simulación', marker='s', markersize=2)
        ax2.plot(df_cue['timestamp'], df_cue['speed_ms'], 
                'm-', linewidth=3, alpha=0.8, label='Velocidad Total Simulación')
        ax2.set_ylabel('Velocidad (m/s)')
        ax2.set_title('Velocidad vs Tiempo')
        ax2.set_xlabel('Tiempo (s)')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        ax2.axhline(y=0, color='black', linestyle=':', alpha=0.5)
        
        # 3. ACELERACIÓN VS TIEMPO (mismo estilo que video tracker)
        ax3 = plt.subplot(3, 1, 3)
        if len(df_cue) > 2:
            ax3.plot(df_accel['timestamp'], df_accel['ax'], 
                    'orange', linewidth=2, alpha=0.8, label='Aceleración X (m/s²)', marker='o', markersize=2)
            ax3.plot(df_accel['timestamp'], df_accel['ay'], 
                    'purple', linewidth=2, alpha=0.8, label='Aceleración Y (m/s²)', marker='s', markersize=2)
            ax3.plot(df_accel['timestamp'], df_accel['a_total'], 
                    'red', linewidth=3, alpha=0.8, label='Aceleración Total (m/s²)')
            
            ax3.set_ylabel('Aceleración (m/s²)')
            ax3.set_title('Aceleración vs Tiempo')
            ax3.set_xlabel('Tiempo (s)')
            ax3.grid(True, alpha=0.3)
            ax3.legend()
            ax3.axhline(y=0, color='black', linestyle=':', alpha=0.5)
            
            # Estadísticas de aceleración (iguales que video tracker)
            print(f"\n📊 ESTADÍSTICAS DE ACELERACIÓN (SIMULACIÓN):")
            print(f"   Aceleración máxima: {df_accel['a_total'].max():.3f} m/s²")
            print(f"   Aceleración promedio: {df_accel['a_total'].mean():.3f} m/s²")
            print(f"   Desaceleración promedio: {abs(df_accel['a_total'].min()):.3f} m/s²")
        else:
            ax3.text(0.5, 0.5, 'Insuficientes datos para calcular aceleración', 
                    transform=ax3.transAxes, ha='center', va='center', fontsize=12)
            ax3.set_title('Aceleración vs Tiempo - Datos Insuficientes')
        
        # Información del análisis (mismo formato que video tracker)
        info_text = f'Simulación: {len(df_cue)} puntos @ {FPS}fps'
        info_text += f'\nEscala: {PIXELS_PER_METER:.1f} px/m'
        info_text += f'\nVelocidad máxima: {df_cue["speed_ms"].max():.2f} m/s'
        info_text += f'\nModelo: Pymunk Physics'
        
        # Añadir información en la esquina del último gráfico
        ax3.text(0.02, 0.98, info_text, transform=ax3.transAxes, 
                fontsize=10, verticalalignment='top', 
                bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
        
        # AJUSTAR ESPACIADO Y MOSTRAR
        plt.tight_layout()
        plt.subplots_adjust(top=0.93)  # Dejar espacio para el título
        
        # FORZAR ACTUALIZACIÓN DE LA VENTANA
        plt.draw()
        plt.pause(0.1)  # Pequeña pausa para que se renderice
        
        # MOSTRAR DE FORMA CONTROLADA
        plt.show(block=True)  # Bloquear hasta que se cierre la ventana
        
        # Estadísticas finales (iguales que video tracker)
        print(f"\n📈 RESUMEN DEL ANÁLISIS (SIMULACIÓN):")
        print(f"   Velocidad inicial: {df_cue['speed_ms'].iloc[0]:.3f} m/s")
        print(f"   Velocidad final: {df_cue['speed_ms'].iloc[-1]:.3f} m/s")
        print(f"   Distancia recorrida: {np.sqrt((df_cue['x_m'].iloc[-1] - df_cue['x_m'].iloc[0])**2 + (df_cue['y_m'].iloc[-1] - df_cue['y_m'].iloc[0])**2):.3f} m")
        print(f"   Duración total: {df_cue['timestamp'].iloc[-1]:.3f} segundos")
        print(f"   Puntos registrados: {len(df_cue)}")
        
        print(f"Se generó 1 gráfico de análisis físico de la simulación")
        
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