import cv2
import mediapipe as mp
import pygame
import numpy as np
import random

pygame.init()

WIDTH, HEIGHT = 640, 640
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Jogo da Velha - Controle por Rosto")

CELL = WIDTH // 3

font_big = pygame.font.SysFont(None, 70)
font = pygame.font.SysFont(None, 40)

board = [["" for _ in range(3)] for _ in range(3)]

selected_row = 1
selected_col = 1
neutral_pitch = None

current_player = "X"

MOVE_DELAY = 300
PLACE_DELAY = 1000

last_move_time = 0
last_place_time = 0

game_mode = None
winner = None

cap = cv2.VideoCapture(0)

mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh()

def reset_board():
    global board, current_player, winner
    board = [["" for _ in range(3)] for _ in range(3)]
    current_player = "X"
    winner = None

def draw_board():
    # Camada semitransparente por cima da câmera
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))  # último número = transparência: 0 invisível, 255 opaco
    screen.blit(overlay, (0, 0))

    # Linhas do tabuleiro
    for i in range(1, 3):
        pygame.draw.line(screen, (255, 255, 255), (0, i * CELL), (WIDTH, i * CELL), 3)
        pygame.draw.line(screen, (255, 255, 255), (i * CELL, 0), (i * CELL, HEIGHT), 3)

    # Marcas X e O
    for r in range(3):
        for c in range(3):
            mark = board[r][c]
            if mark != "":
                text = font_big.render(mark, True, (255, 255, 255))
                screen.blit(text, (c * CELL + CELL // 3, r * CELL + CELL // 4))

    # Quadrado selecionado
    pygame.draw.rect(
        screen,
        (0, 255, 0),
        (selected_col * CELL, selected_row * CELL, CELL, CELL),
        4
    )

def detect_head(landmarks, w, h):
    nose = landmarks[1]

    left_eye = landmarks[33]
    right_eye = landmarks[263]
    chin = landmarks[152]

    nose_x = nose.x * w
    nose_y = nose.y * h

    eye_mid_x = ((left_eye.x + right_eye.x) / 2) * w
    eye_mid_y = ((left_eye.y + right_eye.y) / 2) * h

    chin_y = chin.y * h

    # Movimento horizontal normalizado pela largura entre os olhos
    face_width = abs((right_eye.x - left_eye.x) * w)
    face_width = max(face_width, 1)

    dx = ((nose_x - eye_mid_x) / face_width) * 100

    # Movimento vertical normalizado pela distância olhos -> queixo
    face_height = chin_y - eye_mid_y
    face_height = max(face_height, 1)

    pitch = ((nose_y - eye_mid_y) / face_height) * 100

    return dx, pitch

def mouth_open(landmarks):
    top = landmarks[13]
    bottom = landmarks[14]
    return abs(top.y-bottom.y) > 0.03

def check_winner():

    global winner

    for row in board:
        if row[0]==row[1]==row[2] and row[0]!="":
            winner=row[0]

    for c in range(3):
        if board[0][c]==board[1][c]==board[2][c] and board[0][c]!="":
            winner=board[0][c]

    if board[0][0]==board[1][1]==board[2][2] and board[0][0]!="":
        winner=board[0][0]

    if board[0][2]==board[1][1]==board[2][0] and board[0][2]!="":
        winner=board[0][2]

def ai_move():

    empty=[]

    for r in range(3):
        for c in range(3):
            if board[r][c]=="":
                empty.append((r,c))

    if empty:
        r,c=random.choice(empty)
        board[r][c]="O"

def draw_winner():

    if winner:

        text=font_big.render(f"{winner} venceu!",True,(255,0,0))
        screen.blit(text,(150,10))

    elif all(board[r][c]!="" for r in range(3) for c in range(3)):
        text=font_big.render("Empate!",True,(255,0,0))
        screen.blit(text,(200,10))

def menu():

    global game_mode

    while game_mode is None:

        screen.fill((30,30,30))

        title=font_big.render("Jogo da Velha",True,(255,255,255))
        op1=font.render("1 - Um jogador (IA)",True,(255,255,255))
        op2=font.render("2 - Dois jogadores",True,(255,255,255))

        screen.blit(title,(150,150))
        screen.blit(op1,(180,300))
        screen.blit(op2,(180,350))

        pygame.display.update()

        for event in pygame.event.get():

            if event.type==pygame.QUIT:
                pygame.quit()
                quit()

            if event.type==pygame.KEYDOWN:

                if event.key==pygame.K_1:
                    game_mode=1

                if event.key==pygame.K_2:
                    game_mode=2

menu()

clock=pygame.time.Clock()

running=True

while running:

    for event in pygame.event.get():
        if event.type==pygame.QUIT:
            running=False

    ret,frame=cap.read()
    if not ret:
        continue

    frame=cv2.flip(frame,1)
    rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)

    results=face_mesh.process(rgb)

    if results.multi_face_landmarks:

        face=results.multi_face_landmarks[0]
        landmarks=face.landmark

        h,w,_=frame.shape

        dx, pitch = detect_head(landmarks, w, h)

        if neutral_pitch is None:
            neutral_pitch = pitch

        dy = pitch - neutral_pitch

        current_time = pygame.time.get_ticks()

        if current_time-last_move_time>MOVE_DELAY:

            if dx>40:
                selected_col=min(2,selected_col+1)
                last_move_time=current_time

            elif dx<-40:
                selected_col=max(0,selected_col-1)
                last_move_time=current_time

            elif dy > 6:
                selected_row = min(2, selected_row + 1)
                last_move_time = current_time

            elif dy < -6:
                selected_row = max(0, selected_row - 1)
                last_move_time = current_time

        if mouth_open(landmarks):

            if current_time-last_place_time>PLACE_DELAY and winner is None:

                if board[selected_row][selected_col]=="":
                    board[selected_row][selected_col]=current_player

                    check_winner()

                    if game_mode==1 and winner is None:
                        current_player="O"
                        ai_move()
                        check_winner()
                        current_player="X"
                    else:
                        current_player="O" if current_player=="X" else "X"

                last_place_time=current_time

    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame = np.rot90(frame)
    frame = pygame.surfarray.make_surface(frame)

    frame = pygame.transform.scale(frame, (WIDTH, HEIGHT))

    screen.fill((0, 0, 0))
    screen.blit(frame, (0, 0))

    draw_board()
    draw_winner()

    pygame.display.update()

    clock.tick(30)

cap.release()
pygame.quit()
