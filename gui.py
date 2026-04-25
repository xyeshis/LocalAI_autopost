import pygame
import threading
import queue
import time
import textwrap
import random
from main import send_to_telegram, save_post_to_file, load_memory, save_memory
from core import generate_it_post
from tools import search_internet
from config import MODEL_NAME, POST_INTERVAL, SEARCH_QUERIES

CLR_BLACK = (5, 5, 8)
CLR_OBSIDIAN = (12, 12, 20)
CLR_VIOLET_GLOW = (100, 0, 200)
CLR_ACCENT = (160, 40, 255)
CLR_TEXT = (140, 140, 160)
CLR_WHITE = (220, 220, 230)

pygame.init()
WIDTH, HEIGHT = 1100, 750
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"OBSIDIAN CORE // {MODEL_NAME}")
clock = pygame.time.Clock()

try:
    font_main = pygame.font.SysFont("Segoe UI", 15)
    font_bold = pygame.font.SysFont("Segoe UI", 20, bold=True)
    font_log = pygame.font.SysFont("Consolas", 13)
except:
    font_main = pygame.font.Font(None, 20)
    font_bold = pygame.font.Font(None, 28)
    font_log = pygame.font.Font(None, 16)

msg_queue = queue.Queue()

class ObsidianInterface:
    def __init__(self):
        self.logs = ["SYSTEM: STANDBY", "UPLINK: DISCONNECTED"]
        self.current_post = "Waiting for packet generation..."
        self.status = "IDLE"
        self.running_logic = False
        self.btn_rect = pygame.Rect(450, 28, 200, 40)
        self.progress = 0
        self.start_time = 0

    def add_log(self, text):
        t = time.strftime("%H:%M:%S")
        msg_queue.put(("LOG", f"[{t}] {text.upper()}"))

    def set_status(self, status):
        msg_queue.put(("STATUS", status.upper()))

    def set_post(self, text):
        msg_queue.put(("POST", text))

    def agent_thread(self):
        self.running_logic = True
        while self.running_logic:
            try:
                self.set_status("RESEARCH")
                self.add_log("Scanning external data nodes...")
                results = search_internet(random.choice(SEARCH_QUERIES))

                if results:
                    self.add_log(f"Found {len(results)} packets.")
                    self.set_status("GENERATE")
                    self.add_log("Neural core processing (Draft + Critic)...")
                    
                    memory = load_memory()
                    post = generate_it_post(results, memory)
                    
                    if post and "Ошибка Ollama" not in post:
                        self.set_post(post)
                        save_post_to_file(post)
                        self.set_status("UPLOADING")
                        self.add_log("Bypassing firewalls...")
                        if send_to_telegram(post):
                            save_memory(post[:100].replace('\n', ' '))
                            self.add_log("Success: Uplink completed. Memory updated.")
                        else:
                            self.add_log("Error: Uplink timeout.")
                    else:
                        self.add_log("Error: Neural core failed.")
                
                self.set_status("SLEEPING")
                self.start_time = time.time()
                for _ in range(POST_INTERVAL):
                    if not self.running_logic: break
                    self.progress = (time.time() - self.start_time) / POST_INTERVAL
                    time.sleep(1)
                
            except Exception as e:
                self.add_log(f"⚠ SYSTEM_FAIL: {str(e)[:40]}")
                time.sleep(10)

    def draw_obsidian_panel(self, x, y, w, h, title, color):
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(screen, CLR_OBSIDIAN, rect, border_radius=30)
        pygame.draw.rect(screen, color, rect, 1, border_radius=30)
        lbl = font_main.render(title, True, color)
        screen.blit(lbl, (x + 25, y - 22))

    def draw(self):
        screen.fill(CLR_BLACK)
        header_rect = pygame.Rect(20, 20, WIDTH-40, 60)
        pygame.draw.rect(screen, CLR_OBSIDIAN, header_rect, border_radius=30)
        pygame.draw.rect(screen, CLR_VIOLET_GLOW, header_rect, 1, border_radius=30)
        title_surf = font_bold.render(f"CORE // {MODEL_NAME}", True, CLR_WHITE)
        screen.blit(title_surf, (50, 38))

        if self.status == "SLEEPING":
            prog_bg = pygame.Rect(WIDTH-250, 45, 200, 10)
            pygame.draw.rect(screen, CLR_BLACK, prog_bg, border_radius=5)
            pygame.draw.rect(screen, CLR_VIOLET_GLOW, (WIDTH-250, 45, 200*self.progress, 10), border_radius=5)

        mouse = pygame.mouse.get_pos()
        btn_hover = self.btn_rect.collidepoint(mouse)
        btn_color = CLR_ACCENT if btn_hover else CLR_VIOLET_GLOW
        pygame.draw.rect(screen, btn_color, self.btn_rect, 1, border_radius=20)
        btn_txt = "TERMINATE" if self.running_logic else "RUN_CORE"
        btn_surf = font_main.render(btn_txt, True, btn_color)
        screen.blit(btn_surf, (self.btn_rect.x + 55, self.btn_rect.y + 11))

        self.draw_obsidian_panel(20, 120, 430, 600, "DATA_FLOW", CLR_VIOLET_GLOW)
        for i, log in enumerate(self.logs[-30:]):
            color = CLR_ACCENT if "SUCCESS" in log else CLR_TEXT
            log_line = font_log.render(log, True, color)
            screen.blit(log_line, (45, 145 + i * 19))

        self.draw_obsidian_panel(470, 120, 610, 600, "BUFFER_OUTPUT", CLR_ACCENT)
        y_off = 145
        for line in self.current_post.split('\n'):
            wrapped = textwrap.wrap(line, width=70)
            for w_line in wrapped:
                if y_off > 690: break
                p_text = font_main.render(w_line, True, CLR_WHITE)
                screen.blit(p_text, (500, y_off))
                y_off += 20

    def handle_click(self, pos):
        if self.btn_rect.collidepoint(pos):
            if not self.running_logic:
                self.add_log("Initializing uplink...")
                threading.Thread(target=self.agent_thread, daemon=True).start()
            else:
                self.running_logic = False
                self.set_status("IDLE")
                self.add_log("Process terminated.")

gui = ObsidianInterface()
run = True
while run:
    try:
        while not msg_queue.empty():
            t, d = msg_queue.get_nowait()
            if t == "LOG": gui.logs.append(d)
            elif t == "STATUS": gui.status = d
            elif t == "POST": gui.current_post = d
    except queue.Empty: pass

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            gui.running_logic = False
            run = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            gui.handle_click(event.pos)

    gui.draw()
    pygame.display.flip()
    clock.tick(60)

pygame.quit()