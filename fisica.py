# -*- coding: utf-8 -*-
import pygame
import math
import csv
import time

# ========================= Inicialización =========================
pygame.init()

# ========================= Constantes de UI =========================
WIDTH, HEIGHT = 1200, 700
FPS = 60
BALL_RADIUS_PX = 12
POCKET_RADIUS_PX = 30

# Mesa y escala (mantengo misma UI)
TABLE_LENGTH_M = 2.84                # largo mesa en metros aprox
PIXELS_PER_METER = (WIDTH - 300) / TABLE_LENGTH_M
METER_PER_PIXEL = 1.0 / PIXELS_PER_METER

# ========================= Física sin deslizamiento =========================
BALL_MASS = 0.17       # kg
RESTITUTION = 1.0      # elástico puro
ROLLING_FRICTION = 0.0 # 0 = sin frenado; si querés leve frenado poné 0.01
G = 9.81               # m/s^2
STOP_THRESHOLD = 0.01  # m/s

# ========================= Colores =========================
WHITE=(255,255,255); BLACK=(0,0,0); GREEN=(34,139,34); RED=(220,20,60)
YELLOW=(255,215,0); BLUE=(30,144,255); BROWN=(139,69,19); ORANGE=(255,165,0)
PURPLE=(128,0,128); DARK_GREEN=(0,100,0); GRAY=(128,128,128); LIGHT_BLUE=(173,216,230)
DARK_RED=(139,0,0)

# ========================= Utils =========================
def m_to_px(m): return m * PIXELS_PER_METER
def px_to_m(px): return px * METER_PER_PIXEL
def dot(ax,ay,bx,by): return ax*bx + ay*by
def norm(ax,ay): return math.hypot(ax,ay)

# ========================= Logger y gráficos =========================
class DataLogger:
    def __init__(self):
        self.data=[]; self.start=time.time()
    def log_frame(self, table):
        t=time.time()-self.start
        self.data.append({
            'time':t,
            'total_energy':table.total_kinetic_energy,
            'momentum_x':table.total_momentum_x,
            'momentum_y':table.total_momentum_y,
            'cue_ball_speed':table.cue_ball.speed_ms,
            'cue_ball_x_px':table.cue_ball.x,
            'cue_ball_y_px':table.cue_ball.y,
            'balls_moving':sum(1 for b in table.balls if b.speed_ms>STOP_THRESHOLD and not b.in_pocket)
        })
    def export_csv(self, filename="physics_data.csv"):
        if not self.data: return False
        keys=self.data[0].keys()
        with open(filename,'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(self.data)
        return True

class Graph:
    def __init__(self,x,y,w,h,title):
        self.x=x; self.y=y; self.width=w; self.height=h; self.title=title
        self.data_points=[]; self.max_points=200
    def add_point(self,val):
        self.data_points.append(val)
        if len(self.data_points)>self.max_points: self.data_points.pop(0)
    def draw(self,screen,font):
        pygame.draw.rect(screen,WHITE,(self.x,self.y,self.width,self.height))
        pygame.draw.rect(screen,BLACK,(self.x,self.y,self.width,self.height),2)
        screen.blit(font.render(self.title,True,BLACK),(self.x+5,self.y+5))
        if len(self.data_points)>1:
            mx=max(self.data_points) if max(self.data_points)>0 else 1
            mn=min(self.data_points); rg=(mx-mn) if mx!=mn else 1
            for i in range(1,len(self.data_points)):
                x1=self.x+(i-1)*self.width/self.max_points
                y1=self.y+self.height-25-((self.data_points[i-1]-mn)/rg*(self.height-35))
                x2=self.x+i*self.width/self.max_points
                y2=self.y+self.height-25-((self.data_points[i]-mn)/rg*(self.height-35))
                pygame.draw.line(screen,BLUE,(x1,y1),(x2,y2),2)
            sfont=pygame.font.Font(None,14)
            screen.blit(sfont.render(f"Actual: {self.data_points[-1]:.3f}",True,BLACK),(self.x+5,self.y+self.height-20))

# ========================= Bola (rodadura pura) =========================
class Ball:
    def __init__(self,x_px,y_px,color,ball_id=0):
        self.x=x_px; self.y=y_px
        self.vx_ms=0.0; self.vy_ms=0.0          # m/s
        self.mass=BALL_MASS
        self.radius_px=BALL_RADIUS_PX
        self.radius_m=self.radius_px*METER_PER_PIXEL
        self.color=color; self.id=ball_id
        self.in_pocket=False
        # magnitudes
        self.speed_ms=0.0; self.kinetic_energy=0.0
        self.momentum_x=0.0; self.momentum_y=0.0; self.angle=0.0
        # rotación (rodadura pura: v = ω r)
        self.omega=0.0       # rad/s
        self.theta=0.0       # ángulo visual
        # traza
        self.trail=[]; self.max_trail_length=40

    def advance(self, dt):
        # MRU rectilíneo: x+=v*dt (en metros -> a píxeles)
        self.x += m_to_px(self.vx_ms*dt)
        self.y += m_to_px(self.vy_ms*dt)

    def apply_rolling_friction(self, dt):
        if ROLLING_FRICTION<=0: return
        v = self.speed_ms
        if v<=0: return
        decel = ROLLING_FRICTION * G             # m/s^2
        new_v = max(0.0, v - decel*dt)
        if new_v==0:
            self.vx_ms=self.vy_ms=0.0
        else:
            s = new_v / v
            self.vx_ms *= s; self.vy_ms *= s

    def update(self, dt):
        if self.in_pocket: return

        # posición
        self.advance(dt)

        # velocidad y magnitudes
        self.speed_ms = math.hypot(self.vx_ms,self.vy_ms)
        if self.speed_ms < STOP_THRESHOLD:
            self.vx_ms = self.vy_ms = 0.0
            self.speed_ms = 0.0

        # rodadura pura: ω = v / r
        self.omega = (self.speed_ms / self.radius_m) if self.radius_m>0 else 0.0
        self.theta += self.omega * dt

        # trail
        if self.speed_ms>0.1:
            if len(self.trail)>=self.max_trail_length: self.trail.pop(0)
            self.trail.append((int(self.x),int(self.y)))

        # energía y momento
        I = (2.0/5.0)*self.mass*(self.radius_m**2)        # esfera maciza
        self.kinetic_energy = 0.5*self.mass*self.speed_ms**2 + 0.5*I*self.omega**2
        self.momentum_x = self.mass*self.vx_ms
        self.momentum_y = self.mass*self.vy_ms
        if self.speed_ms>1e-6: self.angle=math.degrees(math.atan2(self.vy_ms,self.vx_ms))

        # choque con bandas
        self.handle_wall_collisions()

        # frenado por rodadura (opcional)
        self.apply_rolling_friction(dt)

    def handle_wall_collisions(self):
        left  = 50 + self.radius_px
        right = WIDTH - 250 - self.radius_px
        top   = 50 + self.radius_px
        bot   = HEIGHT - 50 - self.radius_px

        hit=False
        if self.x <= left:
            self.x = left; self.vx_ms *= -RESTITUTION; hit=True
        elif self.x >= right:
            self.x = right; self.vx_ms *= -RESTITUTION; hit=True

        if self.y <= top:
            self.y = top; self.vy_ms *= -RESTITUTION; hit=True
        elif self.y >= bot:
            self.y = bot; self.vy_ms *= -RESTITUTION; hit=True

        if hit:
            # mantener rodadura pura después del rebote
            self.speed_ms = math.hypot(self.vx_ms,self.vy_ms)
            self.omega = (self.speed_ms / self.radius_m) if self.radius_m>0 else 0.0

    def draw(self,screen,show_trail=False,show_vectors=False):
        if show_trail and len(self.trail)>1:
            for i in range(1,len(self.trail)):
                alpha=(i/len(self.trail))*0.7
                col=(int(self.color[0]*alpha),int(self.color[1]*alpha),int(self.color[2]*alpha))
                thick=max(1,int(3*alpha))
                pygame.draw.line(screen,col,self.trail[i-1],self.trail[i],thick)

        # sombra
        pygame.draw.circle(screen,(50,50,50),(int(self.x+3),int(self.y+3)),self.radius_px,0)
        # bola
        pygame.draw.circle(screen,self.color,(int(self.x),int(self.y)),self.radius_px)
        pygame.draw.circle(screen,BLACK,(int(self.x),int(self.y)),self.radius_px,2)
        # highlight
        hl=tuple(min(255,c+60) for c in self.color)
        pygame.draw.circle(screen,hl,(int(self.x-self.radius_px//3),int(self.y-self.radius_px//3)),max(2,self.radius_px//4))
        # número
        if self.id>0:
            font=pygame.font.Font(None,16)
            text_color = WHITE if sum(self.color)<400 else BLACK
            t=font.render(str(self.id),True,text_color)
            screen.blit(t, t.get_rect(center=(int(self.x),int(self.y))))
        # vector velocidad
        if show_vectors and self.speed_ms>0.1:
            scale=50
            ex=self.x + self.vx_ms*scale
            ey=self.y + self.vy_ms*scale
            pygame.draw.line(screen,RED,(int(self.x),int(self.y)),(int(ex),int(ey)),3)

# ========================= Mesa =========================
class PoolTable:
    def __init__(self):
        self.balls=[]; self.cue_ball=None
        self.setup_balls()

        # Troneras (detección geométrica; sin succión)
        self.pockets=[(50,50),(WIDTH//2-125,45),(WIDTH-250,50),
                      (50,HEIGHT-50),(WIDTH//2-125,HEIGHT-45),(WIDTH-250,HEIGHT-50)]

        # observables
        self.total_kinetic_energy=0.0; self.total_momentum_x=0.0; self.total_momentum_y=0.0
        self.collision_count=0; self.initial_energy=0.0; self.energy_lost=0.0
        self.simulation_time=0.0; self.dt=1.0/FPS

    def setup_balls(self):
        # blanca
        self.cue_ball=Ball(200, HEIGHT//2, WHITE, 0); self.balls.append(self.cue_ball)
        # triángulo
        colors=[YELLOW,BLUE,RED,PURPLE,ORANGE,GREEN,BROWN,BLACK,
                YELLOW,BLUE,RED,PURPLE,ORANGE,GREEN,BROWN]
        rack_x = WIDTH - 350; rack_y = HEIGHT//2
        spacing = BALL_RADIUS_PX*2 + 1
        ball_id=1
        for row in range(5):
            for col in range(row+1):
                x = rack_x + row * spacing * math.cos(math.pi/6)
                y = rack_y + (col - row/2) * spacing
                if ball_id<=15:
                    color=colors[ball_id-1]
                    self.balls.append(Ball(x,y,color,ball_id))
                    ball_id+=1

    # --- choques bola-bola: central elástico ---
    def check_collisions(self):
        n=len(self.balls)
        for i in range(n):
            for j in range(i+1,n):
                a,b=self.balls[i],self.balls[j]
                if a.in_pocket or b.in_pocket: continue
                dx=b.x-a.x; dy=b.y-a.y
                dist = math.hypot(dx,dy)
                if dist<=2*BALL_RADIUS_PX and dist>0:
                    self.resolve_elastic_collision(a,b,dx,dy,dist)
                    self.collision_count+=1

    def resolve_elastic_collision(self,a,b,dx,dy,dist_px):
        # Línea de centros
        nx=dx/max(dist_px,1e-9); ny=dy/max(dist_px,1e-9)
        tx=-ny; ty=nx
        # separar superposición
        overlap = 2*BALL_RADIUS_PX - dist_px
        if overlap>0:
            sep=overlap/2.0
            a.x -= nx*sep; a.y -= ny*sep
            b.x += nx*sep; b.y += ny*sep

        # velocidades en m/s
        v1n = a.vx_ms*nx + a.vy_ms*ny
        v1t = a.vx_ms*tx + a.vy_ms*ty
        v2n = b.vx_ms*nx + b.vy_ms*ny
        v2t = b.vx_ms*tx + b.vy_ms*ty

        m1=a.mass; m2=b.mass
        # choque elástico 1D sobre la normal; tangencial invariante
        v1n_p = ((m1-m2)*v1n + 2*m2*v2n)/(m1+m2)
        v2n_p = ((m2-m1)*v2n + 2*m1*v1n)/(m1+m2)

        a.vx_ms = v1n_p*nx + v1t*tx
        a.vy_ms = v1n_p*ny + v1t*ty
        b.vx_ms = v2n_p*nx + v2t*tx
        b.vy_ms = v2n_p*ny + v2t*ty

        # mantener rodadura pura después del choque
        a.speed_ms = math.hypot(a.vx_ms,a.vy_ms); b.speed_ms = math.hypot(b.vx_ms,b.vy_ms)
        a.omega = (a.speed_ms/a.radius_m) if a.radius_m>0 else 0.0
        b.omega = (b.speed_ms/b.radius_m) if b.radius_m>0 else 0.0

    # --- troneras geométricas ---
    def check_pockets(self):
        for ball in self.balls:
            if ball.in_pocket: continue
            for (px,py) in self.pockets:
                if math.hypot(ball.x-px, ball.y-py) < POCKET_RADIUS_PX - ball.radius_px/2:
                    ball.in_pocket=True
                    ball.vx_ms=ball.vy_ms=0.0
                    ball.omega=0.0
                    break

    def calculate_physics(self):
        self.total_kinetic_energy=0.0
        self.total_momentum_x=0.0; self.total_momentum_y=0.0
        for b in self.balls:
            if not b.in_pocket:
                self.total_kinetic_energy += b.kinetic_energy
                self.total_momentum_x += b.momentum_x
                self.total_momentum_y += b.momentum_y
        # Sin disipación salvo redondeo y ROLLING_FRICTION si >0
        # energy_lost se deja 0 en este modelo ideal
        self.energy_lost = 0.0

    def shoot_cue_ball(self, power_ms, angle):
        # Solo si está quieta
        if not self.cue_ball.in_pocket and self.cue_ball.speed_ms<STOP_THRESHOLD:
            self.cue_ball.vx_ms = power_ms*math.cos(angle)
            self.cue_ball.vy_ms = power_ms*math.sin(angle)
            # rodadura pura coherente
            v = math.hypot(self.cue_ball.vx_ms,self.cue_ball.vy_ms)
            self.cue_ball.omega = (v/self.cue_ball.radius_m) if self.cue_ball.radius_m>0 else 0.0
            self.initial_energy = self.cue_ball.kinetic_energy

    def update(self):
        self.simulation_time += self.dt
        for b in self.balls: b.update(self.dt)
        self.check_collisions()
        self.check_pockets()
        self.calculate_physics()

    def draw(self,screen,show_trail=False,show_vectors=False):
        table_rect=pygame.Rect(50,50,WIDTH-300,HEIGHT-100)
        pygame.draw.rect(screen,GREEN,table_rect)
        pygame.draw.rect(screen,BROWN,(45,45,WIDTH-290,HEIGHT-90),12)

        cy=HEIGHT//2
        pygame.draw.line(screen,WHITE,(50,cy),(WIDTH-250,cy),2)
        pygame.draw.circle(screen,WHITE,(200,cy),40,2)
        pygame.draw.line(screen,WHITE,(150,50),(150,HEIGHT-50),2)

        for (px,py) in self.pockets:
            pygame.draw.circle(screen,(20,20,20),(px+2,py+2),POCKET_RADIUS_PX)
            pygame.draw.circle(screen,BLACK,(px,py),POCKET_RADIUS_PX)
            pygame.draw.circle(screen,(40,40,40),(px,py),POCKET_RADIUS_PX-3,3)

        for b in self.balls:
            if b.in_pocket: b.draw(screen,show_trail,show_vectors)
        for b in self.balls:
            if not b.in_pocket: b.draw(screen,show_trail,show_vectors)

# ========================= Panel y ayuda =========================
def draw_physics_panel(screen, table, font, energy_graph, show_advanced=True):
    panel_x=WIDTH-240; panel_y=10
    pygame.draw.rect(screen,LIGHT_BLUE,(panel_x-10,panel_y,240,HEIGHT-20))
    pygame.draw.rect(screen,BLACK,(panel_x-10,panel_y,240,HEIGHT-20),2)

    y=10
    screen.blit(font.render("FÍSICA (Rodadura pura + choques elásticos)",True,DARK_RED),(panel_x,panel_y+y)); y+=35

    cue=table.cue_ball
    state = "EN MOVIMIENTO" if cue.speed_ms>=STOP_THRESHOLD else "DETENIDA"
    state_color = GREEN if state=="EN MOVIMIENTO" else GRAY

    lines=[
        "ENERGÍA DEL SISTEMA:",
        f"Cinética: {table.total_kinetic_energy:.3f} J",
        f"Pérdida: {table.energy_lost:.3f} J",
        "",
        "MOMENTO TOTAL:",
        f"X: {table.total_momentum_x:.3f} kg·m/s",
        f"Y: {table.total_momentum_y:.3f} kg·m/s",
        f"Total: {math.hypot(table.total_momentum_x,table.total_momentum_y):.3f}",
        "",
        "BOLA BLANCA:",
        f"Estado: {state}",
        f"Velocidad: {cue.speed_ms:.3f} m/s",
        f"Ángulo: {cue.angle:.1f}°",
        f"Posición: ({cue.x:.0f}, {cue.y:.0f})",
        f"ω: {cue.omega:.1f} rad/s",
        "",
        f"COLISIONES: {table.collision_count}",
        f"Tiempo: {table.simulation_time:.1f} s",
        f"Pelotas activas: {sum(1 for b in table.balls if not b.in_pocket)}/16",
        f"En movimiento: {sum(1 for b in table.balls if b.speed_ms>STOP_THRESHOLD and not b.in_pocket)}",
    ]

    sfont=pygame.font.Font(None,16)
    for t in lines:
        if t in ("ENERGÍA DEL SISTEMA:","MOMENTO TOTAL:","BOLA BLANCA:"):
            color=DARK_RED
        elif t.startswith("Estado:"):
            color=state_color
        else:
            color=BLACK
        if t:
            screen.blit(sfont.render(t,True,color),(panel_x,panel_y+y))
        y+=18
        if y>HEIGHT-150: break

    if show_advanced and y<HEIGHT-120:
        energy_graph.add_point(table.total_kinetic_energy)
        energy_graph.x=panel_x; energy_graph.y=panel_y+y+10
        energy_graph.width=220; energy_graph.height=80
        energy_graph.draw(screen,sfont)

# ========================= Main (misma UI y controles) =========================
def main():
    screen=pygame.display.set_mode((WIDTH,HEIGHT))
    pygame.display.set_caption("Simulador de Pool - Rodadura pura + Choques Centrales")
    clock=pygame.time.Clock(); font=pygame.font.Font(None,20)

    table=PoolTable(); logger=DataLogger(); energy_graph=Graph(0,0,220,80,"Energía vs Tiempo")

    shooting=False; mouse_pos=(0,0); max_shot_power=8.0
    show_trails=False; show_vectors=False; show_advanced=True; show_help=True; paused=False

    help_texts=[
        "CONTROLES:",
        "Click+Arrastra: Tirar bola blanca",
        "R: Reiniciar  |  P: Pausar/Reanudar",
        "T: Trayectorias  |  V: Vectores",
        "A: Panel análisis  |  S: Exportar CSV",
        "Física: Rodadura pura (v=ωr) + choques elásticos; sin deslizamiento ni succión",
    ]

    running=True
    while running:
        for e in pygame.event.get():
            if e.type==pygame.QUIT: running=False
            elif e.type==pygame.MOUSEBUTTONDOWN:
                if e.button==1 and not table.cue_ball.in_pocket and not paused:
                    if table.cue_ball.speed_ms<STOP_THRESHOLD:
                        shooting=True; mouse_pos=pygame.mouse.get_pos()
            elif e.type==pygame.MOUSEBUTTONUP:
                if e.button==1 and shooting:
                    shooting=False
                    dx = table.cue_ball.x - mouse_pos[0]
                    dy = table.cue_ball.y - mouse_pos[1]
                    d = math.hypot(dx,dy)
                    if d>0:
                        power_ms = min(d/30.0, max_shot_power)
                        angle = math.atan2(dy,dx)
                        table.shoot_cue_ball(power_ms, angle)
            elif e.type==pygame.KEYDOWN:
                if e.key==pygame.K_r:
                    table=PoolTable(); logger=DataLogger(); energy_graph=Graph(0,0,220,80,"Energía vs Tiempo")
                elif e.key==pygame.K_t: show_trails=not show_trails
                elif e.key==pygame.K_v: show_vectors=not show_vectors
                elif e.key==pygame.K_a: show_advanced=not show_advanced
                elif e.key==pygame.K_h: show_help=not show_help
                elif e.key==pygame.K_p: paused=not paused
                elif e.key==pygame.K_s:
                    if logger.export_csv(): print("Datos exportados a physics_data.csv")
                elif e.key==pygame.K_SPACE:
                    if table.cue_ball.speed_ms<STOP_THRESHOLD:
                        table.shoot_cue_ball(3.0, math.radians(45))

        if not paused:
            table.update(); logger.log_frame(table)

        # dibujo
        screen.fill((40,40,40))
        table.draw(screen,show_trails,show_vectors)

        if shooting and not table.cue_ball.in_pocket:
            cur=pygame.mouse.get_pos()
            pygame.draw.line(screen,RED,(table.cue_ball.x,table.cue_ball.y),cur,3)
            dx=table.cue_ball.x-cur[0]; dy=table.cue_ball.y-cur[1]
            d=math.hypot(dx,dy); power_ms=min(d/30.0, max_shot_power)
            pct=power_ms/max_shot_power; color=(int(255*pct), int(255*(1-pct)), 0)
            bar_w,bar_h=100,10; bar_x=cur[0]+20; bar_y=cur[1]-30
            pygame.draw.rect(screen,WHITE,(bar_x,bar_y,bar_w,bar_h))
            pygame.draw.rect(screen,color,(bar_x,bar_y,int(bar_w*pct),bar_h))
            pygame.draw.rect(screen,BLACK,(bar_x,bar_y,bar_w,bar_h),2)
            screen.blit(font.render(f"Potencia: {power_ms:.2f} m/s",True,color),(bar_x,bar_y-25))

        draw_physics_panel(screen,table,font,energy_graph,show_advanced)

        if show_help:
            hfont=pygame.font.Font(None,16)
            for i,t in enumerate(help_texts):
                col=DARK_RED if (t.startswith("CONTROLES") or t.startswith("Física")) else WHITE
                screen.blit(hfont.render(t,True,col),(10,10+i*18))

        if paused:
            screen.blit(font.render("PAUSADO - P para continuar",True,RED),(WIDTH//2-120,HEIGHT-50))

        fps_text=pygame.font.Font(None,16).render(f"FPS: {int(clock.get_fps())}",True,WHITE)
        screen.blit(fps_text,(10,HEIGHT-30))

        pocketed=sum(1 for b in table.balls if b.in_pocket)
        if pocketed>0:
            screen.blit(font.render(f"Pelotas en troneras: {pocketed}",True,YELLOW),(10,HEIGHT-60))

        pygame.display.flip()
        clock.tick(FPS)

    logger.export_csv("final_physics_data.csv")
    pygame.quit()

if __name__=="__main__":
    main()
