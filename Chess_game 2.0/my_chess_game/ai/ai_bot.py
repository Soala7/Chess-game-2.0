import pygame
import chess
import random
import os
import sys
from typing import Optional, Dict, Tuple, List

# ---------- CONFIG ----------
WINDOW_W = 880   # board 640 + sidebar 240
BOARD_SIZE = 640
SQUARE = BOARD_SIZE // 8
SIDEBAR = WINDOW_W - BOARD_SIZE
WINDOW_H = BOARD_SIZE
FPS = 60

AI_DEPTH = 3   # default AI strength
DIFFICULTY_SETTINGS = {
    1: ("Easy", 1200),
    2: ("Medium", 1600),
    3: ("Hard", 2000),
    4: ("Very Hard", 2150),
    5: ("Expert", 2300)
}
DIFFICULTY_TO_DEPTH = {
    1: 2,
    2: 3,
    3: 4,
    4: 5,
    5: 6
}

# ---------- COLORS ----------
LIGHT = (240, 217, 181)
DARK = (181, 136, 99)
HIGHLIGHT = (255, 255, 0, 100)
LEGAL = (0, 200, 0, 90)
LAST = (255, 165, 0, 100)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
AQUA = (92, 200, 255)
SIDEBAR_BG = (245, 245, 245)
BUTTON = (70, 130, 180)
BUTTON_H = (100, 149, 237)

ASSETS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'assets'))


def try_load_sound(name: str, exts=('mp3', 'wav', 'ogg', 'flac')) -> Optional[pygame.mixer.Sound]:
    for ext in exts:
        path = os.path.join(ASSETS_DIR, f"{name}.{ext}")
        if os.path.exists(path):
            try:
                return pygame.mixer.Sound(path)
            except Exception:
                continue
    return None


class SoundEngine:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.sounds: Dict[str, Optional[pygame.mixer.Sound]] = {}
        if self.enabled:
            self.load_sounds()

    def load_sounds(self):
        sound_map = {
            'move': 'move-self',
            'capture': 'capture',
            'check': 'move-check',
            'promote': 'promote',
            'game_start': 'game-start',
            'game_end': 'game-end'
        }
        for key, base_name in sound_map.items():
            self.sounds[key] = try_load_sound(base_name)

    def play(self, key: str):
        if not self.enabled:
            return
        sound = self.sounds.get(key)
        if sound:
            try:
                sound.play()
            except Exception:
                pass

    def play_move(self, board: chess.Board, move: chess.Move):
        if board.is_capture(move):
            self.play('capture')
        elif board.gives_check(move):
            self.play('check')
        else:
            self.play('move')

    def play_promotion(self):
        self.play('promote')

    def play_start(self):
        self.play('game_start')

    def play_game_over(self):
        self.play('game_end')


try:
    pygame.mixer.pre_init(44100, -16, 2, 512)
except Exception:
    pass
pygame.init()
try:
    pygame.mixer.init()
    SOUND_ENGINE = SoundEngine(enabled=True)
except Exception:
    SOUND_ENGINE = SoundEngine(enabled=False)

screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
pygame.display.set_caption("Smart Fast Chess AI")
clock = pygame.time.Clock()

# Fonts
F_LARGE = pygame.font.Font(None, 36)
F_MED = pygame.font.Font(None, 26)
F_SMALL = pygame.font.Font(None, 20)
UNICODE_FONT = pygame.font.Font(None, SQUARE - 10)

# ---------- IMAGE LOADING ----------
PIECE_FILES = {
    'P': ('white', 'pawn'), 'N': ('white', 'knight'), 'B': ('white', 'bishop'), 'R': ('white', 'rook'),
    'Q': ('white', 'queen'), 'K': ('white', 'king'),
    'p': ('black', 'pawn'), 'n': ('black', 'knight'), 'b': ('black', 'bishop'), 'r': ('black', 'rook'),
    'q': ('black', 'queen'), 'k': ('black', 'king'),
}
PIECES_IMG: Dict[str, Optional[pygame.Surface]] = {}
USE_IMAGES = True

def try_load_image(patterns: List[str], exts=('png','jpg','jpeg','bmp','gif')) -> Optional[pygame.Surface]:
    for p in patterns:
        for ext in exts:
            path = os.path.join('Chess_game 2.0/assets', f"{p}.{ext}")
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert_alpha()
                    return pygame.transform.smoothscale(img, (SQUARE, SQUARE))
                except:
                    continue
    return None

for sym, (color, name) in PIECE_FILES.items():
    patterns = [
        f"{color}_{name}", f"{color} {name}", f"{color}{name}", f"{color}{name.capitalize()}",
        f"{color.capitalize()}_{name}", f"{color.capitalize()} {name}", f"{color}_{name.capitalize()}",
    ]
    img = try_load_image(patterns)
    if img is None:
        USE_IMAGES = False
        break
    else:
        PIECES_IMG[sym] = img

UNICODE = {'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
           'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'}

# ---------- EVALUATION ----------
PIECE_VALUE = {
    chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
    chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 20000
}

PAWN_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]
KNIGHT_TABLE = [
-50,-40,-30,-30,-30,-30,-40,-50,
-40,-20,  0,  0,  0,  0,-20,-40,
-30,  0, 10, 15, 15, 10,  0,-30,
-30,  5, 15, 20, 20, 15,  5,-30,
-30,  0, 15, 20, 20, 15,  0,-30,
-30,  5, 10, 15, 15, 10,  5,-30,
-40,-20,  0,  5,  5,  0,-20,-40,
-50,-40,-30,-30,-30,-30,-40,-50
]
BISHOP_TABLE = [
-20,-10,-10,-10,-10,-10,-10,-20,
-10,  0,  0,  0,  0,  0,  0,-10,
-10,  0,  5, 10, 10,  5,  0,-10,
-10,  5,  5, 10, 10,  5,  5,-10,
-10,  0, 10, 10, 10, 10,  0,-10,
-10, 10, 10, 10, 10, 10, 10,-10,
-10,  5,  0,  0,  0,  0,  5,-10,
-20,-10,-10,-10,-10,-10,-10,-20
]
ROOK_TABLE = [
  0,  0,  0,  0,  0,  0,  0,  0,
  5, 10, 10, 10, 10, 10, 10,  5,
 -5,  0,  0,  0,  0,  0,  0, -5,
 -5,  0,  0,  0,  0,  0,  0, -5,
 -5,  0,  0,  0,  0,  0,  0, -5,
 -5,  0,  0,  0,  0,  0,  0, -5,
 -5,  0,  0,  0,  0,  0,  0, -5,
  0,  0,  0,  5,  5,  0,  0,  0
]
QUEEN_TABLE = [
-20,-10,-10, -5, -5,-10,-10,-20,
-10,  0,  0,  0,  0,  0,  0,-10,
-10,  0,  5,  5,  5,  5,  0,-10,
 -5,  0,  5,  5,  5,  5,  0, -5,
  0,  0,  5,  5,  5,  5,  0, -5,
-10,  5,  5,  5,  5,  5,  0,-10,
-10,  0,  5,  0,  0,  0,  0,-10,
-20,-10,-10, -5, -5,-10,-10,-20
]
KING_TABLE = [
-30,-40,-40,-50,-50,-40,-40,-30,
-30,-40,-40,-50,-50,-40,-40,-30,
-30,-40,-40,-50,-50,-40,-40,-30,
-30,-40,-40,-50,-50,-40,-40,-30,
-20,-30,-30,-40,-40,-30,-30,-20,
-10,-20,-20,-20,-20,-20,-20,-10,
 20, 20,  0,  0,  0,  0, 20, 20,
 20, 30, 10,  0,  0, 10, 30, 20
]
PIECE_SQUARE_TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
    chess.KING: KING_TABLE
}
TT = {}

def evaluate_board(board: chess.Board) -> int:
    if board.is_checkmate():
        return -999999 if board.turn == chess.WHITE else 999999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    score = 0
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece:
            val = PIECE_VALUE[piece.piece_type]
            table = PIECE_SQUARE_TABLES.get(piece.piece_type, [])
            if table:
                table_sq = sq if piece.color == chess.WHITE else chess.square_mirror(sq)
                val += table[table_sq]
            score += val if piece.color == chess.WHITE else -val
    mobility = len(list(board.legal_moves))
    score += mobility * (8 if board.turn == chess.WHITE else -8)
    return score

# ---------- AI ----------
def order_moves(board: chess.Board, moves: List[chess.Move]) -> List[chess.Move]:
    scored = []
    for m in moves:
        score = 0
        if board.is_capture(m):
            captured = board.piece_at(m.to_square)
            mover = board.piece_at(m.from_square)
            if captured:
                score += 10 * PIECE_VALUE[captured.piece_type] - PIECE_VALUE[mover.piece_type]
        if m.promotion:
            score += 950
        if board.gives_check(m):
            score += 70
        score += random.random() * 0.01
        scored.append((score, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored]

def quiescence(board: chess.Board, alpha: int, beta: int, color: int) -> int:
    stand_pat = color * evaluate_board(board)
    if stand_pat >= beta:
        return beta
    if alpha < stand_pat:
        alpha = stand_pat
    for m in order_moves(board, [m for m in board.legal_moves if board.is_capture(m) or m.promotion]):
        board.push(m)
        score = -quiescence(board, -beta, -alpha, -color)
        board.pop()
        if score >= beta:
            return beta
        if score > alpha:
            alpha = score
    return alpha


def negamax(board: chess.Board, depth: int, alpha: int, beta: int, color: int) -> int:
    key = (board.board_fen(), depth, board.turn)
    if key in TT:
        return TT[key]
    if depth == 0 or board.is_game_over():
        val = quiescence(board, alpha, beta, color) if depth == 0 else color * evaluate_board(board)
        TT[key] = val
        return val
    maxv = -9999999
    for m in order_moves(board, list(board.legal_moves))[:60]:
        board.push(m)
        val = -negamax(board, depth - 1, -beta, -alpha, -color)
        board.pop()
        if val > maxv:
            maxv = val
        alpha = max(alpha, val)
        if alpha >= beta:
            break
    TT[key] = maxv
    return maxv


def ai_best_move(board: chess.Board, depth=AI_DEPTH) -> Optional[chess.Move]:
    best, best_score = None, -9999999
    root_color = 1 if board.turn == chess.WHITE else -1
    for m in order_moves(board, list(board.legal_moves))[:120]:
        board.push(m)
        score = -negamax(board, depth - 1, -10000000, 10000000, -root_color)
        board.pop()
        if score > best_score:
            best_score, best = score, m
    return best


def square_to_screen(square: int, flip=False) -> Tuple[int, int]:
    col = chess.square_file(square)
    row = 7 - chess.square_rank(square)
    if flip:
        col, row = 7 - col, 7 - row
    return col * SQUARE, row * SQUARE


def mouse_to_square(pos: Tuple[int, int], flip=False) -> Optional[int]:
    x, y = pos
    if x >= BOARD_SIZE:
        return None
    col, row = x // SQUARE, y // SQUARE
    if flip:
        col, row = 7 - col, 7 - row
    return chess.square(col, 7 - row)

# ---------- Dialogs ----------
def choose_color_dialog() -> Tuple[chess.Color, int]:
    title = F_LARGE.render("Choose Your Match", True, WHITE)
    subtitle = F_MED.render("Pick your side and AI strength", True, (220, 220, 230))
    white_rect = pygame.Rect(100, 240, 220, 120)
    black_rect = pygame.Rect(340, 240, 220, 120)
    start_rect = pygame.Rect(630, 530, 180, 60)
    difficulties = [("Easy", 1200), ("Medium", 1600), ("Hard", 2000)]
    diff_rects = [pygame.Rect(100 + i * 190, 420, 170, 60) for i in range(len(difficulties))]
    selected_color = None
    selected_diff = 2

    while True:
        mx, my = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if white_rect.collidepoint(mx, my):
                    selected_color = chess.WHITE
                if black_rect.collidepoint(mx, my):
                    selected_color = chess.BLACK
                for idx, rect in enumerate(diff_rects):
                    if rect.collidepoint(mx, my):
                        selected_diff = idx + 1
                if selected_color is not None and start_rect.collidepoint(mx, my):
                    SOUND_ENGINE.play_start()
                    return selected_color, selected_diff

        # Gradient background
        for y in range(WINDOW_H):
            intensity = 35 + int(70 * (y / WINDOW_H))
            pygame.draw.line(screen, (10, 20, intensity), (0, y), (WINDOW_W, y))

        # Floating panel
        panel = pygame.Surface((WINDOW_W - 80, WINDOW_H - 80), pygame.SRCALPHA)
        panel.fill((30, 40, 70, 220))
        pygame.draw.rect(panel, (255, 255, 255, 15), panel.get_rect(), border_radius=30)
        screen.blit(panel, (40, 40))

        screen.blit(title, (WINDOW_W // 2 - title.get_width() // 2, 90))
        screen.blit(subtitle, (WINDOW_W // 2 - subtitle.get_width() // 2, 150))

        # Color cards
        for rect, label, color_value in [
                (white_rect, "Play as White", (240, 240, 240)),
                (black_rect, "Play as Black", (40, 40, 40))]:
            selected = (selected_color == chess.WHITE and label.endswith("White")) or \
                       (selected_color == chess.BLACK and label.endswith("Black"))
            border_color = AQUA if selected else (220, 220, 230)
            pygame.draw.rect(screen, color_value, rect, border_radius=22)
            pygame.draw.rect(screen, border_color, rect, width=3, border_radius=22)
            icon = F_LARGE.render("♔" if label.endswith("White") else "♚", True, BLACK if label.endswith("White") else WHITE)
            screen.blit(icon, (rect.x + 20, rect.y + 20))
            text = F_MED.render(label, True, BLACK if label.endswith("White") else WHITE)
            screen.blit(text, (rect.x + 20, rect.y + 80))

        # Difficulty selection
        diff_label = F_MED.render("AI Difficulty", True, (220, 220, 230))
        screen.blit(diff_label, (100, 370))
        for idx, ((name, elo), rect) in enumerate(zip(difficulties, diff_rects)):
            selected = (selected_diff == idx + 1)
            pygame.draw.rect(screen, BUTTON_H if selected else BUTTON, rect, border_radius=18)
            pygame.draw.rect(screen, AQUA if selected else WHITE, rect, width=2, border_radius=18)
            text = F_MED.render(name, True, WHITE)
            elo_text = F_SMALL.render(f"≈ {elo} ELO", True, (220, 220, 230))
            screen.blit(text, (rect.centerx - text.get_width() // 2, rect.y + 14))
            screen.blit(elo_text, (rect.centerx - elo_text.get_width() // 2, rect.y + 38))

        # Start button
        can_start = selected_color is not None
        pygame.draw.rect(screen, AQUA if can_start else (80, 120, 180), start_rect, border_radius=18)
        pygame.draw.rect(screen, WHITE, start_rect, width=2, border_radius=18)
        start_text = F_MED.render("Start Match", True, WHITE)
        screen.blit(start_text, (start_rect.centerx - start_text.get_width() // 2, start_rect.centery - start_text.get_height() // 2))

        # Selected summary
        if selected_color is not None:
            diff_name, diff_elo = DIFFICULTY_SETTINGS.get(selected_diff, (difficulties[selected_diff-1][0], difficulties[selected_diff-1][1]))
            summary = F_MED.render(
                f"Selected: {'White' if selected_color == chess.WHITE else 'Black'} — {diff_name} ({diff_elo} ELO)",
                True, WHITE)
            screen.blit(summary, (100, 620))

        pygame.display.flip()
        clock.tick(60)

# ---------- Draw Functions ----------assets
def draw_board(selected: Optional[int], legal_moves: List[chess.Move], last_move: Optional[chess.Move], flip=False):
    pygame.draw.rect(screen, (100, 100, 100), (2, 2, BOARD_SIZE+4, BOARD_SIZE+4))
    for r in range(8):
        for c in range(8):
            x, y = c*SQUARE, r*SQUARE
            color = LIGHT if (r+c) % 2 == 0 else DARK
            pygame.draw.rect(screen, color, (x, y, SQUARE, SQUARE))
    if last_move:
        for sq in [last_move.from_square, last_move.to_square]:
            sx, sy = square_to_screen(sq, flip)
            surf = pygame.Surface((SQUARE, SQUARE), pygame.SRCALPHA)
            surf.fill(LAST)
            screen.blit(surf, (sx, sy))
    if selected is not None:
        sx, sy = square_to_screen(selected, flip)
        surf = pygame.Surface((SQUARE, SQUARE), pygame.SRCALPHA)
        surf.fill(HIGHLIGHT)
        screen.blit(surf, (sx, sy))
    for m in legal_moves:
        sx, sy = square_to_screen(m.to_square, flip)
        surf = pygame.Surface((SQUARE, SQUARE), pygame.SRCALPHA)
        surf.fill(LEGAL)
        screen.blit(surf, (sx, sy))
        pygame.draw.circle(screen, (0, 120, 0), (sx + SQUARE//2, sy + SQUARE//2), SQUARE//8)

def draw_pieces(board: chess.Board, flip=False):
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if not piece: continue
        x, y = square_to_screen(sq, flip)
        sym = piece.symbol()
        if USE_IMAGES:
            screen.blit(PIECES_IMG[sym], (x, y))
        else:
            txt = UNICODE_FONT.render(UNICODE[sym], True, (0, 0, 0))
            rect = txt.get_rect(center=(x + SQUARE//2, y + SQUARE//2))
            screen.blit(txt, rect)

def draw_sidebar(board: chess.Board, ai_level: int):
    pygame.draw.rect(screen, SIDEBAR_BG, (BOARD_SIZE, 0, SIDEBAR, WINDOW_H))
    pygame.draw.line(screen, (180, 180, 180), (BOARD_SIZE, 0), (BOARD_SIZE, WINDOW_H), 3)
    y = 30
    screen.blit(F_LARGE.render("♟ Smart Chess AI ♞", True, (50, 50, 50)), (BOARD_SIZE+10, y))
    y += 50
    pygame.draw.line(screen, (200, 200, 200), (BOARD_SIZE+10, y), (BOARD_SIZE+SIDEBAR-10, y), 1)
    y += 20
    t = "White to move" if board.turn == chess.WHITE else "Black to move"
    screen.blit(F_MED.render(t, True, (0, 0, 0)), (BOARD_SIZE+10, y)); y += 30
    diff_name, elo = DIFFICULTY_SETTINGS.get(ai_level, ("Medium", 1600))
    screen.blit(F_MED.render(f"AI Strength: {diff_name}", True, (0, 0, 0)), (BOARD_SIZE+10, y)); y += 26
    screen.blit(F_MED.render(f"Estimated ELO: {elo}", True, (0, 0, 0)), (BOARD_SIZE+10, y)); y += 30
    pygame.draw.line(screen, (200, 200, 200), (BOARD_SIZE+10, y), (BOARD_SIZE+SIDEBAR-10, y), 1); y += 20
    controls = ["Controls:", "• Click piece → Select", "• Click square → Move", "• R: Reset", "• Q: Quit", "• 1–5: AI depth"]
    for c in controls:
        screen.blit(F_SMALL.render(c, True, (40, 40, 40)), (BOARD_SIZE+10, y)); y += 22

# ---------- Promotion Choice UI ----------
def draw_promotion_choices(color: chess.Color, flip: bool) -> List[Tuple[pygame.Rect, int]]:
    """Draws promotion choices and returns list of (rect, piece_type)"""
    choices = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
    rects = []
    base_x = BOARD_SIZE//2 - 2*SQUARE
    base_y = BOARD_SIZE//2 - SQUARE//2
    for i, pt in enumerate(choices):
        x = base_x + i * SQUARE
        y = base_y
        rect = pygame.Rect(x, y, SQUARE, SQUARE)
        rects.append((rect, pt))
        pygame.draw.rect(screen, LIGHT if (i % 2 == 0) else DARK, rect)
        sym = chess.Piece(pt, color).symbol()
        if USE_IMAGES:
            screen.blit(PIECES_IMG[sym], (x, y))
        else:
            txt = UNICODE_FONT.render(UNICODE[sym], True, BLACK)
            rect_txt = txt.get_rect(center=rect.center)
            screen.blit(txt, rect_txt)
    return rects

# ---------- Game Init ----------
player_color, selected_diff = choose_color_dialog()
AI_DEPTH = DIFFICULTY_TO_DEPTH.get(selected_diff, AI_DEPTH)
ai_color = not player_color
board = chess.Board()
selected_sq, legal_moves, last_mv = None, [], None
ai_timer = 0
flip_board = (player_color == chess.BLACK)

if ai_color == chess.WHITE:
    m = ai_best_move(board, depth=AI_DEPTH)
    if m:
        SOUND_ENGINE.play_move(board, m)
        board.push(m)
        last_mv = m

promotion_mode = False
promotion_move = None
promotion_rects = []
game_over_played = False

# ---------- Main Loop ----------
running = True
while running:
    clock.tick(FPS)
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            running = False
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_q:
                running = False
            elif ev.key == pygame.K_r:
                board = chess.Board()
                selected_sq, legal_moves, last_mv = None, [], None
                TT.clear()
                promotion_mode = False
                promotion_move = None
                promotion_rects = []
                game_over_played = False
                if ai_color == chess.WHITE:
                    m = ai_best_move(board, depth=AI_DEPTH)
                    if m:
                        SOUND_ENGINE.play_move(board, m)
                        board.push(m)
                        last_mv = m
            elif ev.key in (pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5):
                if ev.unicode.isdigit():
                    selected_diff = int(ev.unicode)
                    AI_DEPTH = DIFFICULTY_TO_DEPTH.get(selected_diff, AI_DEPTH)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if promotion_mode:
                # Check if player clicked on a promotion piece
                pos = ev.pos
                chosen_piece = None
                for rect, pt in promotion_rects:
                    if rect.collidepoint(pos):
                        chosen_piece = pt
                        break
                if chosen_piece is not None and promotion_move is not None:
                    # Make promotion move with chosen piece
                    move = chess.Move(promotion_move.from_square, promotion_move.to_square, promotion=chosen_piece)
                    if move in board.legal_moves:
                        board.push(move)
                        last_mv = move
                        SOUND_ENGINE.play_promotion()
                    promotion_mode = False
                    promotion_move = None
                    promotion_rects = []
                    selected_sq, legal_moves = None, []
                    ai_timer = pygame.time.get_ticks() + 150
                continue

            if board.is_game_over():
                continue
            if board.turn != player_color:
                continue
            sq = mouse_to_square(ev.pos, flip_board)
            if sq is None:
                continue
            piece = board.piece_at(sq)

            if selected_sq is None:
                if piece and piece.color == player_color:
                    selected_sq = sq
                    legal_moves = [m for m in board.legal_moves if m.from_square == selected_sq]
                else:
                    selected_sq, legal_moves = None, []
            else:
                attempted = chess.Move(selected_sq, sq)
                moving_piece = board.piece_at(selected_sq)
                if moving_piece and moving_piece.piece_type == chess.PAWN:
                    to_rank = chess.square_rank(sq)
                    # Check if pawn promotion is possible (moving to last rank)
                    if (moving_piece.color == chess.WHITE and to_rank == 7) or (moving_piece.color == chess.BLACK and to_rank == 0):
                        # Enter promotion selection mode
                        promotion_mode = True
                        promotion_move = chess.Move(selected_sq, sq)
                        promotion_rects = draw_promotion_choices(moving_piece.color, flip_board)
                        continue
                if attempted in board.legal_moves:
                    SOUND_ENGINE.play_move(board, attempted)
                    board.push(attempted)
                    last_mv = attempted
                    selected_sq, legal_moves = None, []
                    if len(TT) > 100000:
                        TT.clear()
                    ai_timer = pygame.time.get_ticks() + 150
                else:
                    if piece and piece.color == player_color:
                        selected_sq = sq
                        legal_moves = [m for m in board.legal_moves if m.from_square == selected_sq]
                    else:
                        selected_sq, legal_moves = None, []

    if not promotion_mode and board.turn == ai_color and not board.is_game_over():
        now = pygame.time.get_ticks()
        if ai_timer and now >= ai_timer:
            ai_timer = 0
            m = ai_best_move(board, depth=AI_DEPTH)
            if m:
                    SOUND_ENGINE.play_move(board, m)
                    board.push(m)
                    last_mv = m

    # Draw everything
    draw_board(selected_sq, legal_moves, last_mv, flip_board)
    draw_pieces(board, flip_board)
    draw_sidebar(board, selected_diff)
    if promotion_mode:
        promotion_rects = draw_promotion_choices(board.turn, flip_board)
    pygame.display.flip()

pygame.quit()
sys.exit()
