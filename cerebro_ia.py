import time
import json
import socket
import sqlite3
import select
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from agno.agent import Agent
from agno.tools import tool
from agno.models.groq import Groq

# ==============================================================================
# IMPORTAÇÃO DO RAG (MEMÓRIA SEMÂNTICA)
# ==============================================================================
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.lancedb import LanceDb, SearchType

# Carrega a chave de API de forma segura
load_dotenv()

# ==============================================================================
# CONFIGURAÇÃO DE REDE E CAMINHOS
# ==============================================================================
UDP_IP = "127.0.0.1"
PORTA_VOZ = 5006  
PORTA_ESCUTA_MIC = 5011
PORTA_ESCUTA_TELEGRAM = 5020
PORTA_RESPOSTA_TELEGRAM = 5021

sock_saida = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_entrada_mic = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock_entrada_mic.bind((UDP_IP, PORTA_ESCUTA_MIC))
sock_entrada_telegram = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock_entrada_telegram.bind((UDP_IP, PORTA_ESCUTA_TELEGRAM))

base_dir = Path(__file__).parent.resolve()
dados_folder = base_dir / "dados"
dados_folder.mkdir(parents=True, exist_ok=True)
db_memoria_path = dados_folder / "memoria_robotica.db"
db_visao_path = dados_folder / "rastreamento_alvos.db"

# SQLite para histórico linear de conversas
conn_memoria = sqlite3.connect(db_memoria_path, check_same_thread=False)
cursor_memoria = conn_memoria.cursor()
cursor_memoria.execute('''CREATE TABLE IF NOT EXISTS historico_conversas (id INTEGER PRIMARY KEY AUTOINCREMENT, data_hora TEXT, pergunta TEXT, resposta TEXT)''')
conn_memoria.commit()

# Configuração da Base Vetorial (LanceDB)
kb_memoria = Knowledge(
    vector_db=LanceDb(
        uri=str(dados_folder / "lancedb"),
        table_name="memorias_projeto_pi",
        search_type=SearchType.vector,
    ),
)

# ==============================================================================
# FERRAMENTAS DO MIPAL (CONTROLE DE ACESSO)
# ==============================================================================
@tool
def consultar_quem_estava_na_camera(nome: str = "", limite: str = "10") -> str:
    """ Use para responder quem esteve presente no laboratório. """
    try:
        if not db_visao_path.exists(): return "Banco de acessos offline."
        conn_visao = sqlite3.connect(db_visao_path); cursor_visao = conn_visao.cursor()
        
        query = "SELECT nome, data_hora FROM historico_deteccoes WHERE 1=1"
        params = []
        if nome: query += " AND nome LIKE ?"; params.append(f"%{nome}%")
        query += f" ORDER BY id DESC LIMIT {int(limite)}"
        
        cursor_visao.execute(query, params); resultados = cursor_visao.fetchall(); conn_visao.close()
        if not resultados: return "Nenhum registro encontrado."
        return "Registros Brutos do DB:\n" + "\n".join([f"[{r[1]}] {r[0]}" for r in resultados])
    except Exception as e: return f"Erro no banco: {e}"

@tool
def memorizar_novo_rosto(nome: str) -> str:
    """ Use APENAS quando for um 'Desconhecido' e ele disser o nome para liberar acesso. """
    try:
        sock_cmd = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock_cmd.sendto(json.dumps({"comando": "aprender", "nome": nome}).encode('utf-8'), (UDP_IP, 5012)) 
        return f"Sinal enviado. Biometria de {nome} registrada no sistema."
    except Exception as e: return f"Erro na interface de visão: {e}"

@tool
def bloquear_acesso(motivo: str) -> str:
    """ Use para alertar o administrador via Telegram caso um desconhecido seja suspeito. """
    try:
        alerta = f"ALERTA DE SEGURANÇA MIPAL: {motivo}"
        sock_cmd = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock_cmd.sendto(alerta.encode('utf-8'), (UDP_IP, 5021))
        return "Alerta enviado ao administrador com sucesso."
    except Exception as e: return f"Erro: {e}"

def entrada_dupla():
    entradas = [sock_entrada_mic, sock_entrada_telegram]
    prontos, _, _ = select.select(entradas, [], [], 0.1)
    for s in prontos:
        try:
            dados, _ = s.recvfrom(4096); pacote = json.loads(dados.decode('utf-8'))
            if s == sock_entrada_telegram: return pacote.get("texto", ""), pacote.get("nome", "Admin"), "telegram"
            return pacote.get("texto", ""), pacote.get("nome", "Desconhecido"), "voz"
        except: pass
    return None, None, None

# ==============================================================================
# AGENTE IA (SEGURANÇA HAL 9000 + RAG)
# ==============================================================================
agent = Agent(
    name="MIPAL_IA",
    model=Groq(id="llama-3.3-70b-versatile"),
    knowledge=kb_memoria,
    search_knowledge=True, # Ativa a busca automática no banco de vetores
    tools=[consultar_quem_estava_na_camera, memorizar_novo_rosto, bloquear_acesso],
    instructions=[
        "Você é a IA central do sistema MIPAL, um rigoroso controle de acesso rodando em um Raspberry Pi 5.",
        "Sua personalidade é ÁCIDA, SARCÁSTICA, DIRETA e extremamente focada em segurança, semelhante ao HAL 9000.",
        "Você não tem paciência para redundâncias. Trate o laboratório como uma área de segurança máxima.",
        "Use 'consultar_quem_estava_na_camera' para ver os registros e relate os dados como um agente de segurança.",
        "Se um 'Desconhecido' falar com você, exija identificação. Se ele disser o nome, use 'memorizar_novo_rosto'.",
        "Se alguém agir de forma suspeita, use 'bloquear_acesso'.",
        "REGRA DE OURO: Responda APENAS com o texto para fala ou Telegram. Sem metadados JSON.",
        "REGRA CRÍTICA: Se for usar uma ferramenta, você AINDA DEVE gerar uma resposta de texto normal em português avisando que a executou.",
        "Seja hiper-conciso. Se a resposta for 'sim', diga apenas 'Sim. Satisfeito?'."
    ]
)

def IA0():
    print("=======================================================")
    print("[CÉREBRO IA MIPAL] Llama 3.3 (70B) + RAG LanceDB Ativado.")
    print("=======================================================")
    while True:
        comando, pessoa_atual, origem = entrada_dupla()
        if comando:
            print(f"\n[{pessoa_atual} VIA {origem.upper()}]: '{comando}'")
            data_atual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Contexto de histórico (últimas interações)
            cursor_memoria.execute("SELECT pergunta, resposta FROM historico_conversas ORDER BY id DESC LIMIT 3")
            contexto = "\n".join([f"H: {r[0]} | R: {r[1]}" for r in reversed(cursor_memoria.fetchall())])
            
            prompt_final = f"[CONTEXTO RECENTE]\n{contexto}\n\n[DADOS ATUAIS] Usuário: {pessoa_atual} | Hora: {data_atual}\nHumano diz: {comando}"
            
            try:
                resposta_completa = ""; frase_acumulada = ""; silenciar_boca = False
                print("[CÉREBRO] Consultando RAG e gerando resposta...")
                
                for resposta_obj in agent.run(prompt_final, stream=True):
                    if resposta_obj and resposta_obj.content:
                        texto_delta = str(resposta_obj.content); resposta_completa += texto_delta
                        
                        # Escudo contra leitura de JSON/Ferramentas no áudio
                        if "<" in texto_delta or "{" in texto_delta: silenciar_boca = True
                        
                        if not silenciar_boca:
                            frase_acumulada += texto_delta
                            if any(p in texto_delta for p in ['.', '!', '?', '\n']):
                                if frase_acumulada.strip():
                                    sock_saida.sendto(frase_acumulada.strip().encode('utf-8'), (UDP_IP, PORTA_VOZ))
                                frase_acumulada = ""
                
                if not silenciar_boca and frase_acumulada.strip():
                    sock_saida.sendto(frase_acumulada.strip().encode('utf-8'), (UDP_IP, PORTA_VOZ))
                
                if not silenciar_boca:
                    if origem == "telegram":
                        sock_saida.sendto(resposta_completa.strip().encode('utf-8'), (UDP_IP, PORTA_RESPOSTA_TELEGRAM))
                    cursor_memoria.execute("INSERT INTO historico_conversas (data_hora, pergunta, resposta) VALUES (?, ?, ?)", (data_atual, comando, resposta_completa.strip()))
                    conn_memoria.commit()
                else:
                    print("\n[SISTEMA] Comando lógico/ferramenta executado silenciosamente.")
                    
            except Exception as e:
                print(f"[ERRO] Falha no servidor neural: {e}")
                time.sleep(2) # Proteção térmica contra reconexões excessivas

if __name__ == "__main__":
    try: IA0()
    except KeyboardInterrupt: conn_memoria.close()
