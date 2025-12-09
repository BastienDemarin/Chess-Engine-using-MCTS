import pygame
import sys
from environnement.chess_env import Gamestate
from environnement.chess_board import ChessBoard


class PvPController:
    """Contrôleur pour une partie joueur contre joueur."""
    
    def __init__(self):
        self.game = Gamestate()
        self.selected_square = None
        self.valid_moves = []
        self.game_over = False
        self.winner = None
    
    def get_game_state(self):
        """Retourne l'état actuel du jeu."""
        return self.game
    
    def get_selected_square(self):
        """Retourne la case actuellement sélectionnée."""
        return self.selected_square
    
    def get_valid_moves(self):
        """Retourne les coups valides pour la case sélectionnée."""
        return self.valid_moves
    
    def is_game_over(self):
        """Vérifie si la partie est terminée."""
        return self.game_over
    
    def get_winner(self):
        """Retourne le gagnant."""
        return self.winner
    
    def get_info_text(self):
        """Retourne le texte d'information à afficher."""
        if self.game_over:
            if self.winner:
                return f"{self.winner.capitalize()} wins!"
            else:
                return "Stalemate!"
        else:
            return "White to move" if self.game.white_to_play else "Black to move"
    
    def get_valid_moves_for_square(self, square):
        """Retourne tous les coups valides depuis une case donnée."""
        valid_moves = []
        for piece_type, moves in self.game.possible_moves.items():
            for from_sq, to_sq, promotion in moves:
                if from_sq == square:
                    valid_moves.append((to_sq, piece_type, promotion))
        return valid_moves
    
    def get_piece_at_square(self, square):
        """Retourne le type et la couleur de la pièce à une case donnée."""
        pos = self.game.pos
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
            if bitboard & bit:
                return color, piece_type
        return None, None
    
    def handle_square_click(self, square):
        """
        Gère le clic sur une case.
        
        Args:
            square: Index de la case (0-63)
        
        Returns:
            bool: True si un coup a été joué, False sinon
        """
        if self.game_over:
            return False
        
        # Si une pièce est déjà sélectionnée
        if self.selected_square is not None:
            # Vérifier si le clic est sur un coup valide
            move_made = False
            for to_sq, piece_type, promotion in self.valid_moves:
                if to_sq == square:
                    color = "white" if self.game.white_to_play else "black"
                    self.game.move_piece(color, piece_type, self.selected_square, to_sq, promotion)
                    move_made = True
                    break
            
            self.selected_square = None
            self.valid_moves = []
            
            if move_made:
                # Vérifier fin de partie
                if self.game.is_checkmate():
                    self.game_over = True
                    self.winner = "black" if self.game.white_to_play else "white"
                elif self.game.is_stalemate():
                    self.game_over = True
                    self.winner = None
                return True
            return False
        
        # Sélectionner une nouvelle pièce
        color, piece_type = self.get_piece_at_square(square)
        current_color = "white" if self.game.white_to_play else "black"
        
        if color == current_color:
            self.selected_square = square
            self.valid_moves = self.get_valid_moves_for_square(square)
            return False
        
        return False
    
    def reset_game(self):
        """Réinitialise la partie."""
        self.game = Gamestate()
        self.selected_square = None
        self.valid_moves = []
        self.game_over = False
        self.winner = None


def main():
    """Fonction principale pour lancer le jeu en mode PvP."""
    controller = PvPController()
    board = ChessBoard(controller)
    
    clock = pygame.time.Clock()
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Clic gauche
                    board.handle_click(event.pos)
            elif event.type == pygame.KEYDOWN:
                board.handle_keydown(event.key)
        
        board.render()
        clock.tick(60)
    
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()