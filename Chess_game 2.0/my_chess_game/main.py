import pygame
import sys
import subprocess
import os

pygame.init()

# Window setup
WIDTH, HEIGHT = 1100, 750
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Chess Game Launcher")

# Colors
WHITE = (245, 247, 252)
BLACK = (18, 18, 28)
DARK_NAVY = (12, 28, 58)
MID_NAVY = (26, 58, 112)
AQUA = (92, 200, 255)
BUTTON_BG = (34, 48, 94)
BUTTON_HOVER = (76, 138, 232)
PANEL_BG = (20, 32, 62)
SHADOW = (0, 0, 0, 75)

# Fonts
title_font = pygame.font.SysFont("Segoe UI", 72, bold=True)
subtitle_font = pygame.font.SysFont("Segoe UI", 28)
button_font = pygame.font.SysFont("Segoe UI", 34, bold=True)
caption_font = pygame.font.SysFont("Segoe UI", 18)

# Buttons (text, rect)
buttons = {
    "Play vs AI": pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 - 70, 400, 80),
    "Play vs Human": pygame.Rect(WIDTH // 2 - 200, HEIGHT // 2 + 30, 400, 80)
}

def draw_gradient(surface, top_color, bottom_color):
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        pygame.draw.line(surface, (r, g, b), (0, y), (WIDTH, y))


def draw_menu():
    draw_gradient(screen, DARK_NAVY, MID_NAVY)

    # Translucent panel
    panel_rect = pygame.Rect(60, 60, WIDTH - 120, HEIGHT - 120)
    panel_surface = pygame.Surface((panel_rect.width, panel_rect.height), pygame.SRCALPHA)
    panel_surface.fill((25, 38, 72, 220))
    pygame.draw.rect(panel_surface, (255, 255, 255, 20), panel_surface.get_rect(), border_radius=30)
    screen.blit(panel_surface, panel_rect.topleft)

    # Title and subtitle
    title_surface = title_font.render("Chess Lounge", True, AQUA)
    title_shadow = title_font.render("Chess Lounge", True, BLACK)
    title_x = WIDTH // 2 - title_surface.get_width() // 2
    screen.blit(title_shadow, (title_x + 4, 120 + 4))
    screen.blit(title_surface, (title_x, 120))

    subtitle_surface = subtitle_font.render("Sleek play, sharp strategy", True, WHITE)
    screen.blit(subtitle_surface, (WIDTH // 2 - subtitle_surface.get_width() // 2, 220))

    # Buttons
    mouse_pos = pygame.mouse.get_pos()
    for text, rect in buttons.items():
        hover = rect.collidepoint(mouse_pos)
        color = BUTTON_HOVER if hover else BUTTON_BG

        shadow_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        shadow_surf.fill(SHADOW)
        screen.blit(shadow_surf, (rect.x + 6, rect.y + 6))

        pygame.draw.rect(screen, color, rect, border_radius=20)
        pygame.draw.rect(screen, AQUA if hover else WHITE, rect, width=2, border_radius=20)
        label = button_font.render(text, True, WHITE)
        screen.blit(label, (rect.centerx - label.get_width() // 2, rect.centery - label.get_height() // 2))

    # Info strip
    info_text = caption_font.render("Click a mode to start the game — enjoy the clean new interface!", True, (200, 210, 235))
    screen.blit(info_text, (WIDTH // 2 - info_text.get_width() // 2, HEIGHT - 70))

    pygame.display.flip()

def run_game(script_path):
    """Launch another Python script in the correct folder."""
    pygame.quit()
    abs_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), script_path)
    subprocess.run([sys.executable, abs_path])
    sys.exit()

def main():
    clock = pygame.time.Clock()
    running = True

    while running:
        draw_menu()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for text, rect in buttons.items():
                    if rect.collidepoint(event.pos):
                        if text == "Play vs AI":
                            run_game("ai/ai_bot.py")
                        elif text == "Play vs Human":
                            run_game("gui/pygame_gui.py")

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
