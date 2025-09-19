import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from video_tracker import RealPoolTracker
import os

class PoolVideoAnalyzer:
    def __init__(self):
        self.real_data = None
        self.sim_data = None
        
    def load_real_data(self, csv_file):
        """Cargar datos de video real"""
        if os.path.exists(csv_file):
            self.real_data = pd.read_csv(csv_file)
            print(f"Datos reales cargados: {len(self.real_data)} puntos")
            return True
        return False
    
    def load_simulation_data(self, csv_file, ball_id=0):
        """Cargar datos de simulación (solo bola blanca)"""
        if os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
            self.sim_data = df[df['ball_id'] == ball_id].copy()
            print(f"Datos de simulación cargados: {len(self.sim_data)} puntos")
            return True
        return False
    
    
    def compare_trajectories(self):
        """Comparar trayectorias real vs simulación"""
        if self.real_data is None or self.sim_data is None:
            print("Faltan datos para comparar")
            return
        
        # LIMPIAR FIGURAS ANTERIORES
        plt.close('all')
        plt.clf()
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # POSICIONAR LA VENTANA
        mngr = fig.canvas.manager
        mngr.window.wm_geometry("+150+100")  # Posición diferente
        
        # Trayectorias separadas
        ax1.plot(self.real_data['x_m'], self.real_data['y_m'], 
                'r-', linewidth=2, label='Video Real', alpha=0.8)
        ax1.set_title('Trayectoria Real')
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        ax1.grid(True, alpha=0.3)
        ax1.set_aspect('equal')
        
        ax2.plot(self.sim_data['x_m'], self.sim_data['y_m'], 
                'b-', linewidth=2, label='Simulación', alpha=0.8)
        ax2.set_title('Trayectoria Simulada')
        ax2.set_xlabel('X (m)')
        ax2.set_ylabel('Y (m)')
        ax2.grid(True, alpha=0.3)
        ax2.set_aspect('equal')
        
        plt.tight_layout()
        plt.show(block=True)
    
    def analyze_physics_accuracy(self):
        """Analizar precisión de la física"""
        if self.real_data is None or self.sim_data is None:
            print("Faltan datos para analizar")
            return
        
        # LIMPIAR FIGURAS ANTERIORES
        plt.close('all')
        plt.clf()
        
        # Sincronizar datos por tiempo (interpolación)
        min_time = max(self.real_data['timestamp'].min(), self.sim_data['timestamp'].min())
        max_time = min(self.real_data['timestamp'].max(), self.sim_data['timestamp'].max())
        
        # Crear timeline común
        time_points = np.linspace(min_time, max_time, 100)
        
        # Interpolar posiciones
        real_x = np.interp(time_points, self.real_data['timestamp'], self.real_data['x_m'])
        real_y = np.interp(time_points, self.real_data['timestamp'], self.real_data['y_m'])
        sim_x = np.interp(time_points, self.sim_data['timestamp'], self.sim_data['x_m'])
        sim_y = np.interp(time_points, self.sim_data['timestamp'], self.sim_data['y_m'])
        
        # Calcular errores
        error_x = np.abs(real_x - sim_x)
        error_y = np.abs(real_y - sim_y)
        error_total = np.sqrt(error_x**2 + error_y**2)
        
        # Estadísticas
        print("=== ANÁLISIS DE PRECISIÓN ===")
        print(f"Error promedio en X: {error_x.mean():.4f} m")
        print(f"Error promedio en Y: {error_y.mean():.4f} m")
        print(f"Error total promedio: {error_total.mean():.4f} m")
        print(f"Error máximo: {error_total.max():.4f} m")
        print(f"Desviación estándar: {error_total.std():.4f} m")
        
        # Gráfico de errores
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 10))
        
        # POSICIONAR LA VENTANA EN OTRA UBICACIÓN
        mngr = fig.canvas.manager
        mngr.window.wm_geometry("+200+150")  # Posición diferente
        
        ax1.plot(time_points, error_x, 'r-', linewidth=2)
        ax1.set_title('Error en X vs Tiempo')
        ax1.set_xlabel('Tiempo (s)')
        ax1.set_ylabel('Error X (m)')
        ax1.grid(True, alpha=0.3)
        
        ax2.plot(time_points, error_y, 'g-', linewidth=2)
        ax2.set_title('Error en Y vs Tiempo')
        ax2.set_xlabel('Tiempo (s)')
        ax2.set_ylabel('Error Y (m)')
        ax2.grid(True, alpha=0.3)
        
        ax3.plot(time_points, error_total, 'b-', linewidth=2)
        ax3.set_title('Error Total vs Tiempo')
        ax3.set_xlabel('Tiempo (s)')
        ax3.set_ylabel('Error Total (m)')
        ax3.grid(True, alpha=0.3)
        
        # Histograma de errores
        ax4.hist(error_total, bins=20, alpha=0.7, color='purple')
        ax4.set_title('Distribución de Errores')
        ax4.set_xlabel('Error (m)')
        ax4.set_ylabel('Frecuencia')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show(block=True)    

    def analyze_physics_accuracy(self):
        """Analizar precisión de la física"""
        if self.real_data is None or self.sim_data is None:
            print("Faltan datos para analizar")
            return
        
        # Sincronizar datos por tiempo (interpolación)
        min_time = max(self.real_data['timestamp'].min(), self.sim_data['timestamp'].min())
        max_time = min(self.real_data['timestamp'].max(), self.sim_data['timestamp'].max())
        
        # Crear timeline común
        time_points = np.linspace(min_time, max_time, 100)
        
        # Interpolar posiciones
        real_x = np.interp(time_points, self.real_data['timestamp'], self.real_data['x_m'])
        real_y = np.interp(time_points, self.real_data['timestamp'], self.real_data['y_m'])
        sim_x = np.interp(time_points, self.sim_data['timestamp'], self.sim_data['x_m'])
        sim_y = np.interp(time_points, self.sim_data['timestamp'], self.sim_data['y_m'])
        
        # Calcular errores
        error_x = np.abs(real_x - sim_x)
        error_y = np.abs(real_y - sim_y)
        error_total = np.sqrt(error_x**2 + error_y**2)
        
        # Estadísticas
        print("=== ANÁLISIS DE PRECISIÓN ===")
        print(f"Error promedio en X: {error_x.mean():.4f} m")
        print(f"Error promedio en Y: {error_y.mean():.4f} m")
        print(f"Error total promedio: {error_total.mean():.4f} m")
        print(f"Error máximo: {error_total.max():.4f} m")
        print(f"Desviación estándar: {error_total.std():.4f} m")
        
        # Gráfico de errores
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 10))
        
        ax1.plot(time_points, error_x, 'r-', linewidth=2)
        ax1.set_title('Error en X vs Tiempo')
        ax1.set_xlabel('Tiempo (s)')
        ax1.set_ylabel('Error X (m)')
        ax1.grid(True, alpha=0.3)
        
        ax2.plot(time_points, error_y, 'g-', linewidth=2)
        ax2.set_title('Error en Y vs Tiempo')
        ax2.set_xlabel('Tiempo (s)')
        ax2.set_ylabel('Error Y (m)')
        ax2.grid(True, alpha=0.3)
        
        ax3.plot(time_points, error_total, 'b-', linewidth=2)
        ax3.set_title('Error Total vs Tiempo')
        ax3.set_xlabel('Tiempo (s)')
        ax3.set_ylabel('Error Total (m)')
        ax3.grid(True, alpha=0.3)
        
        # Histograma de errores
        ax4.hist(error_total, bins=20, alpha=0.7, color='purple')
        ax4.set_title('Distribución de Errores')
        ax4.set_xlabel('Error (m)')
        ax4.set_ylabel('Frecuencia')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()

def main():
    """Ejemplo de uso del analizador"""
    analyzer = PoolVideoAnalyzer()
    
    # Cargar datos
    if analyzer.load_real_data('real_pool_tracking.csv'):
        if analyzer.load_simulation_data('ball_tracking_data.csv'):
            analyzer.compare_trajectories()
            analyzer.analyze_physics_accuracy()
        else:
            print("No se pudieron cargar datos de simulación")
    else:
        print("No se pudieron cargar datos reales")

if __name__ == "__main__":
    main()