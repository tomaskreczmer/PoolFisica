"# 🎱 Simulador de Pool - Física Computacional

Un simulador de billar/pool desarrollado en Python que implementa física realista con colisiones elásticas centrales, conservación de momento y energía cinética. Este proyecto es ideal para estudiar conceptos de mecánica clásica y física computacional.

## 📋 Características

### Física Implementada
- **Colisiones elásticas centrales** entre bolas
- **Conservación del momento lineal** en ambas direcciones (X, Y)
- **Conservación de la energía cinética** del sistema
- **Fricción configurable** para simular diferentes superficies
- **Movimiento sin deslizamiento** (simplificación para choques centrales)
- **Detección precisa de troneras** con zonas de captura realistas

### Características del Simulador
- **16 bolas** (1 blanca + 15 numeradas) con colores distintivos
- **Mesa de pool realista** con 6 troneras y dimensiones proporcionadas
- **Sistema de disparo intuitivo** con línea de puntería y control de potencia
- **Panel de información física** en tiempo real con métricas detalladas
- **Visualización de vectores de velocidad** (opcional)
- **Controles de simulación** (pausa, reinicio, parada manual)

### Información Física en Tiempo Real
- Velocidades individuales y promedio de las bolas
- Energía cinética total y por bola
- Momento lineal en componentes X, Y y magnitud total
- Eficiencia energética del sistema
- Estado detallado de la bola blanca
- Parámetros de simulación (FPS, timestep, thresholds)

## 🚀 Instalación

### Requisitos Previos
- Python 3.7 o superior
- pip (gestor de paquetes de Python)

### Instalación de Dependencias

1. **Clona o descarga el repositorio:**
   ```bash
   git clone https://github.com/giuliagiacomodonato/PoolFisica.git
   cd PoolFisica
   ```

2. **Instala las librerías necesarias:**
   ```bash
   pip install pygame pymunk
   ```

   **O usando requirements.txt:**
   ```bash
   pip install -r requirements.txt
   ```

### Librerías Utilizadas

- **pygame** (2.5.0+): Motor gráfico para la interfaz y renderizado
- **pymunk** (6.4.0+): Motor de física 2D basado en Chipmunk
- **math**: Biblioteca estándar para cálculos matemáticos

## 🎮 Cómo Usar

### Ejecutar el Simulador
```bash
python main.py
```

### Controles
| Tecla/Acción | Función |
|--------------|---------|
| **Click + Arrastrar** | Apuntar y disparar la bola blanca |
| **R** | Reiniciar el juego |
| **P** | Pausar/Reanudar la simulación |
| **S** | Parar todas las bolas instantáneamente |
| **V** | Mostrar/ocultar vectores de velocidad |
| **H** | Mostrar/ocultar ayuda en pantalla |
| **ESC** | Salir del programa |

### Cómo Disparar
1. Asegúrate de que la bola blanca esté parada (panel muestra "PUEDE DISPARAR")
2. Haz click en la bola blanca y arrastra para apuntar
3. La longitud del arrastre determina la potencia del disparo
4. Suelta el click para disparar
