import pygame
import sys
import random
from environnement.chess_env import Gamestate
from environnement.chess_board import ChessBoard
from engine.FishyMCTS import MCTSStockfish

STOCKFISH_PATH = "./stockfish/stockfish.exe"

class VsComputerController:
    """Contrôleur pour une partie joueur contre ordinateur."""
    
    def __init__(self, player_color="white"):
        """
        Initialise le contrôleur.
        
        Args:
            player_color: Couleur du joueur humain ("white" ou "black")
        """
        self.player_color = player_color
        self.computer_color = "black" if player_color == "white" else "white"
        
        self.game = Gamestate()
        self.selected_square = None
        self.valid_moves = []
        self.game_over = False
        self.winner = None
        
        # Gestion du timing pour l'ordinateur
        self.waiting_for_computer = False
        self.computer_thinking_time = 500  # ms
        self.computer_move_timer = 0
        
        # Si l'ordinateur joue les blancs, il commence
        if self.computer_color == "white":
            self.waiting_for_computer = True
            self.computer_move_timer = pygame.time.get_ticks()
    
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
                winner_name = "You" if self.winner == self.player_color else "Computer"
                return f"{winner_name} win!"
            else:
                return "Stalemate!"
        else:
            if self.waiting_for_computer:
                return "Computer is thinking..."
            else:
                current_player = "Your" if self.game.white_to_play == (self.player_color == "white") else "Computer's"
                return f"{current_player} turn"
    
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
    
    def is_player_turn(self):
        """Vérifie si c'est le tour du joueur."""
        current_color = "white" if self.game.white_to_play else "black"
        return current_color == self.player_color
    
    
    
    def make_computer_move(self):
        """L'ordinateur joue avec MCTS + Stockfish."""
        mcts = MCTSStockfish(stockfish_path=STOCKFISH_PATH, stockfish_depth=10)
        
        try:
                best_move = mcts.get_best_move(self.game, num_simulations=5000)
                piece_type, from_sq, to_sq, prom = best_move
                
                color = "white" if self.game.white_to_play else "black"
                self.game.move_piece(color, piece_type, from_sq, to_sq, prom)
                self.check_game_over()
                return True
        finally:
                mcts.close()
    
    def check_game_over(self):
        """Vérifie si la partie est terminée."""
        if self.game.is_checkmate():
            self.game_over = True
            self.winner = "black" if self.game.white_to_play else "white"
            return True
        elif self.game.is_stalemate():
            self.game_over = True
            self.winner = None
            return True
        return False
    
    def handle_square_click(self, square):
        """
        Gère le clic sur une case (seulement si c'est le tour du joueur).
        
        Args:
            square: Index de la case (0-63)
        
        Returns:
            bool: True si un coup a été joué, False sinon
        """
        if self.game_over or self.waiting_for_computer or not self.is_player_turn():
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
                if not self.check_game_over():
                    # Si le jeu continue, c'est au tour de l'ordinateur
                    self.waiting_for_computer = True
                    self.computer_move_timer = pygame.time.get_ticks()
                return True
            return False
        
        # Sélectionner une nouvelle pièce (seulement si c'est une pièce du joueur)
        color, piece_type = self.get_piece_at_square(square)
        
        if color == self.player_color:
            self.selected_square = square
            self.valid_moves = self.get_valid_moves_for_square(square)
            return False
        
        return False
    
    def update(self):
        """Met à jour l'état du jeu (à appeler à chaque frame)."""
        if self.waiting_for_computer and not self.game_over:
            # Vérifier si le délai de réflexion est écoulé
            if pygame.time.get_ticks() - self.computer_move_timer >= self.computer_thinking_time:
                self.make_computer_move()
                self.waiting_for_computer = False
    
    def reset_game(self):
        """Réinitialise la partie."""
        self.game = Gamestate()
        self.selected_square = None
        self.valid_moves = []
        self.game_over = False
        self.winner = None
        self.waiting_for_computer = False
        
        # Si l'ordinateur joue les blancs, il commence
        if self.computer_color == "white":
            self.waiting_for_computer = True
            self.computer_move_timer = pygame.time.get_ticks()


def main():
    """Fonction principale pour lancer le jeu contre l'ordinateur."""
    # Demander la couleur du joueur
    print("Chess vs Computer")
    print("Choose your color:")
    print("1. White")
    print("2. Black")
    
    choice = input("Enter your choice (1 or 2): ").strip()
    player_color = "white" if choice == "1" else "black"
    
    controller = VsComputerController(player_color)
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
        
        # Mettre à jour la logique du contrôleur (pour les coups de l'ordinateur)
        controller.update()
        
        board.render()
        clock.tick(60)
    
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()