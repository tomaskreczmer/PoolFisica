#!/usr/bin/env python3
"""
Script optimizado para procesar videos de pool 4K@120fps en formato MOV
"""
import os
import sys
from video_tracker import RealPoolTracker
from video_analyzer import PoolVideoAnalyzer

def process_single_video(video_path, fps=120, show_preview=True, save_video=False, output_path=None):
    """Procesar un solo video 4K@120fps"""
    print(f"🎱 Procesando video 4K: {video_path}")
    print(f"📹 Configuración: 3840x2160 @ {fps}fps")
    
    if save_video:
        if output_path:
            print(f"💾 Video se guardará como: {output_path}")
        else:
            base_name = os.path.splitext(os.path.basename(video_path))[0]
            output_path = f"{base_name}_tracked.mov"  # Cambiar a MOV
            print(f"💾 Video se guardará como: {output_path}")
    
    # Crear tracker optimizado para 4K
    tracker = RealPoolTracker(video_path, fps=fps, ball_radius_px=25)
    
    # Procesar con calibración automática y opción de guardar video
    success = tracker.track_video(show_preview=show_preview, auto_calibrate=True, 
                                 save_video=save_video, output_video_path=output_path)
    
    if success:
        # Generar nombre de archivo único basado en el video
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        output_file = f"real_pool_4k_{base_name}.csv"
        
        # Exportar datos
        tracker.export_data(output_file)
        
        # Generar gráficos comparativos
        sim_file = 'ball_tracking_data.csv'
        if os.path.exists(sim_file):
            print(f"📊 Comparando con simulación: {sim_file}")
            tracker.generate_comparison_plots(sim_file)
        else:
            print("📈 Generando gráficos solo del video real")
            tracker.generate_comparison_plots()
    else:
        print("❌ Error en el tracking del video")

def process_video_folder(folder_path, fps=120, save_videos=False):
    """Procesar todos los videos 4K en una carpeta"""
    if not os.path.exists(folder_path):
        print(f"❌ Error: La carpeta {folder_path} no existe")
        return
    
    # Solo archivos MOV como especificaste
    videos = []
    for file in os.listdir(folder_path):
        if file.lower().endswith(('.mov', '.mp4', '.avi')):
            videos.append(os.path.join(folder_path, file))
    
    if not videos:
        print(f"❌ No se encontraron videos en {folder_path}")
        return
    
    print(f"🎬 Encontrados {len(videos)} videos para procesar")
    print(f"⚡ Configuración: 4K @ {fps}fps")
    if save_videos:
        print("💾 Guardando videos procesados en formato MOV")
    
    for i, video in enumerate(videos, 1):
        print(f"\n{'='*60}")
        print(f"📹 Procesando video {i}/{len(videos)}: {os.path.basename(video)}")
        print(f"{'='*60}")
        
        # Generar nombre de salida para batch en MOV
        if save_videos:
            base_name = os.path.splitext(os.path.basename(video))[0]
            output_path = os.path.join(folder_path, f"{base_name}_tracked.mov")  # Cambiar a MOV
        else:
            output_path = None
        
        process_single_video(video, fps, show_preview=False, 
                           save_video=save_videos, output_path=output_path)

def main():
    """Función principal con opciones de guardado de video en MOV"""
    if len(sys.argv) < 2:
        print("📖 USAGE para videos 4K@120fps:")
        print("  python process_video.py <video.mov> [opciones]")
        print("  python process_video.py <carpeta/> --batch [opciones]")
        print("\n📝 OPCIONES:")
        print("  --fps=120          Especificar FPS (default: 120)")
        print("  --save-video       Guardar video con tracking")
        print("  --output=file.mov  Nombre del video de salida (MOV)")
        print("  --batch            Procesar toda la carpeta")
        print("  --no-preview       Desactivar preview (útil para batch)")
        print("\n📝 EJEMPLOS:")
        print("  python process_video.py mi_video.mov")
        print("  python process_video.py mi_video.mov --save-video")
        print("  python process_video.py mi_video.mov --save-video --output=tracking_final.mov")
        print("  python process_video.py videos/ --batch --save-video --no-preview")
        print("\n🎯 CONTROLES DURANTE EL TRACKING:")
        print("  C - Calibración manual")
        print("  SPACE - Pausa/resume")
        print("  S - Activar guardado de video")
        print("  Q - Salir")
        return
    
    path = sys.argv[1]
    
    # Valores por defecto
    fps = 120
    batch_mode = False
    save_video = False
    output_path = None
    show_preview = True
    
    # Procesar argumentos
    for arg in sys.argv[2:]:
        if arg == '--batch':
            batch_mode = True
        elif arg == '--save-video':
            save_video = True
        elif arg == '--no-preview':
            show_preview = False
        elif arg.startswith('--fps='):
            fps = int(arg.split('=')[1])
        elif arg.startswith('--output='):
            output_path = arg.split('=', 1)[1]
            save_video = True
    
    # Verificar que el path existe
    if not os.path.exists(path):
        print(f"❌ Error: {path} no existe")
        return
    
    # Procesar según el tipo
    if os.path.isfile(path):
        print(f"🎱 Procesando archivo individual: {path}")
        process_single_video(path, fps, show_preview, save_video, output_path)
    elif os.path.isdir(path) and batch_mode:
        print(f"🎬 Procesando carpeta en modo batch: {path}")
        process_video_folder(path, fps, save_video)
    else:
        print("❌ Error: Especifica --batch para procesar carpetas")
        print("   Ejemplo: python process_video.py videos/ --batch")

if __name__ == "__main__":
    main()