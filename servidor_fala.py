import socket
import subprocess
import time
from colorama import init, Fore, Style
from piper.voice import PiperVoice

# Inicializa as cores no terminal
init()

# ==============================================================================
# 1. CONFIGURAÇÕES DE REDE
# ==============================================================================
UDP_IP = "127.0.0.1"
PORTA_ESCUTA = 5006  
PORTA_BOCA = 5007    
PORTA_MUTE = 5010    

sock_escuta = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_escuta.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock_escuta.bind((UDP_IP, PORTA_ESCUTA))

sock_aviso = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ==============================================================================
# 2. CARREGAMENTO DO MODELO (FICA PRESO NA RAM 24/7)
# ==============================================================================
MODELO_VOZ = "pt_BR-faber-medium.onnx"

print(f"{Fore.CYAN}[INFO] Carregando Rede Neural da Voz (100MB) para a Memória RAM...{Style.RESET_ALL}")
# Isto acontece APENAS UMA VEZ quando o servidor liga!
try:
    voz_piper = PiperVoice.load(MODELO_VOZ)
    print(f"{Fore.GREEN}[OK] Modelo aquecido e trancado na RAM! Latência zero ativada.{Style.RESET_ALL}")
except Exception as e:
    print(f"{Fore.RED}[ERRO] Falha ao carregar o modelo: {e}{Style.RESET_ALL}")
    exit(1)

# ==============================================================================
# 3. FUNÇÃO DE FALA EM TEMPO REAL E SINCRONIZADA (À PROVA DE VERSÕES)
# ==============================================================================
def falar_em_tempo_real_sincronizado(texto):
    """
    Usa o modelo já carregado na RAM para cuspir o áudio em pedaços.
    A boca só acende quando o PRIMEIRO pedaço de som entra na caixa.
    """
    cmd_aplay = ["aplay", "-q", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-"]
    
    aplay_proc = subprocess.Popen(
        cmd_aplay,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    primeiro_pedaco = True

    # O motor Python pode ter nomes de funções diferentes dependendo da versão
    if hasattr(voz_piper, 'synthesize_stream_raw'):
        # Para versões antigas do Piper
        stream = voz_piper.synthesize_stream_raw(texto)
    else:
        # Para versões novas do Piper (piper-tts >= 1.2.0)
        stream = voz_piper.synthesize(texto)

    for pedaco in stream:
        if primeiro_pedaco:
            # LIGA A BOCA EXATAMENTE NESTE MILISSEGUNDO!
            sock_aviso.sendto(b"TALKING_ON", (UDP_IP, PORTA_BOCA))
            primeiro_pedaco = False
        
        # A versão nova retorna um objeto com os bytes dentro, a antiga retorna os bytes direto
        if hasattr(pedaco, 'audio_int16_bytes'):
            audio_bytes = pedaco.audio_int16_bytes
        else:
            audio_bytes = pedaco
            
        # Empurra o som para a caixa de som
        aplay_proc.stdin.write(audio_bytes)
        aplay_proc.stdin.flush()

    # Fecha a entrada do aplay e espera terminar de tocar
    aplay_proc.stdin.close()
    aplay_proc.wait()

# ==============================================================================
# 4. LOOP PRINCIPAL COM ESCUDO ANTI-ENGASGO
# ==============================================================================
print(f"{Fore.GREEN}[OK] Módulo de Fala Ativo e ouvindo na porta {PORTA_ESCUTA}...{Style.RESET_ALL}")

try:
    while True:
        data, addr = sock_escuta.recvfrom(4096)
        texto = data.decode('utf-8').strip()

        if texto:
            # O COFRE DE SEGURANÇA: Se o Piper falhar (ex: emojis), ele não derruba o sistema.
            try:
                print(f"{Fore.MAGENTA}[FALA] Processando direto da RAM: {Fore.WHITE}{texto}{Style.RESET_ALL}")

                # 1. BLOQUEIO FÍSICO DO MICROFONE (MUTE REAL)
                sock_mute = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    sock_mute.bind((UDP_IP, PORTA_MUTE))
                except OSError:
                    pass 

                # 2. GERA, TOCA E SINCRONIZA A BOCA
                inicio_fala = time.time()
                falar_em_tempo_real_sincronizado(texto)
                print(f"{Fore.YELLOW}⏱️ Fim da fala. Duração: {time.time() - inicio_fala:.2f}s{Style.RESET_ALL}")

                # 3. Avisa a interface que terminou a animação da boca
                sock_aviso.sendto(b"TALKING_OFF", (UDP_IP, PORTA_BOCA))
                
                # 4. DESBLOQUEIA O MICROFONE IMEDIATAMENTE
                try:
                    sock_mute.close()
                except:
                    pass
            
            except Exception as e:
                # Se der erro de pronúncia, liberta as portas para o robô não ficar "surdo" e congelado
                print(f"{Fore.RED}[ERRO DE PRONÚNCIA] O Piper engasgou com o texto: {e}{Style.RESET_ALL}")
                sock_aviso.sendto(b"TALKING_OFF", (UDP_IP, PORTA_BOCA))
                try: 
                    sock_mute.close() 
                except: 
                    pass

except KeyboardInterrupt:
    print(f"\n{Fore.YELLOW}[SISTEMA] Desligando servidor de fala...{Style.RESET_ALL}")
finally:
    sock_escuta.close()
    sock
