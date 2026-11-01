#!/usr/bin/env python3
"""
PDA Tracking System - Premium Dashboard
Beautiful real-time monitoring with logs + CSV export
"""

import serial
import serial.tools.list_ports
import sqlite3
import json
import time
import os
import csv
from datetime import datetime

# ==================== CONFIGURATION ====================
SERIAL_PORT = "COM7"
BAUD_RATE = 115200
DB_FILE = "pda_tracking.db"
CSV_FILE = "pda_tracking_log.csv"

# ==================== COLORS ====================
class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BG_BLUE = "\033[44m"
    BG_GREEN = "\033[42m"
    BG_RED = "\033[41m"

# ==================== DATABASE ====================
def init_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tracking_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            zone_id INTEGER,
            rssi INTEGER,
            device_name TEXT
        )
    """)
    conn.commit()
    return conn

# ==================== CSV EXPORT ====================
def init_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp', 'Zone', 'RSSI', 'Device Name'])
    return CSV_FILE

def save_to_csv(zone, pdas):
    with open(CSV_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        for pda in pdas:
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                zone,
                pda.get("rssi", -100),
                pda.get("name", "Inconnu")
            ])

# ==================== EXPORT DATABASE TO CSV ====================
def export_db_to_csv():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tracking_log")
    rows = cursor.fetchall()
    
    export_file = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    with open(export_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['ID', 'Timestamp', 'Zone', 'RSSI', 'Device Name'])
        writer.writerows(rows)
    
    conn.close()
    return export_file

# ==================== PROXIMITY ====================
def get_proximity(rssi):
    if rssi > -45:
        return "TRES PROCHE", C.RED, "🔥"
    elif rssi > -60:
        return "PROCHE", C.YELLOW, "🟡"
    elif rssi > -75:
        return "A PROXIMITE", C.BLUE, "🔵"
    else:
        return "DETECTE", C.GREEN, "⚪"

def get_signal_bar(rssi):
    bar_len = int(((rssi + 100) / 70) * 35)
    bar_len = max(1, min(35, bar_len))
    
    if rssi > -45:
        color = C.RED
    elif rssi > -60:
        color = C.YELLOW
    elif rssi > -75:
        color = C.BLUE
    else:
        color = C.GREEN
    
    bar = color + "█" * bar_len + C.DIM + "░" * (35 - bar_len) + C.RESET
    return bar

# ==================== DASHBOARD ====================
def display_dashboard(data, packet_count, log_lines):
    os.system('cls' if os.name == 'nt' else 'clear')
    
    zone = data.get("zone", 0)
    count = data.get("count", 0)
    pdas = data.get("pdas", [])
    now = datetime.now().strftime("%H:%M:%S")
    
    # HEADER
    print(f"{C.BOLD}{C.BG_BLUE}{C.WHITE}╔══════════════════════════════════════════════════════════════════════╗{C.RESET}")
    print(f"{C.BOLD}{C.BG_BLUE}{C.WHITE}║              📡 PDA TRACKING SYSTEM - MONITEUR EN DIRECT              ║{C.RESET}")
    print(f"{C.BOLD}{C.BG_BLUE}{C.WHITE}╚══════════════════════════════════════════════════════════════════════╝{C.RESET}")
    
    # STATUS LINE
    status_color = C.GREEN if count > 0 else C.RED
    print(f"\n  {C.CYAN}⏱ {now}{C.RESET}   {C.MAGENTA}📍 Zone {zone}{C.RESET}   {C.YELLOW}📦 Paquets: {packet_count}{C.RESET}   {status_color}🔍 PDAs: {count}{C.RESET}")
    print(f"  {C.DIM}📄 CSV: {CSV_FILE}{C.RESET}\n")
    
    # TABLE
    print(f"{C.BOLD}{C.WHITE}  ┌────────────────────────────────────────────────────────────────────────┐{C.RESET}")
    print(f"{C.BOLD}{C.WHITE}  │ {'PDA':<25} │ {'RSSI':>7} │ {'SIGNAL':<37} │ {'STATUT':<12} │{C.RESET}")
    print(f"{C.BOLD}{C.WHITE}  ├────────────────────────────────────────────────────────────────────────┤{C.RESET}")
    
    if pdas:
        pdas.sort(key=lambda x: x.get("rssi", -100), reverse=True)
        for pda in pdas:
            name = pda.get("name", "Inconnu")[:25]
            rssi = pda.get("rssi", -100)
            proximity, color, icon = get_proximity(rssi)
            bar = get_signal_bar(rssi)
            
            print(f"{C.WHITE}  │ {C.BOLD}{name:<25}{C.RESET} {C.WHITE}│ {color}{rssi:>6} dBm{C.RESET} {C.WHITE}│ {bar} {C.WHITE}│ {color}{icon} {proximity:<10}{C.RESET}{C.WHITE} │{C.RESET}")
    else:
        print(f"{C.WHITE}  │{C.DIM}  Aucun PDA détecté...{C.RESET}{' ' * 48}{C.WHITE}│{C.RESET}")
    
    print(f"{C.BOLD}{C.WHITE}  └────────────────────────────────────────────────────────────────────────┘{C.RESET}")
    
    # LOGS
    print(f"\n{C.BOLD}{C.MAGENTA}  ┌─ JOURNAL D'ACTIVITÉ {'─'*47}┐{C.RESET}")
    for log in log_lines[-6:]:
        print(f"{C.RESET}  {C.DIM}{log['time']}{C.RESET} │ {log['msg']}")
    print(f"{C.BOLD}{C.MAGENTA}  └{'─'*66}┘{C.RESET}")
    
    # FOOTER
    print(f"\n  {C.DIM}[Ctrl+C pour arrêter]  •  [E] Exporter CSV  •  Base: {DB_FILE}{C.RESET}")

# ==================== LOG ====================
def add_log(log_lines, msg):
    log_lines.append({
        "time": datetime.now().strftime("%H:%M:%S"),
        "msg": msg
    })
    if len(log_lines) > 20:
        log_lines.pop(0)
    return log_lines

# ==================== MAIN ====================
def main():
    # Banner
    print(f"{C.BOLD}{C.GREEN}")
    print("╔══════════════════════════════════════════════════════════╗")
    print("║         PDA TRACKING SYSTEM - DÉMARRAGE                  ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(C.RESET)
    
    # Database
    db_conn = init_database()
    print(f"✅ Base de données prête: {DB_FILE}")
    
    # CSV
    init_csv()
    print(f"✅ Fichier CSV prêt: {CSV_FILE}")
    
    # Serial
    ports = list(serial.tools.list_ports.comports())
    print(f"🔌 Ports disponibles: {', '.join([p.device for p in ports])}")
    
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"✅ Connecté au Hub sur {SERIAL_PORT}")
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return
    
    packet_count = 0
    log_lines = []
    latest_data = {"zone": 0, "count": 0, "pdas": []}
    
    print(f"\n{C.CYAN}📡 En écoute...{C.RESET}")
    print(f"{C.DIM}   Les données sont enregistrées en temps réel dans CSV et SQLite{C.RESET}\n")
    time.sleep(1)
    
    try:
        while True:
            if ser.in_waiting:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                if line.startswith("{"):
                    try:
                        data = json.loads(line)
                        if data.get("type") == "multi_data":
                            packet_count += 1
                            latest_data = data
                            
                            # Save to DB
                            cursor = db_conn.cursor()
                            for pda in data.get("pdas", []):
                                cursor.execute("INSERT INTO tracking_log (zone_id, rssi, device_name) VALUES (?, ?, ?)",
                                    (data.get("zone", 0), pda.get("rssi", -100), pda.get("name", "Inconnu")))
                            db_conn.commit()
                            
                            # Save to CSV
                            save_to_csv(data.get("zone", 0), data.get("pdas", []))
                            
                            # Add log
                            if data.get("count", 0) > 0:
                                for pda in data.get("pdas", []):
                                    add_log(log_lines, f"{C.GREEN}✅ {pda['name']} détecté à {pda['rssi']} dBm{C.RESET}")
                            else:
                                add_log(log_lines, f"{C.RED}❌ Aucun PDA dans cette zone{C.RESET}")
                            
                            # Display
                            display_dashboard(latest_data, packet_count, log_lines)
                    except json.JSONDecodeError:
                        pass
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print(f"\n\n{C.YELLOW}{C.BOLD}🛑 Arrêt du système{C.RESET}")
        print(f"   Paquets reçus: {packet_count}")
        print(f"   Base de données: {DB_FILE}")
        print(f"   Fichier CSV: {CSV_FILE}")
        
        # Ask to export
        choice = input(f"\n   {C.CYAN}Exporter la base de données en CSV? (o/n): {C.RESET}")
        if choice.lower() == 'o':
            export_file = export_db_to_csv()
            print(f"   {C.GREEN}✅ Exporté vers: {export_file}{C.RESET}")
        
    finally:
        ser.close()
        db_conn.close()
        print(f"{C.GREEN}   Au revoir!{C.RESET}\n")

if __name__ == "__main__":
    main()