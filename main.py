import math, pygame
from config import *
from physics import TablePhys, px_to_m

pygame.init()
screen=pygame.display.set_mode((WIDTH,HEIGHT))
pygame.display.set_caption("Simulador de Pool - Física Mejorada + Análisis Científico")
clock=pygame.time.Clock(); font=pygame.font.Font(None,20)

phys=TablePhys()
show_vectors=False;  paused=False
shooting=False; mouse_pos=(0,0)


def draw_table(screen):
    table_rect=pygame.Rect(50,50,WIDTH-SIDE_PANEL_PX,HEIGHT-100)
    pygame.draw.rect(screen,GREEN,table_rect)
    pygame.draw.rect(screen,BROWN,(45,45,WIDTH-(SIDE_PANEL_PX-10),HEIGHT-90),12)
    cy=HEIGHT//2
    pygame.draw.line(screen,WHITE,(50,cy),(WIDTH-SIDE_PANEL_PX,cy),2)
    pygame.draw.circle(screen,WHITE,(200,cy),40,2)
    pygame.draw.line(screen,WHITE,(150,50),(150,HEIGHT-50),2)
    for (px,py) in phys.pockets_px:
        pygame.draw.circle(screen,(20,20,20),(px+2,py+2),POCKET_RADIUS_PX)
        pygame.draw.circle(screen,BLACK,(px,py),POCKET_RADIUS_PX)

def draw_balls(screen, show_vectors=False):
    for b in phys.balls:
        if b.in_pocket: continue
        x,y=b.pos_px
        pygame.draw.circle(screen,(50,50,50),(x+3,y+3),BALL_RADIUS_PX)
        pygame.draw.circle(screen,b.color,(x,y),BALL_RADIUS_PX)
        pygame.draw.circle(screen,BLACK,(x,y),BALL_RADIUS_PX,2)
        if b.id>0:
            f=pygame.font.Font(None,16)
            col=WHITE if sum(b.color)<400 else BLACK
            t=f.render(str(b.id),True,col)
            screen.blit(t,t.get_rect(center=(x,y)))
        if show_vectors and b.speed_ms > STOP_THRESHOLD_MS:
            vx,vy=b.vel_ms; 
            scale_factor = 80
            ex=x+int(vx*scale_factor); ey=y+int(vy*scale_factor)
            pygame.draw.line(screen,RED,(x,y),(ex,ey),3)
            pygame.draw.circle(screen,RED,(ex,ey),4)

def draw_aiming_line(screen, start_pos, current_pos):
    """Dibujar línea de puntería durante el disparo"""
    if shooting and phys.cue and not phys.cue.in_pocket:
        cue_x, cue_y = phys.cue.pos_px
        
        # Calcular distancia para potencia
        dx = start_pos[0] - current_pos[0]
        dy = start_pos[1] - current_pos[1]
        distance = math.hypot(dx, dy)
        
        # Limitar longitud visual
        max_length = 150
        if distance > max_length:
            ratio = max_length / distance
            end_x = cue_x + int(dx * ratio)
            end_y = cue_y + int(dy * ratio)
        else:
            end_x = cue_x + int(dx)
            end_y = cue_y + int(dy)
        
        # Línea de puntería
        pygame.draw.line(screen, YELLOW, (cue_x, cue_y), (end_x, end_y), 4)
        
        # Indicador de potencia
        power = min(distance / 30.0, 8.0)
        power_text = font.render(f"Potencia: {power:.1f}", True, YELLOW)
        screen.blit(power_text, (cue_x + 20, cue_y - 30))

def draw_panel(screen,font):
    panel_x=WIDTH-320; panel_y=5  # Panel más ancho para nueva información
    # Fondo con gradiente simulado y bordes redondeados
    pygame.draw.rect(screen,(220,235,255),(panel_x-10,panel_y,320,HEIGHT-10))
    pygame.draw.rect(screen,(180,200,240),(panel_x-8,panel_y+2,316,HEIGHT-14))
    pygame.draw.rect(screen,(0,0,0),(panel_x-10,panel_y,320,HEIGHT-10),3)
    
    # Calcular estadísticas físicas
    mx=my=E=alive=moving=total_momentum=0
    max_speed=min_speed=avg_speed=0
    speeds = []
    
    for b in phys.balls:
        if b.in_pocket: continue
        vx,vy=b.vel_ms; v2=vx*vx+vy*vy; speed=math.sqrt(v2)
        alive+=1; E+=0.5*BALL_MASS*v2
        mx+=BALL_MASS*vx; my+=BALL_MASS*vy
        speeds.append(speed)
        if v2>STOP_THRESHOLD_MS**2: moving+=1
    
    total_momentum = math.sqrt(mx*mx + my*my)
    if speeds:
        max_speed = max(speeds)
        min_speed = min(speeds)
        avg_speed = sum(speeds) / len(speeds)
    
    # Estado de la bola blanca
    cue=phys.cue; cspd=0.0 if cue is None or cue.in_pocket else cue.speed_ms
    
    # Verificar mejor el estado de la bola blanca
    can_shoot = False
    cue_vx = cue_vy = 0
    if cue and not cue.in_pocket:
        cue_vx, cue_vy = cue.body.velocity
        total_velocity = abs(cue_vx) + abs(cue_vy)
        speed_threshold = STOP_THRESHOLD_MS * 10
        
        speed_check = cspd < speed_threshold
        velocity_check = total_velocity < px_to_m(speed_threshold)
        individual_check = abs(cue_vx) < px_to_m(speed_threshold/2) and abs(cue_vy) < px_to_m(speed_threshold/2)
        
        can_shoot = speed_check and velocity_check and individual_check
    
    state = "PUEDE DISPARAR" if can_shoot else ("EN MOVIMIENTO" if cspd >= STOP_THRESHOLD_MS else "CASI DETENIDA")
    
    # Verificar conservación de momento y energía
    energy_per_ball = E / alive if alive > 0 else 0
    
    # Calcular eficiencia energética
    theoretical_max_energy = alive * 0.5 * BALL_MASS * (px_to_m(800))**2
    energy_efficiency = (E / theoretical_max_energy * 100) if theoretical_max_energy > 0 else 0
    
    # Estadísticas de tracking
    tracking_points = len(phys.tracking_data)
    
    # Fuentes de diferentes tamaños para mejor jerarquía visual
    title_font = pygame.font.Font(None, 20)
    section_font = pygame.font.Font(None, 16)
    data_font = pygame.font.Font(None, 14)
    
    y = 15
    
    # Título principal con icono
    title = title_font.render("🎱 SIMULADOR CIENTÍFICO", True, (0, 50, 100))
    screen.blit(title, (panel_x, y))
    y += 30
    
    # Línea separadora elegante
    pygame.draw.line(screen, (100, 100, 100), (panel_x, y-5), (panel_x + 300, y-5), 2)
    y += 5
    
    # Secciones organizadas
    sections = [
        ("📊 TRACKING & ANÁLISIS:", [
            f"Puntos registrados: {tracking_points}",
            f"Exportado: {'Sí' if tracking_points > 0 else 'No'}",
            f"Análisis disponible: [G]",
            f"Export manual: [E]"
        ], (0, 100, 200)),
        
        ("⚽ MODELO FÍSICO:", [
            f"Masa: {BALL_MASS:.2f} kg",
            f"Radio: {px_to_m(BALL_RADIUS_PX):.3f} m", 
            f"Elasticidad: {ELASTICITY}",
            f"Tipo: Sin deslizamiento"
        ], (0, 80, 150)),
        
        ("📈 ESTADO DEL SISTEMA:", [
            f"Bolas activas: {alive}/16",
            f"En movimiento: {moving}",
            f"Bola blanca: {state}",
            f"Eficiencia: {energy_efficiency:.1f}%"
        ], (150, 0, 150)),
        
        
        ("🎯 BOLA BLANCA:", [
            f"Velocidad: {cspd:.4f} m/s",
            f"Comp. X: {cue_vx:.4f} m/s",
            f"Comp. Y: {cue_vy:.4f} m/s",
            f"E. cinética: {0.5*BALL_MASS*cspd*cspd:.4f} J"
        ], (200, 100, 0)),
        
        ("⚙️ SIMULACIÓN:", [
            f"FPS: {FPS}",
            f"Δt: {1.0/FPS:.4f} s", 
            f"Threshold: {STOP_THRESHOLD_MS:.3f} m/s",
            f"Escala: {PIXELS_PER_METER:.1f} px/m"
        ], (80, 80, 80))
    ]
    
    for section_title, items, section_color in sections:
        # Título de sección con color distintivo
        section_text = section_font.render(section_title, True, section_color)
        screen.blit(section_text, (panel_x, y))
        y += 22
        
        # Items de la sección con mejor espaciado
        for item in items:
            # Color dinámico según el contenido
            color = (60, 60, 60)  # Color por defecto
            if "PUEDE DISPARAR" in item:
                color = (0, 150, 0)  # Verde brillante
            elif "EN MOVIMIENTO" in item:
                color = (200, 0, 0)  # Rojo brillante
            elif any(keyword in item for keyword in ["Velocidad:", "Energía:", "Momento"]):
                color = (120, 0, 180)  # Púrpura para valores físicos importantes
            
            item_text = data_font.render(f"  • {item}", True, color)
            screen.blit(item_text, (panel_x + 5, y))
            y += 17
        
        y += 10  # Espacio entre secciones
        
        # Línea separadora sutil entre secciones
        if section_title != "⚙️ SIMULACIÓN:":
            pygame.draw.line(screen, (180, 180, 180), (panel_x + 5, y-5), (panel_x + 295, y-5), 1)
    
    # Sección de controles al final con estilo especial
    y += 5
    controls_title = section_font.render("🎮 CONTROLES:", True, (150, 100, 0))
    screen.blit(controls_title, (panel_x, y))
    y += 20
    
    # Controles en dos columnas para mejor uso del espacio
    controls = [
        ("R", "Reiniciar"), ("P", "Pausa"), ("S", "Parar"), 
        ("V", "Vectores"), ("G", "Gráficos"), ("E", "Exportar")
    ]
    
    for i, (key, desc) in enumerate(controls):
        if i % 2 == 0:
            x_pos = panel_x + 5
        else:
            x_pos = panel_x + 160
        
        if i % 2 == 0 and i > 0:
            y += 17
        
        # Tecla resaltada + descripción
        key_text = data_font.render(f"[{key}]", True, (0, 100, 200))
        desc_text = data_font.render(f" {desc}", True, (80, 80, 80))
        screen.blit(key_text, (x_pos, y))
        screen.blit(desc_text, (x_pos + 25, y))

def shoot_from_drag(down,up):
    """Disparo mejorado con mejor feedback"""
    dx,dy=down[0]-up[0], down[1]-up[1]
    d=math.hypot(dx,dy)
    if d<=0: 
        return False
    
    power=min(d/30.0,8.0)
    angle=math.atan2(dy,dx)
    
    # Verificar que se pueda disparar
    return phys.shoot(power,angle)

running=True
while running:
    current_mouse_pos = pygame.mouse.get_pos()
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and not paused:
            # Verificar que la bola blanca esté disponible para disparar con detección mejorada
            if phys.cue and not phys.cue.in_pocket:
                cue_speed = phys.cue.speed_ms
                vx, vy = phys.cue.body.velocity
                total_velocity = abs(vx) + abs(vy)
                
                # Verificaciones múltiples más estrictas
                speed_threshold = STOP_THRESHOLD_MS * 10  # Threshold mucho más alto
                speed_check = cue_speed < speed_threshold
                velocity_check = total_velocity < px_to_m(speed_threshold)
                individual_check = abs(vx) < px_to_m(speed_threshold/2) and abs(vy) < px_to_m(speed_threshold/2)
                
                if speed_check and velocity_check and individual_check:
                    shooting=True; mouse_pos=current_mouse_pos
        elif e.type==pygame.MOUSEBUTTONUP and e.button==1 and shooting:
            shooting=False
            success = shoot_from_drag(mouse_pos, current_mouse_pos)
            if not success:
                print("No se pudo disparar - la bola blanca está en movimiento")
        elif e.type==pygame.KEYDOWN:
            if e.key==pygame.K_r: phys=TablePhys()
            elif e.key==pygame.K_v: show_vectors=not show_vectors
            elif e.key==pygame.K_p: paused=not paused
            elif e.key==pygame.K_s:  # Parar todas las bolas
                for ball in phys.balls:
                    if not ball.in_pocket:
                        ball.body.velocity = (0, 0)
                        ball.body.angular_velocity = 0
            elif e.key==pygame.K_g:  # NUEVO: Generar gráficos
                print("Generando gráficos de análisis físico...")
                phys.generate_physics_plots()
            elif e.key==pygame.K_e:  # NUEVO: Exportar datos
                success = phys.export_tracking_data()
                if success:
                    print("Datos exportados exitosamente")
                else:
                    print("No hay datos para exportar")
                    
    if not paused: phys.step(1.0/FPS)
    screen.fill((40,40,40))
    draw_table(screen); draw_balls(screen,show_vectors); draw_panel(screen,font)
    
    # Línea de puntería
    if shooting:
        draw_aiming_line(screen, mouse_pos, current_mouse_pos)
    if paused: screen.blit(font.render("PAUSADO",True,RED),(WIDTH//2-60,HEIGHT-50))
    pygame.display.flip(); clock.tick(FPS)
pygame.quit()