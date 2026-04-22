import subprocess
import threading
import time
import psutil
import os
from colorama import init, Fore, Style

# Inicializa o colorama para cores no terminal
init()

TIMEOUT = 20

# --- CONFIGURAÇÃO DE PROCESSOS ---
# Processos que não serão reiniciados por inatividade (apenas se caírem)
PROCESSOS_SILENCIOSOS = [
    "salvador_banco", 
    "angulo5", 
    "ponte_interface", 
    "servidor_fala", 
    "gravador_inteligente", 
    "cerebro_ia",
    "bot_telegram"
]

CORES = {
    "angulo5": Fore.BLUE,
    "ponte_interface": Fore.YELLOW, 
    "salvador_banco": Fore.GREEN,
    "servidor_fala": Fore.CYAN,
    "gravador_inteligente": Fore.MAGENTA,
    "cerebro_ia": Fore.LIGHTGREEN_EX,
    "bot_telegram": Fore.LIGHTBLUE_EX 
}

processos = {}
ultimo_print = {}

# --- FUNÇÕES DE ALERTA (Sons temporariamente desativados) ---
def som_caiu():
    # winsound.Beep(400, 400) # Código antigo do Windows
    # print("\a", end="", flush=True) # Bipe nativo não suportado no RPi 5
    print(Fore.RED + Style.BRIGHT + "\n[!!!] ALERTA VISUAL: UM MÓDULO CAIU [!!!]\n" + Style.RESET_ALL)

def som_travou():
    # winsound.Beep(900, 150)
    # winsound.Beep(500, 300)
    print(Fore.RED + Style.BRIGHT + "\n[!!!] ALERTA VISUAL: MÓDULO TRAVOU [!!!]\n" + Style.RESET_ALL)

def som_inicio():
    # winsound.Beep(700, 150)
    print(Fore.GREEN + "\n[ OK ] Sistema de monitoramento visual iniciado...\n" + Style.RESET_ALL)

# --- LÓGICA DE EXECUÇÃO ---
def iniciar(nome, arquivo):
    # Garante que o comando use 'python3' se estiver no Linux/Raspberry
    comando_python = "python3" if os.name != "nt" else "python"
    
    print(Fore.WHITE + Style.BRIGHT + f">>> Iniciando Módulo: {nome} ({arquivo})..." + Style.RESET_ALL)
    
    p = subprocess.Popen(
        [comando_python, "-u", arquivo],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace'
    )
    processos[nome] = p
    ultimo_print[nome] = time.time()
    t = threading.Thread(target=ler_saida, args=(nome,))
    t.daemon = True
    t.start()

def ler_saida(nome):
    p = processos[nome]
    if p.stdout:
        for linha in p.stdout:
            ultimo_print[nome] = time.time()
            cor = CORES.get(nome, Fore.WHITE)
            print(cor + f"[{nome}] " + linha.strip() + Style.RESET_ALL)

def monitorar():
    tempo_ultimo_status = time.time()
    while True:
        agora = time.time()
        mostrar_recursos = (agora - tempo_ultimo_status) >= 10 
        
        if mostrar_recursos:
            print(Fore.YELLOW + "\n--- CONSUMO DE HARDWARE (CPU / RAM) ---" + Style.RESET_ALL)

        for nome, p in list(processos.items()):
            # Verifica se o processo morreu (caiu)
            if p.poll() is not None:
                print(Fore.RED + Style.BRIGHT + f"[{nome}] CAIU! Reiniciando o módulo..." + Style.RESET_ALL)
                som_caiu()
                arquivo_alvo = f"{nome}.py"
                iniciar(nome, arquivo_alvo)
                continue

            # Verifica travamento por inatividade (Watchdog)
            if nome not in PROCESSOS_SILENCIOSOS and (agora - ultimo_print[nome] > TIMEOUT):
                print(Fore.RED + Style.BRIGHT + f"[{nome}] TRAVOU por {TIMEOUT}s. Forçando reinício..." + Style.RESET_ALL)
                som_travou()
                p.kill()
                arquivo_alvo = f"{nome}.py"
                iniciar(nome, arquivo_alvo)
                continue

            # Monitoramento de uso de Hardware
            if mostrar_recursos:
                try:
                    proc = psutil.Process(p.pid)
                    mem_mb = proc.memory_info().rss / (1024 * 1024)
                    cpu_perc = proc.cpu_percent(interval=None) 
                    cor_status = Fore.WHITE
                    if cpu_perc > 50.0 or mem_mb > 300.0:
                        cor_status = Fore.RED 
                    print(cor_status + f" -> {nome.upper().ljust(21)} | CPU: {cpu_perc:>4.1f}% | RAM: {mem_mb:>5.1f} MB" + Style.RESET_ALL)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        
        if mostrar_recursos:
            print(Fore.YELLOW + "---------------------------------------\n" + Style.RESET_ALL)
            tempo_ultimo_status = agora
        time.sleep(2) 

# --- ROTINA DE ENCERRAMENTO SEGURO (ANTI-ZUMBIS) ---
def encerrar_tudo():
    print(Fore.RED + Style.BRIGHT + "\n[SUPERVISOR] A desligar todos os módulos em segurança..." + Style.RESET_ALL)
    for nome, p in processos.items():
        if p.poll() is None: # Se o processo ainda estiver vivo
            try:
                p.terminate() # Pede educadamente para o Linux o fechar
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill() # Força o fecho se ele não obedecer
            except Exception:
                pass
    print(Fore.GREEN + Style.BRIGHT + "[SUPERVISOR] Sistema finalizado. Portas libertadas.\n" + Style.RESET_ALL)

# ==============================================================================
# INÍCIO DO SUPERVISOR
# ==============================================================================
if __name__ == '__main__':
    print(Fore.GREEN + Style.BRIGHT + "=======================================")
    print("  SUPERVISOR DO SISTEMA INICIADO")
    print("=======================================" + Style.RESET_ALL)
    som_inicio()

    # Inicia todos os módulos listados
    iniciar("angulo5", "angulo5.py")       
    iniciar("ponte_interface", "ponte_interface.py") 
    iniciar("salvador_banco", "salvador_banco.py") 
    iniciar("servidor_fala", "servidor_fala.py")   
    iniciar("gravador_inteligente", "gravador_inteligente.py")
    iniciar("bot_telegram", "bot_telegram.py")
    iniciar("cerebro_ia", "cerebro_ia.py") 

    # O Bloco try/except garante que o Ctrl+C ativa o "encerrar_tudo()"
    try:
        monitorar()
    except KeyboardInterrupt:
        encerrar_tudo()
