import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os
from config import *

class RealPoolTracker:
    

    def __init__(self, video_path, fps=120, ball_radius_px=25, table_scale_m=2.84):
        """
        Tracker optimizado para videos de pool 4K a 120fps
        """
        self.video_path = video_path
        self.fps = fps
        self.dt = 1.0 / fps
        self.ball_radius_px = ball_radius_px
        self.table_scale_m = table_scale_m
        
        # Para calibración automática usando marca de 1m
        self.one_meter_mark_found = False
        self.pixels_per_meter = None
        self.meter_per_pixel = None
        
        # Datos de tracking
        self.tracking_data = []
        self.ball_positions = []
        
        # Para cálculo de vectores velocidad en tiempo real
        self.previous_position = None
        self.previous_timestamp = None
        self.current_velocity = (0, 0)  # (vx, vy) en píxeles/segundo
        self.velocity_history = []  # Para suavizado
        
        # Parámetros MÁS PERMISIVOS para detección de bola blanca en 4K
        self.lower_white = np.array([0, 0, 160])    # Más permisivo en valor
        self.upper_white = np.array([180, 50, 255]) # Más permisivo en saturación
        
        # Parámetros para marca blanca de calibración
        self.calibration_mark_lower = np.array([0, 0, 200])
        self.calibration_mark_upper = np.array([180, 25, 255])
        
        # Estado
        self.is_calibrated = False
        self.video_orientation = None
        self.search_region = None
        
        # Configuración de vectores velocidad
        self.show_velocity_vector = True
        self.velocity_scale_factor = 5.0
        self.velocity_smoothing = 2
    
    def detect_video_orientation(self, frame):
        """Detectar si el video es horizontal o desde arriba"""
        height, width = frame.shape[:2]
        aspect_ratio = width / height
        
        if aspect_ratio > 1.5:
            self.video_orientation = 'horizontal'
            print("📹 Video horizontal detectado")
        else:
            self.video_orientation = 'top_down'
            print("📹 Video desde arriba detectado")
    
    def auto_calibrate_with_one_meter_mark(self, frame):
        """Calibración automática usando la marca de 1 metro"""
        if self.is_calibrated:
            return True
        
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.calibration_mark_lower, self.calibration_mark_upper)
        
        kernel = np.ones((3,3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        potential_marks = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if 100 < area < 5000:
                rect = cv2.minAreaRect(contour)
                width, height = rect[1]
                if width > 0 and height > 0:
                    aspect = max(width, height) / min(width, height)
                    if 1.5 < aspect < 10:
                        potential_marks.append(contour)
        
        if len(potential_marks) >= 2:
            centers = []
            for contour in potential_marks:
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    centers.append((cx, cy))
            
            if len(centers) >= 2:
                max_dist = 0
                best_pair = None
                
                for i in range(len(centers)):
                    for j in range(i+1, len(centers)):
                        dist = np.sqrt((centers[i][0] - centers[j][0])**2 + 
                                     (centers[i][1] - centers[j][1])**2)
                        if dist > max_dist:
                            max_dist = dist
                            best_pair = (centers[i], centers[j])
                
                if best_pair and max_dist > 200:
                    self.pixels_per_meter = max_dist / 1.0
                    self.meter_per_pixel = 1.0 / self.pixels_per_meter
                    self.is_calibrated = True
                    self.one_meter_mark_found = True
                    
                    print(f"🎯 Calibración automática exitosa!")
                    print(f"📏 Marca de 1m detectada: {max_dist:.1f} píxeles = 1 metro")
                    print(f"📐 Escala: {self.pixels_per_meter:.2f} píxeles/metro")
                    
                    return True
        
        return False
    
    def calculate_velocity(self, current_pos, timestamp):
        """Calcular velocidad instantánea con suavizado"""
        if self.previous_position is None or self.previous_timestamp is None:
            self.previous_position = current_pos
            self.previous_timestamp = timestamp
            return (0, 0)
        
        # Calcular velocidad instantánea
        dt = timestamp - self.previous_timestamp
        if dt > 0:
            vx = (current_pos[0] - self.previous_position[0]) / dt
            vy = (current_pos[1] - self.previous_position[1]) / dt
        else:
            vx, vy = 0, 0
        
        # Agregar a historial para suavizado
        self.velocity_history.append((vx, vy))
        if len(self.velocity_history) > self.velocity_smoothing:
            self.velocity_history.pop(0)
        
        # Calcular velocidad suavizada
        if len(self.velocity_history) > 0:
            avg_vx = sum(v[0] for v in self.velocity_history) / len(self.velocity_history)
            avg_vy = sum(v[1] for v in self.velocity_history) / len(self.velocity_history)
            self.current_velocity = (avg_vx, avg_vy)
        
        # Actualizar posición anterior
        self.previous_position = current_pos
        self.previous_timestamp = timestamp
        
        return self.current_velocity
    # Agregar esta función después de la línea 140 (después de calculate_velocity)

    def detect_white_ball(self, frame):
        """Detectar la bola blanca con detección mejorada para el inicio"""
        # Convertir a HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Crear máscara para objetos blancos
        mask = cv2.inRange(hsv, self.lower_white, self.upper_white)
        
        # Operaciones morfológicas adaptativas
        kernel_small = np.ones((3,3), np.uint8)
        kernel_medium = np.ones((5,5), np.uint8)
        kernel_large = np.ones((7,7), np.uint8)
        
        # Limpieza progresiva
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel_small)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_medium)
        
        # Encontrar contornos
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            candidates = []
            
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # Filtro de área MÁS PERMISIVO al inicio
                if area < 400:  # Reducido de 800 para detectar pelotas más pequeñas
                    continue
                
                # Si tenemos muy pocos datos, ser más permisivo con el área máxima
                max_area = 8000 if len(self.tracking_data) < 10 else 5000
                if area > max_area:
                    continue
                
                # Obtener círculo que encierra el contorno
                (x, y), radius = cv2.minEnclosingCircle(contour)
                
                # Filtro de radio MÁS PERMISIVO
                min_radius = 15 if len(self.tracking_data) < 10 else 20
                max_radius = 80 if len(self.tracking_data) < 10 else 60
                
                if not (min_radius <= radius <= max_radius):
                    continue
                
                # Calcular métricas de calidad
                perimeter = cv2.arcLength(contour, True)
                if perimeter == 0:
                    continue
                
                # Circularidad
                circularity = 4 * np.pi * area / (perimeter * perimeter)
                
                # Filtros MÁS PERMISIVOS al inicio
                min_circularity = 0.6 if len(self.tracking_data) < 10 else 0.75
                
                if circularity < min_circularity:
                    continue
                
                # Relación área/círculo envolvente
                circle_area = np.pi * radius * radius
                area_ratio = area / circle_area
                
                min_area_ratio = 0.5 if len(self.tracking_data) < 10 else 0.7
                
                if area_ratio < min_area_ratio:
                    continue
                
                # Aspect ratio (menos estricto al inicio)
                rect = cv2.minAreaRect(contour)
                width, height = rect[1]
                if width > 0 and height > 0:
                    aspect_ratio = max(width, height) / min(width, height)
                    max_aspect = 1.8 if len(self.tracking_data) < 10 else 1.3
                    
                    if aspect_ratio > max_aspect:
                        continue
                
                # Calcular score
                compactness = area / (perimeter * perimeter) if perimeter > 0 else 0
                score = circularity * 0.4 + area_ratio * 0.3 + compactness * 0.2 + (1.0/aspect_ratio) * 0.1
                
                # Bonus si está cerca de la posición anterior
                position_bonus = 0
                if len(self.tracking_data) > 0:
                    last_pos = self.ball_positions[-1]
                    distance = np.sqrt((x - last_pos[0])**2 + (y - last_pos[1])**2)
                    # Si está cerca de la última posición, darle bonus
                    if distance < 100:  # Píxeles
                        position_bonus = 0.1 * (1.0 - distance/100.0)
                
                final_score = score + position_bonus
                
                candidates.append({
                    'position': (float(x), float(y), float(radius)),
                    'score': final_score,
                    'area': area,
                    'circularity': circularity,
                    'area_ratio': area_ratio,
                    'aspect_ratio': aspect_ratio
                })
            
            # Ordenar candidatos por score
            candidates.sort(key=lambda c: c['score'], reverse=True)
            
            # Umbral de score adaptativo
            min_score = 0.4 if len(self.tracking_data) < 10 else 0.6
            
            # Devolver el mejor candidato si pasa el umbral
            if candidates and candidates[0]['score'] > min_score:
                best = candidates[0]
                
                # Debug para los primeros frames
                if len(self.tracking_data) < 20:
                    print(f"Detección frame {len(self.tracking_data)}: score={best['score']:.2f}, "
                          f"área={best['area']:.0f}, circularidad={best['circularity']:.2f}")
                
                return best['position']
        
        return None
    # ... [resto de métodos sin cambios] ...
    def manual_calibration(self, frame):
        """Calibración manual para casos donde la automática falla"""
        print("🎯 Calibración manual:")
        print("   1. Haz clic en el punto de salida de la bola")
        print("   2. Haz clic en la marca de 1 metro")
        
        points = []
        
        def mouse_callback(event, x, y, flags, param):
            if event == cv2.EVENT_LBUTTONDOWN:
                scale_factor = 1.0 / (0.3 if frame.shape[1] > 1920 else 0.6)
                actual_x = int(x * scale_factor)
                actual_y = int(y * scale_factor)
                
                points.append((actual_x, actual_y))
                
                calib_frame = frame.copy()
                for i, pt in enumerate(points):
                    color = (0, 255, 0) if i == 0 else (0, 0, 255)
                    cv2.circle(calib_frame, (int(pt[0] * (1/scale_factor)), int(pt[1] * (1/scale_factor))), 10, color, -1)
                    cv2.putText(calib_frame, f"P{i+1}", (int(pt[0] * (1/scale_factor)) + 15, int(pt[1] * (1/scale_factor))), 
                              cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                
                preview_scale = 0.3 if frame.shape[1] > 1920 else 0.6
                calib_preview = cv2.resize(calib_frame, None, fx=preview_scale, fy=preview_scale)
                cv2.imshow('Calibración Manual', calib_preview)
                
                if len(points) == 2:
                    dist_px = np.sqrt((points[1][0] - points[0][0])**2 + 
                                    (points[1][1] - points[0][1])**2)
                    
                    print(f"📏 Distancia medida: {dist_px:.1f} píxeles")
                    print(f"📐 Configurando como 1 metro de referencia")
                    
                    self.pixels_per_meter = dist_px / 1.0
                    self.meter_per_pixel = 1.0 / self.pixels_per_meter
                    self.is_calibrated = True
                    
                    print(f"✅ Calibración manual completada: {self.pixels_per_meter:.2f} px/m")
        
        preview_scale = 0.3 if frame.shape[1] > 1920 else 0.6
        calib_preview = cv2.resize(frame, None, fx=preview_scale, fy=preview_scale)
        
        cv2.namedWindow('Calibración Manual')
        cv2.setMouseCallback('Calibración Manual', mouse_callback)
        cv2.imshow('Calibración Manual', calib_preview)
        cv2.waitKey(0)
        cv2.destroyWindow('Calibración Manual')
    
    def calculate_physics_data(self):
        """Los datos de velocidad ya están calculados en tiempo real"""
        if len(self.tracking_data) < 2:
            print("❌ Insuficientes datos para calcular física")
            return None
        
        df = pd.DataFrame(self.tracking_data)
        
        # Agregar energía cinética si está calibrado
        if self.is_calibrated and 'speed_ms' in df.columns:
            mass = 0.17  # kg
            df['kinetic_energy_J'] = 0.5 * mass * df['speed_ms']**2
            
            print(f"✅ Datos físicos calculados para {len(df)} puntos")
            print(f"📊 Velocidad máxima: {df['speed_ms'].max():.3f} m/s")
            print(f"📊 Velocidad promedio: {df['speed_ms'].mean():.3f} m/s")
        
        return df
    
    def export_data(self, filename='real_pool_4k_tracking.csv'):
        """Exportar datos con velocidades ya calculadas"""
        if not self.tracking_data:
            print("❌ No hay datos para exportar")
            return False
        
        df = pd.DataFrame(self.tracking_data)
        
        # Metadatos
        metadata = {
            'video_file': os.path.basename(self.video_path),
            'fps': self.fps,
            'resolution': '3840x2160',
            'calibrated': self.is_calibrated,
            'pixels_per_meter': self.pixels_per_meter if self.is_calibrated else None,
            'total_points': len(df),
            'duration_seconds': df['timestamp'].max() if len(df) > 0 else 0,
            'orientation': self.video_orientation,
            'velocity_vectors_included': True
        }
        
        # Guardar CSV con metadatos
        with open(filename, 'w') as f:
            f.write(f"# Video tracking data with velocity vectors from {metadata['video_file']}\n")
            f.write(f"# Resolution: {metadata['resolution']} @ {metadata['fps']}fps\n")
            f.write(f"# Calibrated: {metadata['calibrated']}\n")
            f.write(f"# Velocity vectors: {metadata['velocity_vectors_included']}\n")
            f.write(f"# Orientation: {metadata['orientation']}\n")
            f.write(f"# Total points: {metadata['total_points']}\n")
            f.write(f"# Duration: {metadata['duration_seconds']:.3f}s\n")
            if metadata['pixels_per_meter']:
                f.write(f"# Scale: {metadata['pixels_per_meter']:.2f} pixels/meter\n")
            f.write("#\n")
        
        df.to_csv(filename, mode='a', index=False)
        
        print(f"💾 Datos exportados a {filename}")
        print(f"📊 {len(df)} puntos con vectores de velocidad, duración: {metadata['duration_seconds']:.3f}s")
        
        return True
    
    def generate_comparison_plots(self, simulation_csv=None):
        """Generar gráficos de posición, velocidad y aceleración vs tiempo"""
        if not self.tracking_data:
            print("❌ No hay datos de video para graficar")
            return
        
        # LIMPIAR FIGURAS ANTERIORES
        plt.close('all')
        plt.clf()
        
        df_real = pd.DataFrame(self.tracking_data)
        
        # Calcular aceleración
        if len(df_real) > 2:
            # Aceleración en X
            ax_list = []
            ay_list = []
            
            for i in range(1, len(df_real) - 1):
                dt1 = df_real.iloc[i]['timestamp'] - df_real.iloc[i-1]['timestamp']
                dt2 = df_real.iloc[i+1]['timestamp'] - df_real.iloc[i]['timestamp']
                
                if dt1 > 0 and dt2 > 0:
                    if self.is_calibrated:
                        v1x = df_real.iloc[i-1]['vx_ms']
                        v2x = df_real.iloc[i]['vx_ms']
                        v3x = df_real.iloc[i+1]['vx_ms']
                        
                        v1y = df_real.iloc[i-1]['vy_ms']
                        v2y = df_real.iloc[i]['vy_ms']
                        v3y = df_real.iloc[i+1]['vy_ms']
                    else:
                        v1x = df_real.iloc[i-1]['vx_px_s']
                        v2x = df_real.iloc[i]['vx_px_s']
                        v3x = df_real.iloc[i+1]['vx_px_s']
                        
                        v1y = df_real.iloc[i-1]['vy_px_s']
                        v2y = df_real.iloc[i]['vy_px_s']
                        v3y = df_real.iloc[i+1]['vy_px_s']
                    
                    # Aceleración promedio
                    ax = (v3x - v1x) / (dt1 + dt2)
                    ay = (v3y - v1y) / (dt1 + dt2)
                    
                    ax_list.append(ax)
                    ay_list.append(ay)
                else:
                    ax_list.append(0)
                    ay_list.append(0)
            
            # Agregar aceleración al DataFrame (sin los extremos)
            df_accel = df_real.iloc[1:-1].copy()
            df_accel['ax'] = ax_list
            df_accel['ay'] = ay_list
            df_accel['a_total'] = np.sqrt(np.array(ax_list)**2 + np.array(ay_list)**2)
        
        # Cargar datos de simulación si existen
        df_sim = None
        if simulation_csv and os.path.exists(simulation_csv):
            df_sim = pd.read_csv(simulation_csv)
            df_sim = df_sim[df_sim['ball_id'] == 0]
            print(f"📊 Datos de simulación cargados: {len(df_sim)} puntos")
        
        # CREAR FIGURA NUEVA CON POSICIÓN ESPECÍFICA
        fig = plt.figure(figsize=(14, 12))
        fig.suptitle(f'Análisis Físico del Video 4K@{self.fps}fps\n{os.path.basename(self.video_path)}', 
                    fontsize=16, fontweight='bold')
        
        # POSICIONAR LA VENTANA EN LA PANTALLA
        mngr = fig.canvas.manager
        mngr.window.wm_geometry("+100+50")  # Posición x=100, y=50
        
        # 1. POSICIÓN VS TIEMPO
        ax1 = plt.subplot(3, 1, 1)
        if self.is_calibrated:
            ax1.plot(df_real['timestamp'], df_real['x_m'], 
                    'r-', linewidth=2, alpha=0.8, label='Posición X Real', marker='o', markersize=2)
            ax1.plot(df_real['timestamp'], df_real['y_m'], 
                    'g-', linewidth=2, alpha=0.8, label='Posición Y Real', marker='s', markersize=2)
            ax1.set_ylabel('Posición (m)')
            
            if df_sim is not None:
                ax1.plot(df_sim['timestamp'], df_sim['x_m'], 
                        'r--', linewidth=2, alpha=0.7, label='Posición X Simulación')
                ax1.plot(df_sim['timestamp'], df_sim['y_m'], 
                        'g--', linewidth=2, alpha=0.7, label='Posición Y Simulación')
        else:
            ax1.plot(df_real['timestamp'], df_real['x_px'], 
                    'r-', linewidth=2, alpha=0.8, label='Posición X (px)', marker='o', markersize=2)
            ax1.plot(df_real['timestamp'], df_real['y_px'], 
                    'g-', linewidth=2, alpha=0.8, label='Posición Y (px)', marker='s', markersize=2)
            ax1.set_ylabel('Posición (px)')
        
        ax1.set_title('Posición vs Tiempo')
        ax1.set_xlabel('Tiempo (s)')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # 2. VELOCIDAD VS TIEMPO
        ax2 = plt.subplot(3, 1, 2)
        if self.is_calibrated:
            ax2.plot(df_real['timestamp'], df_real['vx_ms'], 
                    'b-', linewidth=2, alpha=0.8, label='Velocidad X Real', marker='o', markersize=2)
            ax2.plot(df_real['timestamp'], df_real['vy_ms'], 
                    'c-', linewidth=2, alpha=0.8, label='Velocidad Y Real', marker='s', markersize=2)
            ax2.plot(df_real['timestamp'], df_real['speed_ms'], 
                    'm-', linewidth=3, alpha=0.8, label='Velocidad Total Real')
            ax2.set_ylabel('Velocidad (m/s)')
            
            if df_sim is not None:
                ax2.plot(df_sim['timestamp'], df_sim['vx_ms'], 
                        'b--', linewidth=2, alpha=0.7, label='Velocidad X Simulación')
                ax2.plot(df_sim['timestamp'], df_sim['vy_ms'], 
                        'c--', linewidth=2, alpha=0.7, label='Velocidad Y Simulación')
                sim_speed = np.sqrt(df_sim['vx_ms']**2 + df_sim['vy_ms']**2)
                ax2.plot(df_sim['timestamp'], sim_speed, 
                        'm--', linewidth=3, alpha=0.7, label='Velocidad Total Simulación')
        else:
            ax2.plot(df_real['timestamp'], df_real['vx_px_s'], 
                    'b-', linewidth=2, alpha=0.8, label='Velocidad X (px/s)', marker='o', markersize=2)
            ax2.plot(df_real['timestamp'], df_real['vy_px_s'], 
                    'c-', linewidth=2, alpha=0.8, label='Velocidad Y (px/s)', marker='s', markersize=2)
            ax2.plot(df_real['timestamp'], df_real['speed_px_s'], 
                    'm-', linewidth=3, alpha=0.8, label='Velocidad Total (px/s)')
            ax2.set_ylabel('Velocidad (px/s)')
        
        ax2.set_title('Velocidad vs Tiempo')
        ax2.set_xlabel('Tiempo (s)')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        ax2.axhline(y=0, color='black', linestyle=':', alpha=0.5)
        
        # 3. ACELERACIÓN VS TIEMPO
        ax3 = plt.subplot(3, 1, 3)
        if len(df_real) > 2:
            unit = '(m/s²)' if self.is_calibrated else '(px/s²)'
            ax3.plot(df_accel['timestamp'], df_accel['ax'], 
                    'orange', linewidth=2, alpha=0.8, label=f'Aceleración X {unit}', marker='o', markersize=2)
            ax3.plot(df_accel['timestamp'], df_accel['ay'], 
                    'purple', linewidth=2, alpha=0.8, label=f'Aceleración Y {unit}', marker='s', markersize=2)
            ax3.plot(df_accel['timestamp'], df_accel['a_total'], 
                    'red', linewidth=3, alpha=0.8, label=f'Aceleración Total {unit}')
            
            ax3.set_ylabel(f'Aceleración {unit}')
            ax3.set_title('Aceleración vs Tiempo')
            ax3.set_xlabel('Tiempo (s)')
            ax3.grid(True, alpha=0.3)
            ax3.legend()
            ax3.axhline(y=0, color='black', linestyle=':', alpha=0.5)
            
            # Estadísticas de aceleración
            print(f"\n📊 ESTADÍSTICAS DE ACELERACIÓN:")
            print(f"   Aceleración máxima: {df_accel['a_total'].max():.3f} {unit}")
            print(f"   Aceleración promedio: {df_accel['a_total'].mean():.3f} {unit}")
            print(f"   Desaceleración promedio: {abs(df_accel['a_total'].min()):.3f} {unit}")
        else:
            ax3.text(0.5, 0.5, 'Insuficientes datos para calcular aceleración', 
                    transform=ax3.transAxes, ha='center', va='center', fontsize=12)
            ax3.set_title('Aceleración vs Tiempo - Datos Insuficientes')
        
        # Información del análisis
        info_text = f'Video 4K: {len(df_real)} puntos @ {self.fps}fps'
        if self.is_calibrated:
            info_text += f'\nEscala: {self.pixels_per_meter:.1f} px/m'
            info_text += f'\nVelocidad máxima: {df_real["speed_ms"].max():.2f} m/s'
        else:
            info_text += '\nSin calibrar (datos en píxeles)'
            info_text += f'\nVelocidad máxima: {df_real["speed_px_s"].max():.1f} px/s'
        
        if df_sim is not None:
            info_text += f'\nSimulación: {len(df_sim)} puntos'
        
        # Añadir información en la esquina del último gráfico
        ax3.text(0.02, 0.98, info_text, transform=ax3.transAxes, 
                fontsize=10, verticalalignment='top', 
                bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
        
        # AJUSTAR ESPACIADO Y MOSTRAR
        plt.tight_layout()
        plt.subplots_adjust(top=0.93)  # Dejar espacio para el título
        
        # FORZAR ACTUALIZACIÓN DE LA VENTANA
        plt.draw()
        plt.pause(0.1)  # Pequeña pausa para que se renderice
        
        # MOSTRAR DE FORMA CONTROLADA
        plt.show(block=True)  # Bloquear hasta que se cierre la ventana
        
        # Exportar datos incluyendo aceleración
        self.export_data()
        
        # Estadísticas finales
        print(f"\n📈 RESUMEN DEL ANÁLISIS:")
        if self.is_calibrated:
            print(f"   Velocidad inicial: {df_real['speed_ms'].iloc[0]:.3f} m/s")
            print(f"   Velocidad final: {df_real['speed_ms'].iloc[-1]:.3f} m/s")
            print(f"   Distancia recorrida: {np.sqrt((df_real['x_m'].iloc[-1] - df_real['x_m'].iloc[0])**2 + (df_real['y_m'].iloc[-1] - df_real['y_m'].iloc[0])**2):.3f} m")
        else:
            print(f"   Velocidad inicial: {df_real['speed_px_s'].iloc[0]:.1f} px/s")
            print(f"   Velocidad final: {df_real['speed_px_s'].iloc[-1]:.1f} px/s")
        
        print(f"   Duración total: {df_real['timestamp'].iloc[-1]:.3f} segundos")
        print(f"   Puntos detectados: {len(df_real)}")
   

    def track_video(self, show_preview=True, auto_calibrate=True, save_video=False, output_video_path=None):
        """Trackear video con opción de guardar el video procesado en formato MOV"""
        cap = cv2.VideoCapture(self.video_path)
        
        if not cap.isOpened():
            print(f"❌ Error: No se pudo abrir el video {self.video_path}")
            return False
        
        # Obtener propiedades del video
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        actual_fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"📹 Video: {width}x{height} @ {actual_fps}fps, {total_frames} frames")
        print(f"⏱️ Duración estimada: {total_frames/actual_fps:.2f} segundos")
        
        # Actualizar FPS si es diferente
        if abs(actual_fps - self.fps) > 1:
            print(f"🔄 Actualizando FPS: {self.fps} → {actual_fps}")
            self.fps = actual_fps
            self.dt = 1.0 / self.fps
        
        # CONFIGURAR ESCRITOR DE VIDEO SI SE REQUIERE GUARDAR EN MOV
        video_writer = None
        if save_video:
            if output_video_path is None:
                # Generar nombre automático con extensión MOV
                base_name = os.path.splitext(os.path.basename(self.video_path))[0]
                output_video_path = f"{base_name}_tracked.mov"
            
            # Codec QuickTime para archivos MOV
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # Compatible con MOV
            video_writer = cv2.VideoWriter(output_video_path, fourcc, self.fps, (width, height))
            
            if video_writer.isOpened():
                print(f"💾 Guardando video procesado en: {output_video_path}")
            else:
                print(f"❌ Error: No se pudo crear el archivo de video: {output_video_path}")
                save_video = False
        
        frame_count = 0
        start_time = time.time()
        calibration_attempts = 0
        
        # Para preview en 4K
        preview_scale = 0.3 if width > 1920 else 0.6
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            timestamp = frame_count * self.dt
            
            # Detectar orientación del video en el primer frame
            if frame_count == 0:
                self.detect_video_orientation(frame)
            
            # Intentar calibración automática
            if auto_calibrate and not self.is_calibrated and calibration_attempts < 100:
                if self.auto_calibrate_with_one_meter_mark(frame):
                    print("✅ Calibración automática completada")
                calibration_attempts += 1
            
            # Detectar bola blanca
            ball_pos = self.detect_white_ball(frame)
            
            if ball_pos:
                x_px, y_px, radius = ball_pos
                
                # DEBUG para los primeros frames
                if frame_count < 50 or frame_count % 120 == 0:
                    print(f"DEBUG Frame {frame_count}: Pelota detectada en ({x_px:.1f}, {y_px:.1f}), radio={radius:.1f}")
                
                # Calcular velocidad instantánea
                velocity_px_s = self.calculate_velocity((x_px, y_px), timestamp)
                
                # Convertir a metros si está calibrado
                if self.is_calibrated:
                    x_m = x_px * self.meter_per_pixel
                    y_m = y_px * self.meter_per_pixel
                    vx_ms = velocity_px_s[0] * self.meter_per_pixel
                    vy_ms = velocity_px_s[1] * self.meter_per_pixel
                else:
                    x_m = x_px
                    y_m = y_px
                    vx_ms = velocity_px_s[0]
                    vy_ms = velocity_px_s[1]
                
                # Guardar datos
                data_point = {
                    'timestamp': timestamp,
                    'frame': frame_count,
                    'x_px': x_px,
                    'y_px': y_px,
                    'x_m': x_m,
                    'y_m': y_m,
                    'radius_px': radius,
                    'vx_px_s': velocity_px_s[0],
                    'vy_px_s': velocity_px_s[1],
                    'vx_ms': vx_ms,
                    'vy_ms': vy_ms,
                    'speed_px_s': np.sqrt(velocity_px_s[0]**2 + velocity_px_s[1]**2),
                    'speed_ms': np.sqrt(vx_ms**2 + vy_ms**2) if self.is_calibrated else np.sqrt(velocity_px_s[0]**2 + velocity_px_s[1]**2),
                    'fps': self.fps
                }
                
                self.tracking_data.append(data_point)
                self.ball_positions.append((x_px, y_px))

                # DIBUJAR círculos con información de detección
                cv2.circle(frame, (int(x_px), int(y_px)), int(radius), (0, 0, 255), 5)
                cv2.circle(frame, (int(x_px), int(y_px)), int(radius * 1.3), (0, 0, 255), 2)
                
                # Añadir texto identificativo
                cv2.putText(frame, "PELOTA", (int(x_px) - 30, int(y_px) - int(radius) - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                # ✅ INFORMACIÓN EN PANTALLA
                info_text = [
                    f"Frame: {frame_count}/{total_frames}",
                    f"Tiempo: {timestamp:.3f}s",
                    f"Pos: ({int(x_px)}, {int(y_px)})",
                    f"Radio: {radius:.1f}px"
                ]
                
                if self.is_calibrated:
                    info_text.append(f"Pos real: ({x_m:.3f}, {y_m:.3f})m")
                    info_text.append(f"Escala: {self.pixels_per_meter:.1f}px/m")
                    info_text.append(f"Velocidad: {np.sqrt(vx_ms**2 + vy_ms**2):.2f} m/s")
                else:
                    info_text.append("Sin calibrar")
                    info_text.append(f"Velocidad: {np.sqrt(velocity_px_s[0]**2 + velocity_px_s[1]**2):.1f} px/s")
                
                # Dibujar información en la esquina superior izquierda
                for i, text in enumerate(info_text):
                    y_pos = 40 + i*35
                    cv2.rectangle(frame, (10, y_pos-25), (500, y_pos+10), (0, 0, 0), -1)
                    cv2.putText(frame, text, (20, y_pos), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            else:
                # DEBUG cuando NO se detecta
                if frame_count < 50:
                    print(f"DEBUG Frame {frame_count}: NO se detectó pelota")
            
            # AÑADIR INFORMACIÓN DE PROGRESO AL FRAME
            progress = (frame_count / total_frames) * 100
            progress_text = f"Progreso: {progress:.1f}%"
            cv2.rectangle(frame, (10, height-60), (300, height-20), (0, 0, 0), -1)
            cv2.putText(frame, progress_text, (20, height-35), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            # GUARDAR FRAME EN EL VIDEO SI ESTÁ HABILITADO
            if save_video and video_writer is not None:
                video_writer.write(frame)
            
            # ✅ MOSTRAR PREVIEW SIEMPRE (NO SOLO CUANDO SE DETECTA LA PELOTA)
            if show_preview:
                if preview_scale < 1.0:
                    preview_frame = cv2.resize(frame, None, fx=preview_scale, fy=preview_scale)
                else:
                    preview_frame = frame
                
                # Controles en el título de la ventana
                save_status = " - GUARDANDO VIDEO" if save_video else ""
                window_title = f'Pool Tracker 4K{save_status} - Q:salir, C:calibrar, SPACE:pausa, S:guardar video'
                cv2.imshow(window_title, preview_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('c'):
                    print("🎯 Calibración manual activada")
                    self.manual_calibration(frame)
                elif key == ord(' '):
                    print("⏸️ Pausado - presiona cualquier tecla para continuar")
                    cv2.waitKey(0)
                elif key == ord('s') and not save_video:
                    # Activar guardado de video a mitad del proceso
                    base_name = os.path.splitext(os.path.basename(self.video_path))[0]
                    output_path = f"{base_name}_tracked_from_frame_{frame_count}.mov"
                    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                    video_writer = cv2.VideoWriter(output_path, fourcc, self.fps, (width, height))
                    if video_writer.isOpened():
                        save_video = True
                        print(f"💾 Comenzando a guardar video desde frame {frame_count}: {output_path}")
            
            frame_count += 1
            
            # Progreso cada 500 frames
            if frame_count % 500 == 0:
                elapsed = time.time() - start_time
                fps_actual = frame_count / elapsed
                progress = (frame_count / total_frames) * 100
                print(f"📊 Progreso: {progress:.1f}% - {frame_count}/{total_frames} frames ({fps_actual:.1f} FPS de procesamiento)")
        
        # CERRAR RECURSOS
        cap.release()
        if video_writer is not None:
            video_writer.release()
            print(f"✅ Video guardado exitosamente: {output_video_path}")
        
        cv2.destroyAllWindows()
        
        print(f"✅ Tracking completado: {len(self.tracking_data)} puntos detectados")
        print(f"⏱️ Tiempo total de procesamiento: {time.time() - start_time:.2f} segundos")
        
        return len(self.tracking_data) > 0
def main():
    import sys
    
    if len(sys.argv) < 2:
        print("📖 USAGE para videos 4K@120fps:")
        print("  python video_tracker.py <video_4K.mov> [fps] [--save-video] [--output=nombre.mp4]")
        print("\n📝 EJEMPLOS:")
        print("  python video_tracker.py videos/pool_4k_shot1.mov 120")
        print("  python video_tracker.py videos/pool_4k_shot1.mov 120 --save-video")
        print("  python video_tracker.py videos/pool_4k_shot1.mov 120 --save-video --output=mi_tracking.mp4")
        print("\n🎯 CONTROLES DURANTE EL TRACKING:")
        print("  C - Calibración manual")
        print("  SPACE - Pausa/resume")
        print("  S - Activar/guardar video (si no se especificó al inicio)")
        print("  Q - Salir")
        return
    
    video_path = sys.argv[1]
    fps = 120
    save_video = False
    output_path = None
    
    # Procesar argumentos
    for arg in sys.argv[2:]:
        if arg.isdigit():
            fps = int(arg)
        elif arg == '--save-video':
            save_video = True
        elif arg.startswith('--output='):
            output_path = arg.split('=', 1)[1]
            save_video = True
    
    if not os.path.exists(video_path):
        print(f"❌ Error: El video {video_path} no existe")
        return
    
    print(f"🎱 Procesando video 4K: {video_path}")
    print(f"⚡ FPS configurado: {fps}")
    if save_video:
        if output_path:
            print(f"💾 Video se guardará como: {output_path}")
        else:
            base_name = os.path.splitext(os.path.basename(video_path))[0]
            output_path = f"{base_name}_tracked.mp4"
            print(f"💾 Video se guardará como: {output_path}")
    
    # Crear tracker optimizado para 4K
    tracker = RealPoolTracker(video_path, fps=fps, ball_radius_px=25)
    
    # Procesar video
    success = tracker.track_video(show_preview=True, auto_calibrate=True, 
                                 save_video=save_video, output_video_path=output_path)
    
    if success:
        print("\n🎨 ¿Deseas generar gráficos comparativos? (y/n)")
        if input().lower() == 'y':
            sim_file = 'ball_tracking_data.csv'
            if os.path.exists(sim_file):
                print(f"📊 Comparando con simulación: {sim_file}")
                tracker.generate_comparison_plots(sim_file)
            else:
                print("📈 Generando gráficos solo del video real")
                tracker.generate_comparison_plots()
    else:
        print("❌ Error en el tracking del video")

if __name__ == "__main__":
    main()
