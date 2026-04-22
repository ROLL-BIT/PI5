import random
import threading
import socket
import json
import serial
import serial.tools.list_ports
import time
import os

# --- CONFIGURAÇÃO PARA RASPBERRY PI (VIA SSH) ---
# True: Roda no terminal silenciosamente, enviando tudo para o ESP32.
# False: Tenta abrir a janela do Tkinter (Requer monitor plugado).
MODO_HEADLESS = True 

if not MODO_HEADLESS:
    import tkinter as tk

# --- VARIÁVEIS GLOBAIS ---
esp32 = None
conexao_ativa = False
porta_atual = ""
BAUD_RATE = 115200
SIZE = 16
LED = 20

# Variáveis do Olho
offset_x = 0
offset_y = 0
is_talking = False

matriz_virtual = [[0 for _ in range(SIZE)] for _ in range(SIZE)]

# --- TRAVA DE SEGURANÇA PARA O CABO USB ---
serial_lock = threading.Lock()

# --- INICIALIZAÇÃO GRÁFICA (APENAS SE NÃO FOR HEADLESS) ---
if not MODO_HEADLESS:
    root = tk.Tk(); root.title("MIPAL - HAL 9000"); root.configure(bg="black")
    canvas = tk.Canvas(root, width=SIZE*LED, height=SIZE*LED, bg="black", highlightthickness=0)
    canvas.pack()
    status_label = tk.Label(root, text="A INICIAR SISTEMA...", fg="yellow", bg="black", font=("Arial", 12, "bold"))
    status_label.pack(fill=tk.X, pady=5)
    leds = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE): row.append(canvas.create_rectangle(x*LED, y*LED, x*LED+LED, y*LED+LED, fill="black", outline="#222222"))
        leds.append(row)

# ==============================================================================
# COMUNICAÇÃO SERIAL COM O ESP32
# ==============================================================================
def manter_conexao():
    global esp32, conexao_ativa, porta_atual
    if not conexao_ativa:
        portas_disponiveis = [p.device for p in serial.tools.list_ports.comports() if "COM" in p.device or "USB" in p.device or "ACM" in p.device]
        for porta in portas_disponiveis:
            try:
                temp_esp = serial.Serial(porta, BAUD_RATE, timeout=0.1)
                time.sleep(1.5) 
                esp32 = temp_esp; conexao_ativa = True; porta_atual = porta
                print(f"[INTERFACE] ESP32 Conectado na porta ({porta_atual})")
                if not MODO_HEADLESS: status_label.config(text=f"esp32 ok ({porta_atual})", fg="lime")
                break
            except Exception: pass 
        if not conexao_ativa:
            print("[INTERFACE] ESP32 Desconectado. Tentando novamente...")
            if not MODO_HEADLESS: status_label.config(text="esp32 OFF", fg="red")

def loop_manter_conexao():
    while True:
        manter_conexao()
        time.sleep(2)

def set_led(x, y, state=True):
    if 0 <= x < SIZE and 0 <= y < SIZE:
        matriz_virtual[y][x] = 1 if state else 0
        if not MODO_HEADLESS:
            # No modo gráfico, usa verde ou vermelho para ficar mais "Cibernético"
            color = "red" if state else "black"
            canvas.itemconfig(leds[y][x], fill=color)

def enviar_para_esp32():
    global conexao_ativa, esp32
    if not conexao_ativa or esp32 is None: return
    
    # Prepara o buffer de 37 bytes (32 de vídeo + 5 vazios para manter a compatibilidade)
    buffer = bytearray(37)
    matriz_virada = [[matriz_virtual[15-y][15-x] for x in range(16)] for y in range(16)]
    
    for col in range(16):
        byte_topo = 0; byte_fundo = 0
        for linha in range(8):
            if matriz_virada[linha][col]: byte_topo |= (1 << linha)
            if matriz_virada[linha+8][col]: byte_fundo |= (1 << linha)
        buffer[col] = byte_topo; buffer[col + 16] = byte_fundo
    
    # Preenche os bytes dos motores antigos com zeros
    buffer[32] = 0; buffer[33] = 0; buffer[34] = 0; buffer[35] = 0; buffer[36] = 0 
    
    with serial_lock:
        try:
            esp32.write(buffer)
        except Exception:
            if conexao_ativa:
                conexao_ativa = False
                print("[INTERFACE] Erro de escrita. ESP32 Caiu!")
                if not MODO_HEADLESS: status_label.config(text="esp32 OFF", fg="red")
                try: esp32.close()
                except: pass
                esp32 = None

def escutar_telemetria_esp32():
    """ Apenas lê as mensagens para esvaziar o buffer do ESP32, descartando odometria """
    while True:
        if conexao_ativa and esp32:
            try:
                with serial_lock:
                    in_waiting = esp32.in_waiting
                if in_waiting > 0:
                    _ = esp32.readline() # Lê e ignora
            except Exception: pass
        time.sleep(0.01)

# ==============================================================================
# LÓGICA DE ROSTO (HAL 9000 - CIBERNÉTICO)
# ==============================================================================
def loop_animacao_hal9000():
    """ 
    Gera o olho central. Ele se move com as coordenadas da câmera 
    e pulsa em anéis quando o TTS está ativado.
    """
    animacao_tick = 0
    while True:
        animacao_tick += 1

        # 1. Limpa a matriz inteira
        for y in range(SIZE):
            for x in range(SIZE):
                set_led(x, y, False)

        # 2. Define o centro do olho baseado no tracking da câmera (base = 7,7)
        # Limita para que o olho não saia da tela
        cx = max(3, min(12, 7 + offset_x))
        cy = max(3, min(12, 7 + offset_y))

        # 3. Desenha a Pupila Fixa (Um bloco 3x3)
        for i in range(-1, 2):
            for j in range(-1, 2):
                set_led(cx+j, cy+i, True)

        # 4. Desenha a Íris Pulsante (Apenas se a IA estiver falando)
        if is_talking:
            # O raio alterna entre 2 e 3 baseado no tempo
            raio = (int(animacao_tick / 2) % 2) + 2 
            
            for i in range(-raio, raio + 1):
                for j in range(-raio, raio + 1):
                    # Desenha apenas a borda do anel
                    if abs(i) == raio or abs(j) == raio:
                        set_led(cx+j, cy+i, True)

        # 5. Envia o quadro gerado para o ESP32
        enviar_para_esp32()
        
        # Roda a 10 Frames Por Segundo
        time.sleep(0.1) 

# ==============================================================================
# THREADS (VISÃO E VOZ)
# ==============================================================================
def udp_thread_visao():
    """ Recebe o rastreamento da câmera e converte para movimento do olho """
    global offset_x, offset_y
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 5005))
    print("[SISTEMA] Escutando câmera na porta 5005...")
    while True:
        try:
            dados_recebidos, _ = sock.recvfrom(1024)
            mensagem = json.loads(dados_recebidos.decode('utf-8'))
            if "centro_x" in mensagem:
                cx = mensagem["centro_x"]; cy = mensagem["centro_y"]
                
                # Mapeia a tela da câmera para a grade 16x16 (Offset máximo de -4 a +4)
                novo_offset_x = max(-4, min(4, int((cx - 320) / 75)))
                novo_offset_y = max(-3, min(4, int((cy - 240) / 55)))
                
                if novo_offset_x != offset_x or novo_offset_y != offset_y:
                    offset_x = novo_offset_x
                    offset_y = novo_offset_y
        except Exception: pass 

def udp_thread_voz():
    """ Aciona a pulsação do olho quando a IA começar a falar """
    global is_talking
    sock_voz = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_voz.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock_voz.bind(("127.0.0.1", 5007))
    print("[SISTEMA] Escutando status de fala na porta 5007...")
    while True:
        try:
            data, _ = sock_voz.recvfrom(1024)
            status = data.decode('utf-8')
            if "TALKING_ON" in status:
                is_talking = True
            elif "TALKING_OFF" in status: 
                is_talking = False
        except Exception: pass


# --- INICIALIZAÇÃO GERAL ---
threading.Thread(target=escutar_telemetria_esp32, daemon=True).start()
threading.Thread(target=udp_thread_visao, daemon=True).start()
threading.Thread(target=udp_thread_voz, daemon=True).start()

# Lança os loops de conexão e de animação
threading.Thread(target=loop_manter_conexao, daemon=True).start()
threading.Thread(target=loop_animacao_hal9000, daemon=True).start()

print("[SISTEMA] Módulo Ponte de Interface MIPAL Iniciado")

if not MODO_HEADLESS:
    root.mainloop()
else:
    # Mantém o script rodando no terminal
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[SISTEMA] Módulo Encerrado.")
