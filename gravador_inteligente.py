import socket
import subprocess
import os
import time
import numpy as np
import wave
import json
import threading
from colorama import init, Fore, Style
from dotenv import load_dotenv
from groq import Groq

# Inicializa cores e variáveis de ambiente
init()
load_dotenv()

# ==============================================================================
# CONFIGURAÇÕES DE REDE E HARDWARE
# ==============================================================================
UDP_IP = "127.0.0.1"
PORTA_CEREBRO = 5011   
PORTA_MUTE = 5010      
PORTA_VISAO = 5009     

DISPOSITIVO_MIC = "plughw:3,0"  
FREQUENCIA = "16000"             
ARQUIVO_TEMP = "fala_usuario.wav"
THRESHOLD = 2500 # <--- AUMENTADO: Ignora ruídos finos de fundo (ventilador, rua)

ultima_vez_visto = 0
nome_visto = "Desconhecido"

try:
    cliente_groq = Groq(api_key=os.environ.get("GROQ_API_KEY"))
except Exception as e:
    print(f"{Fore.RED}[ERRO] Falha ao ligar API Groq.{Style.RESET_ALL}")
    exit(1)

# ==============================================================================
# FUNÇÕES DE APOIO E GATILHO VISUAL
# ==============================================================================
def verificar_se_falando():
    """Verifica se o robô está ocupando a porta de fala (Mute ativo)"""
    sock_test = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_test.settimeout(0.05)
    try:
        sock_test.bind((UDP_IP, PORTA_MUTE))
        sock_test.close()
        return False 
    except:
        return True 

def thread_escutar_visao():
    global ultima_vez_visto, nome_visto
    sock_visao = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_visao.bind((UDP_IP, PORTA_VISAO))
    while True:
        try:
            dados, _ = sock_visao.recvfrom(1024)
            msg = json.loads(dados.decode('utf-8'))
            if "nome" in msg:
                nome_visto = msg["nome"]
                ultima_vez_visto = time.time()
        except: pass

def transcrever_audio_groq(filepath):
    try:
        with open(filepath, "rb") as arquivo_audio:
            transcricao = cliente_groq.audio.transcriptions.create(
                file=(filepath, arquivo_audio.read()),
                model="whisper-large-v3",
                language="pt" 
            )
        return transcricao.text.strip()
    except: return ""

# ==============================================================================
# MOTOR DE DETECÇÃO DE SILÊNCIO DINÂMICO (VAD) CORRIGIDO
# ==============================================================================
def escutar_ate_silencio():
    """Grava até detetar silêncio, com limite máximo de 15 segundos por segurança."""
    comando = ["arecord", "-D", DISPOSITIVO_MIC, "-f", "S16_LE", "-r", FREQUENCIA, "-c", "1", "-t", "raw", "-q"]
    processo = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    
    frames_gravados = []
    falando = False
    tempo_silencio = 0.0
    tempo_total = 0.0 # NOVO: Trava de Segurança
    chunk_size = 8000 # Avalia a cada 0.25 segundos para maior estabilidade
    
    try:
        while True:
            # Proteção: Se a TCC falar, aborta a gravação
            if verificar_se_falando():
                processo.terminate()
                return False
                
            data = processo.stdout.read(chunk_size)
            if not data: break
                
            audio_array = np.frombuffer(data, dtype=np.int16)
            volume = np.abs(audio_array).mean() if len(audio_array) > 0 else 0
            
            if volume > THRESHOLD:
                if not falando:
                    print(f"{Fore.YELLOW}[MIC] Voz detectada! Gravando frase...{Style.RESET_ALL}")
                    falando = True
                tempo_silencio = 0.0 # Zera o cronômetro do silêncio
                frames_gravados.append(data)
            elif falando:
                tempo_silencio += 0.25
                frames_gravados.append(data)
                
                # Se ficou 1.5s em silêncio absoluto, fecha a frase!
                if tempo_silencio >= 1:
                    print(f"{Fore.LIGHTBLACK_EX}[MIC] Pausa de 1.5s detectada. Frase encerrada.{Style.RESET_ALL}")
                    break

            # NOVO: O Cinto de Segurança. Nunca grava mais que 15s seguidos.
            if falando:
                tempo_total += 0.25
                if tempo_total >= 15.0:
                    print(f"{Fore.RED}[MIC] Limite de 15s atingido. Cortando áudio por segurança!{Style.RESET_ALL}")
                    break
    finally:
        processo.terminate()
        processo.wait()
        
    if falando and len(frames_gravados) > 3:
        with wave.open(ARQUIVO_TEMP, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(int(FREQUENCIA))
            wf.writeframes(b''.join(frames_gravados))
        return True
        
    return False

# ==============================================================================
# LOOP PRINCIPAL
# ==============================================================================
print(f"{Fore.GREEN}[OK] Ouvidos Inteligentes prontos (Anti-Trava Ativado){Style.RESET_ALL}")
threading.Thread(target=thread_escutar_visao, daemon=True).start()
estado_dormindo = False

try:
    while True:
        # Gatilho Visual
        if time.time() - ultima_vez_visto > 2.0:
            if not estado_dormindo:
                print(f"{Fore.LIGHTBLACK_EX}[MIC] STANDBY... Ninguém à vista.{Style.RESET_ALL}")
                estado_dormindo = True
            time.sleep(0.5)
            continue
        else:
            estado_dormindo = False

        # Verifica Mute
        if verificar_se_falando():
            time.sleep(0.2)
            continue

        print(f"{Fore.CYAN}[MIC] Aguardando {nome_visto} falar...{Style.RESET_ALL}")

        # Ouve Dinamicamente
        if escutar_ate_silencio():
            texto_falado = transcrever_audio_groq(ARQUIVO_TEMP)
            
            if texto_falado and len(texto_falado) > 2:
                if verificar_se_falando(): continue

                print(f"{Fore.GREEN}[OUVIDO] '{texto_falado}'{Style.RESET_ALL}")
                pacote = json.dumps({"texto": texto_falado, "nome": nome_visto})
                
                sock_envio = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock_envio.sendto(pacote.encode('utf-8'), (UDP_IP, PORTA_CEREBRO))
                sock_envio.close()
                
                time.sleep(0.8) 
        
        if os.path.exists(ARQUIVO_TEMP): os.remove(ARQUIVO_TEMP)

except KeyboardInterrupt:
    print(f"\n{Fore.RED}[SISTEMA] Ouvidos desligados.{Style.RESET_ALL}")
