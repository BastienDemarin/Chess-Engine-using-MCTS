import pygame
import sys
from .chess_env import Gamestate, square_to_index, index_to_square, is_in_check

# Initialisation de Pygame
pygame.init()

# Constantes
WINDOW_SIZE = 800
BOARD_SIZE = 640
BOARD_OFFSET = (WINDOW_SIZE - BOARD_SIZE) // 2
SQUARE_SIZE = BOARD_SIZE // 8

# Couleurs
COLOR_LIGHT = (240, 217, 181)
COLOR_DARK = (181, 136, 99)
COLOR_HIGHLIGHT = (186, 202, 68, 150)
COLOR_SELECTED = (246, 246, 105, 200)
COLOR_CHECK = (255, 100, 100, 150)
COLOR_BG = (49, 46, 43)
COLOR_TEXT = (255, 255, 255)

# Chemin vers les images des pièces
PIECES_PATH = "assets/pieces"  # Dossier contenant les images

class ChessBoard:
    """Interface graphique pour afficher un jeu d'échecs."""
    
    def __init__(self, game_controller):
        """
        Initialise l'interface graphique.
        
        Args:
            game_controller: Objet qui gère la logique du jeu et doit avoir les méthodes:
                - handle_square_click(square) -> bool
                - get_game_state() -> Gamestate
                - get_selected_square() -> int | None
                - get_valid_moves() -> list
                - is_game_over() -> bool
                - get_winner() -> str | None
                - get_info_text() -> str
        """
        self.controller = game_controller
        self.screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
        pygame.display.set_caption("Chess Game")
        
        # Charger les images des pièces
        self.piece_images = self.load_piece_images()
        
        # Créer les fonts
        self.info_font = pygame.font.Font(None, 32)
        self.small_font = pygame.font.Font(None, 24)
        
        # Charger les surfaces pour l'alpha blending
        self.highlight_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.selected_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        self.check_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        
        pygame.draw.rect(self.highlight_surface, COLOR_HIGHLIGHT, (0, 0, SQUARE_SIZE, SQUARE_SIZE))
        pygame.draw.rect(self.selected_surface, COLOR_SELECTED, (0, 0, SQUARE_SIZE, SQUARE_SIZE))
        pygame.draw.rect(self.check_surface, COLOR_CHECK, (0, 0, SQUARE_SIZE, SQUARE_SIZE))

    def load_piece_images(self):
        """Charge les images des pièces depuis le dossier."""
        pieces = {}
        piece_types = ['pawn', 'knight', 'bishop', 'rook', 'queen', 'king']
        colors = ['white', 'black']
        
        for color in colors:
            pieces[color] = {}
            for piece_type in piece_types:
                # Format attendu : pieces/white_pawn.png, pieces/black_king.png, etc.
                filename = f"{PIECES_PATH}/{color}_{piece_type}.png"
                try:
                    image = pygame.image.load(filename)
                    # Redimensionner l'image pour qu'elle tienne dans une case
                    image = pygame.transform.smoothscale(image, (SQUARE_SIZE - 10, SQUARE_SIZE - 10))
                    pieces[color][piece_type] = image
                except pygame.error as e:
                    print(f"Erreur lors du chargement de {filename}: {e}")
                    # Créer une surface de remplacement avec du texte
                    surface = pygame.Surface((SQUARE_SIZE - 10, SQUARE_SIZE - 10), pygame.SRCALPHA)
                    font = pygame.font.Font(None, 40)
                    text = font.render(piece_type[0].upper(), True, (255, 0, 0))
                    text_rect = text.get_rect(center=(surface.get_width()//2, surface.get_height()//2))
                    surface.blit(text, text_rect)
                    pieces[color][piece_type] = surface
        
        return pieces

    def get_square_from_mouse(self, pos):
        """Convertit une position de souris en coordonnées d'échiquier."""
        x, y = pos
        x -= BOARD_OFFSET
        y -= BOARD_OFFSET
        
        if x < 0 or x >= BOARD_SIZE or y < 0 or y >= BOARD_SIZE:
            return None
        
        file = x // SQUARE_SIZE
        rank = 7 - (y // SQUARE_SIZE)
        return rank * 8 + file

    def get_piece_at_square(self, square):
        """Retourne le type et la couleur de la pièce à une case donnée."""
        game = self.controller.get_game_state()
        if not game:
            return None, None

        pos = game.pos
        bit = 1 << square

        pieces = [
            ('white', 'pawn', pos.white_pawns),
            ('white', 'knight', pos.white_knights),
            ('white', 'bishop', pos.white_bishops),
            ('white', 'rook', pos.white_rooks),
            ('white', 'queen', pos.white_queens),
            ('white', 'king', pos.white_king),
            ('black', 'pawn', pos.black_pawns),
            ('black', 'knight', pos.black_knights),
            ('black', 'bishop', pos.black_bishops),
            ('black', 'rook', pos.black_rooks),
            ('black', 'queen', pos.black_queens),
            ('black', 'king', pos.black_king),
        ]

        for color, piece_type, bitboard in pieces:
            if (bitboard & bit) != 0:
                return color, piece_type
        return None, None


    def draw_board(self):
        """Dessine l'échiquier."""
        self.screen.fill(COLOR_BG)
        
        for rank in range(8):
            for file in range(8):
                color = COLOR_DARK if (rank + file) % 2 == 0 else COLOR_LIGHT
                x = BOARD_OFFSET + file * SQUARE_SIZE
                y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                pygame.draw.rect(self.screen, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))
        
        # Dessiner les coordonnées
        for i in range(8):
            # Files (a-h)
            file_label = self.small_font.render(chr(ord('a') + i), True, COLOR_TEXT)
            x = BOARD_OFFSET + i * SQUARE_SIZE + SQUARE_SIZE // 2 - file_label.get_width() // 2
            self.screen.blit(file_label, (x, BOARD_OFFSET + BOARD_SIZE + 5))
            
            # Ranks (1-8)
            rank_label = self.small_font.render(str(i + 1), True, COLOR_TEXT)
            y = BOARD_OFFSET + (7 - i) * SQUARE_SIZE + SQUARE_SIZE // 2 - rank_label.get_height() // 2
            self.screen.blit(rank_label, (BOARD_OFFSET - 25, y))

    def draw_highlights(self):
        """Dessine les cases surlignées (sélection et coups valides)."""
        game = self.controller.get_game_state()
        if not game:
            return

        # Surligner le roi en échec
        king_bb = game.pos.white_king if game.white_to_play else game.pos.black_king
        if king_bb:
            # bit_scan for least-significant bit
            king_sq = (king_bb & -king_bb).bit_length() - 1
            if king_sq >= 0:
                rank, file = king_sq // 8, king_sq % 8
                x = BOARD_OFFSET + file * SQUARE_SIZE
                y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                if is_in_check(game.pos, game.white_to_play):
                    self.screen.blit(self.check_surface, (x, y))

        # Surligner la case sélectionnée
        selected_square = self.controller.get_selected_square()
        if selected_square is not None:
            rank, file = selected_square // 8, selected_square % 8
            x = BOARD_OFFSET + file * SQUARE_SIZE
            y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
            self.screen.blit(self.selected_surface, (x, y))

        # Surligner les coups valides — gérer différents formats robustement
        valid_moves = self.controller.get_valid_moves() or []

        # Nothing to do if empty
        if not valid_moves:
            return

        # Détecter la structure d'un élément
        sample = valid_moves[0]
        # cas attendu 1 : (piece_type, from_sq, to_sq, promotion)
        # cas 2 : (from_sq, to_sq, promotion) ou (from_sq, to_sq)
        # cas 3 : (to_sq, _, _) comme dans ton UI actuel (ancien code) — on gère tout
        try:
            if isinstance(sample, tuple) and len(sample) == 4:
                # (piece_type, from_sq, to_sq, prom)
                for _, _, to_sq, _ in valid_moves:
                    rank, file = to_sq // 8, to_sq % 8
                    x = BOARD_OFFSET + file * SQUARE_SIZE
                    y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                    self.screen.blit(self.highlight_surface, (x, y))
            elif isinstance(sample, tuple) and len(sample) == 3:
                # (from_sq, to_sq, prom) or (to_sq, something, something)
                # decide which by inspecting types (int expected for squares)
                if isinstance(sample[0], int) and isinstance(sample[1], int):
                    for from_sq, to_sq, _ in valid_moves:
                        rank, file = to_sq // 8, to_sq % 8
                        x = BOARD_OFFSET + file * SQUARE_SIZE
                        y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                        self.screen.blit(self.highlight_surface, (x, y))
                else:
                    # fallback: treat first element as to_sq
                    for to_sq, _, _ in valid_moves:
                        rank, file = to_sq // 8, to_sq % 8
                        x = BOARD_OFFSET + file * SQUARE_SIZE
                        y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                        self.screen.blit(self.highlight_surface, (x, y))
            elif isinstance(sample, tuple) and len(sample) == 2:
                # (from_sq, to_sq)
                for from_sq, to_sq in valid_moves:
                    rank, file = to_sq // 8, to_sq % 8
                    x = BOARD_OFFSET + file * SQUARE_SIZE
                    y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                    self.screen.blit(self.highlight_surface, (x, y))
            elif isinstance(sample, int):
                # la liste contient directement des destinations (to_sq)
                for to_sq in valid_moves:
                    rank, file = to_sq // 8, to_sq % 8
                    x = BOARD_OFFSET + file * SQUARE_SIZE
                    y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                    self.screen.blit(self.highlight_surface, (x, y))
            else:
                # fallback conservateur : essayer d'indexer l'élément
                for mv in valid_moves:
                    try:
                        to_sq = mv[2] if len(mv) > 2 else mv[0]
                        rank, file = to_sq // 8, to_sq % 8
                        x = BOARD_OFFSET + file * SQUARE_SIZE
                        y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE
                        self.screen.blit(self.highlight_surface, (x, y))
                    except Exception:
                        continue
        except Exception as e:
            # En debug, affiche ce qui ne va pas
            print("Erreur draw_highlights valid_moves format:", e, "sample:", sample)


    def draw_pieces(self):
        """Dessine toutes les pièces sur l'échiquier."""
        for square in range(64):
            color, piece_type = self.get_piece_at_square(square)
            if color and piece_type:
                rank, file = square // 8, square % 8
                x = BOARD_OFFSET + file * SQUARE_SIZE
                y = BOARD_OFFSET + (7 - rank) * SQUARE_SIZE

                # Defensive: si image manquante, skip proprement
                piece_image = None
                try:
                    piece_image = self.piece_images[color][piece_type]
                except KeyError:
                    # fallback: dessiner un petit cercle/text
                    s = pygame.Surface((SQUARE_SIZE - 10, SQUARE_SIZE - 10), pygame.SRCALPHA)
                    font = pygame.font.Font(None, 24)
                    txt = font.render(piece_type[0].upper(), True, (255, 0, 0))
                    s.blit(txt, (5,5))
                    piece_image = s

                image_rect = piece_image.get_rect(center=(x + SQUARE_SIZE // 2, y + SQUARE_SIZE // 2))
                self.screen.blit(piece_image, image_rect)


    def draw_info(self):
        """Dessine les informations de jeu."""
        info_text_str = self.controller.get_info_text()
        info_text = self.info_font.render(info_text_str, True, COLOR_TEXT)
        text_rect = info_text.get_rect(center=(WINDOW_SIZE // 2, 30))
        
        if self.controller.is_game_over():
            # Fond semi-transparent pour le message de fin
            bg_rect = pygame.Rect(text_rect.x - 10, text_rect.y - 5, text_rect.width + 20, text_rect.height + 10)
            s = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(s, (0, 0, 0, 180), (0, 0, bg_rect.width, bg_rect.height), border_radius=10)
            self.screen.blit(s, (bg_rect.x, bg_rect.y))
            
            # Message pour redémarrer
            restart_text = self.small_font.render("Press R to restart", True, COLOR_TEXT)
            restart_rect = restart_text.get_rect(center=(WINDOW_SIZE // 2, WINDOW_SIZE - 30))
            self.screen.blit(restart_text, restart_rect)
        
        self.screen.blit(info_text, text_rect)

    def render(self):
        """Effectue le rendu complet de l'interface."""
        self.draw_board()
        self.draw_highlights()
        self.draw_pieces()
        self.draw_info()
        pygame.display.flip()

    def handle_click(self, pos):
        """
        Gère un clic de souris.
        
        Args:
            pos: Position (x, y) du clic
        """
        square = self.get_square_from_mouse(pos)
        if square is not None:
            self.controller.handle_square_click(square)

    def handle_keydown(self, key):
        """
        Gère une touche pressée.
        
        Args:
            key: Code de la touche pygame
        """
        if key == pygame.K_r:
            if hasattr(self.controller, 'reset_game'):
                self.controller.reset_game()