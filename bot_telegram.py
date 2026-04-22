import os
import json
import asyncio
import socket
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes, Application

# 1. CARREGANDO A CHAVE
load_dotenv()
TOKEN_BOT = os.getenv("TELEGRAM_TOKEN")

if not TOKEN_BOT:
    raise ValueError("Erro: Chave não encontrada. Verifique o arquivo .env!")

# 2. CONFIGURAÇÕES DE REDE (UDP)
IP_AGNO = "127.0.0.1" 
PORTA_AGNO = 5020   # Envia para o Cérebro

IP_BOT = "127.0.0.1"
PORTA_BOT = 5021    # Escuta do Cérebro

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((IP_BOT, PORTA_BOT))
sock.setblocking(False)

chat_id_usuario = None

# ==========================================
# ENVIANDO DO TELEGRAM PARA O AGNO
# ==========================================
async def telegram_para_udp(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global chat_id_usuario
    chat_id_usuario = update.message.chat_id
    texto_recebido = update.message.text
    
    print(f"[TELEGRAM] Você digitou: {texto_recebido}")
    
    # Empacota em JSON para o Cérebro entender o formato padrão
    pacote = json.dumps({"texto": texto_recebido, "nome": "Rogério (Telegram)"})
    sock.sendto(pacote.encode('utf-8'), (IP_AGNO, PORTA_AGNO))

# ==========================================
# RECEBENDO DO AGNO PARA TELEGRAM
# ==========================================
async def escutar_udp(app: Application):
    while True:
        try:
            dados, _ = sock.recvfrom(4096)
            mensagem_do_agno = dados.decode('utf-8')
            
            print(f"[ROBÔ] Respondeu: {mensagem_do_agno}")
            
            if chat_id_usuario is not None:
                await app.bot.send_message(chat_id=chat_id_usuario, text=mensagem_do_agno)
                
        except BlockingIOError:
            pass
        except Exception as e:
            print(f"Erro no socket UDP: {e}")
            
        await asyncio.sleep(0.1)

async def ao_iniciar(app: Application):
    asyncio.create_task(escutar_udp(app))

# ==========================================
# INICIANDO O SISTEMA
# ==========================================
if __name__ == '__main__':
    app = ApplicationBuilder().token(TOKEN_BOT).post_init(ao_iniciar).build()
    app.add_handler(MessageHandler(filters.TEXT, telegram_para_udp))
    
    print("=========================================")
    print("[BOT] MODULO TELEGRAM ONLINE")
    print(f"-> Escutando Cérebro na Porta {PORTA_BOT}")
    print(f"-> Falando com Cérebro na Porta {PORTA_AGNO}")
    print("=========================================")
    app.run_polling()
