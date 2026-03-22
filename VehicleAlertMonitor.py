# =====================================================
# Vehicle Alert Monitor
# Autor: Braian Rodrigues
# Versão demonstrativa para portfólio
# =====================================================

import os
import sys
import json
import time
import random
import threading
from datetime import datetime

import tkinter as tk
from tkinter.scrolledtext import ScrolledText

# ============================
# CONFIGURAÇÕES GERAIS
# ============================

APP_TITLE = "Vehicle Alert Monitor"
DATA_FILE = "dados_veiculos.json"
LOG_FILE = "monitor_log.txt"
CONFIG_FILE = "config_ui.json"
DATE_FORMAT = "%d/%m/%Y %H:%M:%S"

root = None
status_text = None
entry_placa = None
entry_destino = None
entry_descricao = None

monitoramento_ativo = threading.Event()
encerrar_app = threading.Event()
DATA_LOCK = threading.Lock()

CONFIG = {}

# ============================
# UTILIDADE PARA RECURSOS (ICO, ETC.)
# ============================

def resource_path(relative_path: str) -> str:
    """
    Retorna o caminho absoluto de um recurso, funcionando tanto em .py
    quanto empacotado em .exe pelo PyInstaller.
    """
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ============================
# CONFIG / JSON / LOG
# ============================

def agora_str() -> str:
    return datetime.now().strftime(DATE_FORMAT)


def load_config():
    global CONFIG
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                CONFIG = json.load(f)
        except Exception:
            CONFIG = {}
    else:
        CONFIG = {}
    return CONFIG


def save_config():
    global CONFIG
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(CONFIG, f, indent=4, ensure_ascii=False)


def write_log(msg: str):
    timestamp = agora_str()
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {msg}\n")
    except Exception:
        pass


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except json.JSONDecodeError:
            return {}
    return {}


def save_data(data: dict):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

# ============================
# GUI / LOG
# ============================

def update_status(message: str):
    global status_text
    if status_text is None:
        print(message)
        return

    status_text.config(state=tk.NORMAL)
    status_text.insert(tk.END, message + "\n")
    status_text.see(tk.END)
    status_text.config(state=tk.DISABLED)


def gui_log(message: str):
    write_log(message)
    if root is None:
        print(message)
    else:
        root.after(0, update_status, message)

# ============================
# DADOS
# ============================

def normalizar_placa(valor: str) -> str:
    return valor.replace(" ", "").replace("-", "").upper().strip()


def add_placa(data: dict, placa: str, destino: str, descricao: str):
    if placa not in data:
        data[placa] = {
            "destino": destino,
            "descricao": descricao,
            "last_checked": None,
            "notified": False
        }
    else:
        data[placa]["destino"] = destino
        data[placa]["descricao"] = descricao


def update_placa_info(placa: str, **kwargs):
    with DATA_LOCK:
        data = load_data()
        if placa not in data:
            return
        info = data[placa]
        for k, v in kwargs.items():
            info[k] = v
        save_data(data)

# ============================
# ALERTAS / EVENTOS DEMO
# ============================

LOCACOES_DEMO = [
    "Rodovia Norte",
    "Rodovia Sul",
    "Corredor Urbano 01",
    "Ponto de Monitoramento A",
    "Ponto de Monitoramento B",
    "Via Expressa Leste",
    "Via Expressa Oeste"
]

EVENTOS_DEMO = [
    "Veículo detectado",
    "Movimentação identificada",
    "Passagem registrada",
    "Evento de monitoramento",
    "Nova ocorrência detectada"
]


def send_alert(destino: str, mensagem: str):
    gui_log(f"[ALERTA] Destino={destino} | {mensagem}")


def format_message(evento: dict, descricao: str):
    return (
        f"Placa: {evento['Placa']}\n"
        f"Descrição: {descricao or 'N/A'}\n"
        f"Data/Hora: {evento['Data/Hora']}\n"
        f"Local: {evento['Local']}\n"
        f"Evento: {evento['Evento']}"
    )


def gerar_evento_demo(placa: str):
    """
    Simula um evento externo ocasional.
    """
    if random.randint(1, 100) <= 30:
        return [{
            "Placa": placa,
            "Data/Hora": agora_str(),
            "Local": random.choice(LOCACOES_DEMO),
            "Evento": random.choice(EVENTOS_DEMO)
        }]
    return []

# ============================
# AÇÕES DA GUI
# ============================

def start_registration():
    global entry_placa, entry_destino, entry_descricao, CONFIG

    try:
        placa = normalizar_placa(entry_placa.get())
        destino = entry_destino.get().strip()
        descricao = entry_descricao.get().strip()

        if not placa:
            gui_log("Informe uma placa para cadastrar.")
            return
        if not destino:
            gui_log("Informe o destino do alerta.")
            return

        with DATA_LOCK:
            data = load_data()
            add_placa(data, placa, destino, descricao)
            save_data(data)

        CONFIG["last_destination"] = destino
        save_config()

        gui_log(f"Placa {placa} cadastrada/atualizada com sucesso.")
        entry_placa.delete(0, tk.END)
        entry_descricao.delete(0, tk.END)

    except Exception as e:
        gui_log(f"Erro ao adicionar placa para monitoramento: {e}")


def remove_placa():
    global entry_placa

    try:
        placa = normalizar_placa(entry_placa.get())

        if not placa:
            gui_log("Informe a placa que deseja remover.")
            return

        with DATA_LOCK:
            data = load_data()

            if placa in data:
                destino = data[placa].get("destino", "")
                descricao = data[placa].get("descricao", "")

                del data[placa]
                save_data(data)

                gui_log(f"Placa {placa} removida do monitoramento.")
                write_log(
                    f"Placa {placa} removida do monitoramento "
                    f"(destino={destino}, descricao={descricao})"
                )

                entry_placa.delete(0, tk.END)
                entry_descricao.delete(0, tk.END)
            else:
                gui_log(f"Placa {placa} não está cadastrada para monitoramento.")
    except Exception as e:
        gui_log(f"Erro ao remover placa: {e}")


def iniciar_monitoramento():
    monitoramento_ativo.set()
    gui_log("Monitoramento ativado.")


def pausar_monitoramento():
    monitoramento_ativo.clear()
    gui_log("Monitoramento pausado.")

# ============================
# MONITORAMENTO
# ============================

def monitor_placas():
    gui_log("Sistema pronto. Aguardando ativação do monitoramento...")

    while not encerrar_app.is_set():
        try:
            if not monitoramento_ativo.is_set():
                time.sleep(1)
                continue

            with DATA_LOCK:
                data_snapshot = load_data()

            now = datetime.now()
            now_str = now.strftime(DATE_FORMAT)

            if not data_snapshot:
                time.sleep(2)
                continue

            for placa, info in data_snapshot.items():
                if encerrar_app.is_set():
                    break

                inicio_placa = datetime.now()
                hora_str = inicio_placa.strftime("%H:%M:%S")

                gui_log(f"[{hora_str}] Iniciando verificação da placa {placa}")
                write_log(f"Iniciando verificação da placa {placa}")

                destino = info.get("destino")
                descricao = info.get("descricao", "")

                if not info.get("notified", False):
                    message = f"Placa {placa} adicionada ao fluxo de monitoramento."
                    if destino:
                        send_alert(destino, message)

                    update_placa_info(placa, notified=True, last_checked=now_str)

                    fim_placa = datetime.now()
                    tempo_total = (fim_placa - inicio_placa).total_seconds()
                    write_log(f"Tempo total da verificação da placa {placa}: {tempo_total:.2f}s")
                    gui_log(f"[{fim_placa.strftime('%H:%M:%S')}] Placa {placa} inicializada no monitoramento.")
                    continue

                eventos = gerar_evento_demo(placa)

                if eventos:
                    for evento in eventos:
                        mensagem = format_message(evento, descricao)
                        if destino:
                            send_alert(destino, mensagem)
                        gui_log(
                            f"[{datetime.now().strftime('%H:%M:%S')}] "
                            f"NOVO EVENTO para placa {placa} - Data/Hora: {evento['Data/Hora']} - "
                            f"Local: {evento['Local']} (alerta gerado)"
                        )

                    update_placa_info(placa, last_checked=agora_str())
                    time.sleep(1)
                else:
                    gui_log(f"[{datetime.now().strftime('%H:%M:%S')}] Nenhum evento novo para a placa {placa}.")
                    update_placa_info(placa, last_checked=agora_str())

                fim_placa = datetime.now()
                tempo_total = (fim_placa - inicio_placa).total_seconds()
                write_log(f"Tempo total da verificação da placa {placa}: {tempo_total:.2f}s")

                time.sleep(1)

            time.sleep(1)

        except Exception as e:
            gui_log(f"Erro inesperado no monitoramento: {e}. Reiniciando ciclo em 3 segundos...")
            time.sleep(3)

# ============================
# GUI
# ============================

def build_gui():
    """
    Monta a janela Tkinter mantendo o visual premium escuro.
    """
    global root, status_text
    global entry_placa, entry_destino, entry_descricao, CONFIG

    load_config()

    root = tk.Tk()
    root.title("Vehicle Alert Monitor")
    root.configure(bg="#050608")
    root.state("zoomed")

    try:
        ico_path = resource_path("vehicle-alert-monitor.ico")
        if os.path.exists(ico_path):
            root.iconbitmap(ico_path)
    except Exception:
        pass

    main_frame = tk.Frame(root, bg="#050608")
    main_frame.pack(fill="both", expand=True)

    # HEADER
    header = tk.Frame(main_frame, bg="#111827", padx=20, pady=12)
    header.pack(fill="x", side="top")

    title_box = tk.Frame(header, bg="#111827")
    title_box.pack(side="left", anchor="w")

    tk.Label(
        title_box,
        text="Vehicle Alert Monitor",
        font=("Segoe UI Semibold", 20, "bold"),
        bg="#111827",
        fg="#22c55e"
    ).pack(anchor="w")

    tk.Label(
        title_box,
        text="Sistema desktop para monitoramento de eventos veiculares e alertas em tempo real",
        font=("Segoe UI", 10),
        bg="#111827",
        fg="#9ca3af"
    ).pack(anchor="w")

    # CONTEÚDO PRINCIPAL
    content = tk.Frame(main_frame, bg="#050608", padx=16, pady=16)
    content.pack(fill="both", expand=True)

    left_col = tk.Frame(content, bg="#050608")
    left_col.pack(side="left", fill="y", padx=(0, 8))

    right_col = tk.Frame(content, bg="#050608")
    right_col.pack(side="left", fill="both", expand=True, padx=(8, 0))

    # CARD CADASTRO
    card_cadastro = tk.Frame(
        left_col,
        bg="#111111",
        bd=0,
        highlightthickness=1,
        highlightbackground="#1f2933"
    )
    card_cadastro.pack(fill="x", pady=(0, 12))

    header_card = tk.Frame(card_cadastro, bg="#111111")
    header_card.pack(fill="x", padx=14, pady=(12, 4))

    tk.Label(
        header_card,
        text="Cadastro de veículos",
        font=("Segoe UI Semibold", 11, "bold"),
        bg="#111111",
        fg="#e5e7eb"
    ).pack(anchor="w")

    tk.Label(
        header_card,
        text="Cadastre ou atualize placas para iniciar o monitoramento automático.",
        font=("Segoe UI", 9),
        bg="#111111",
        fg="#9ca3af",
        wraplength=260,
        justify="left"
    ).pack(anchor="w", pady=(0, 4))

    form_frame = tk.Frame(card_cadastro, bg="#111111")
    form_frame.pack(fill="x", padx=14, pady=(4, 12))

    label_kwargs = dict(bg="#111111", fg="#e5e7eb", font=("Segoe UI", 9))

    tk.Label(form_frame, text="Placa do veículo:", **label_kwargs).grid(
        row=0, column=0, sticky="w"
    )
    entry_placa = tk.Entry(
        form_frame,
        font=("Consolas", 11),
        width=18,
        relief="flat",
        bg="#020617",
        fg="#f9fafb",
        insertbackground="#f9fafb"
    )
    entry_placa.grid(row=1, column=0, sticky="we", pady=(2, 8))

    tk.Label(form_frame, text="Destino do alerta:", **label_kwargs).grid(
        row=2, column=0, sticky="w"
    )
    entry_destino = tk.Entry(
        form_frame,
        font=("Consolas", 9),
        width=30,
        relief="flat",
        bg="#020617",
        fg="#f9fafb",
        insertbackground="#f9fafb"
    )
    entry_destino.grid(row=3, column=0, sticky="we", pady=(2, 8))

    last_destination = CONFIG.get("last_destination")
    if last_destination:
        entry_destino.insert(0, last_destination)

    tk.Label(form_frame, text="Descrição da placa (opcional):", **label_kwargs).grid(
        row=4, column=0, sticky="w"
    )
    entry_descricao = tk.Entry(
        form_frame,
        font=("Segoe UI", 10),
        width=30,
        relief="flat",
        bg="#020617",
        fg="#f9fafb",
        insertbackground="#f9fafb"
    )
    entry_descricao.grid(row=5, column=0, sticky="we", pady=(2, 10))

    btns_frame = tk.Frame(form_frame, bg="#111111")
    btns_frame.grid(row=6, column=0, sticky="we", pady=(4, 2))

    tk.Button(
        btns_frame,
        text="Cadastrar / Atualizar",
        font=("Segoe UI Semibold", 9),
        bg="#22c55e",
        fg="black",
        activebackground="#16a34a",
        activeforeground="black",
        relief="flat",
        cursor="hand2",
        padx=10,
        pady=4,
        command=start_registration
    ).pack(side="left", padx=(0, 6))

    tk.Button(
        btns_frame,
        text="Remover placa",
        font=("Segoe UI Semibold", 9),
        bg="#ef4444",
        fg="black",
        activebackground="#dc2626",
        activeforeground="black",
        relief="flat",
        cursor="hand2",
        padx=10,
        pady=4,
        command=remove_placa
    ).pack(side="left")

    tk.Label(
        form_frame,
        text="Dica: o destino do alerta fica salvo localmente para agilizar novos cadastros.",
        font=("Segoe UI", 8),
        bg="#111111",
        fg="#6b7280",
        justify="left",
        wraplength=260
    ).grid(row=7, column=0, sticky="w", pady=(6, 0))

    # CARD CONTROLES
    card_controles = tk.Frame(
        left_col,
        bg="#111111",
        bd=0,
        highlightthickness=1,
        highlightbackground="#1f2933"
    )
    card_controles.pack(fill="x", pady=(0, 12))

    tk.Label(
        card_controles,
        text="Controles do sistema",
        font=("Segoe UI Semibold", 10, "bold"),
        bg="#111111",
        fg="#e5e7eb"
    ).pack(anchor="w", padx=14, pady=(10, 0))

    tk.Label(
        card_controles,
        text=(
            "• Iniciar ativa o loop de monitoramento\n"
            "• Pausar interrompe temporariamente as verificações\n"
            "• O sistema mantém estado local e log de atividades"
        ),
        font=("Segoe UI", 8),
        bg="#111111",
        fg="#9ca3af",
        justify="left",
        wraplength=260
    ).pack(anchor="w", padx=14, pady=(4, 10))

    ctrl_btns = tk.Frame(card_controles, bg="#111111")
    ctrl_btns.pack(anchor="w", padx=14, pady=(0, 12))

    tk.Button(
        ctrl_btns,
        text="Iniciar monitoramento",
        font=("Segoe UI Semibold", 9),
        bg="#3b82f6",
        fg="white",
        activebackground="#2563eb",
        activeforeground="white",
        relief="flat",
        cursor="hand2",
        padx=10,
        pady=4,
        command=iniciar_monitoramento
    ).pack(side="left", padx=(0, 6))

    tk.Button(
        ctrl_btns,
        text="Pausar monitoramento",
        font=("Segoe UI Semibold", 9),
        bg="#f59e0b",
        fg="black",
        activebackground="#d97706",
        activeforeground="black",
        relief="flat",
        cursor="hand2",
        padx=10,
        pady=4,
        command=pausar_monitoramento
    ).pack(side="left")

    # CARD STATUS
    card_status = tk.Frame(
        left_col,
        bg="#111111",
        bd=0,
        highlightthickness=1,
        highlightbackground="#1f2933"
    )
    card_status.pack(fill="x", pady=(0, 12))

    tk.Label(
        card_status,
        text="Status do sistema",
        font=("Segoe UI Semibold", 10, "bold"),
        bg="#111111",
        fg="#e5e7eb"
    ).pack(anchor="w", padx=14, pady=(10, 0))

    tk.Label(
        card_status,
        text=(
            "• Versão demonstrativa ativada\n"
            "• O monitoramento roda em segundo plano\n"
            "• A geração de eventos é simulada para fins de portfólio"
        ),
        font=("Segoe UI", 8),
        bg="#111111",
        fg="#9ca3af",
        justify="left",
        wraplength=260
    ).pack(anchor="w", padx=14, pady=(4, 10))

    # ASSINATURA
    signature_label = tk.Label(
        left_col,
        text="© 2026 Vehicle Alert Monitor — desenvolvido por Braian Rodrigues",
        font=("Segoe UI", 9),
        bg="#050608",
        fg="#9ca3af",
        anchor="w",
        pady=10
    )
    signature_label.pack(side="bottom", anchor="w", padx=4)

    # COLUNA DIREITA – LOG
    card_log = tk.Frame(
        right_col,
        bg="#111111",
        bd=0,
        highlightthickness=1,
        highlightbackground="#1f2933"
    )
    card_log.pack(fill="both", expand=True)

    log_header = tk.Frame(card_log, bg="#111111")
    log_header.pack(fill="x", padx=14, pady=(10, 4))

    tk.Label(
        log_header,
        text="Monitoramento em tempo real",
        font=("Segoe UI Semibold", 11, "bold"),
        bg="#111111",
        fg="#e5e7eb"
    ).pack(anchor="w")

    tk.Label(
        log_header,
        text="Verificações de placas, eventos gerados, alertas e atividade geral do sistema.",
        font=("Segoe UI", 9),
        bg="#111111",
        fg="#9ca3af"
    ).pack(anchor="w", pady=(0, 2))

    status_text_local = ScrolledText(
        card_log,
        width=70,
        height=15,
        state=tk.DISABLED,
        bg="#020617",
        fg="#f9fafb",
        font=("Consolas", 10),
        insertbackground="#f9fafb",
        relief="flat"
    )
    status_text_local.pack(fill="both", expand=True, padx=14, pady=(4, 12))

    status_text = status_text_local

    return root

# ============================
# MAIN
# ============================

if __name__ == "__main__":
    app = build_gui()

    worker = threading.Thread(target=monitor_placas, daemon=True)
    worker.start()

    gui_log("Sistema inicializado com sucesso.")
    gui_log("Cadastre uma ou mais placas e clique em 'Iniciar monitoramento' para começar.")

    app.mainloop()