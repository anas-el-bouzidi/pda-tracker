#!/usr/bin/env python3
"""View PDA Tracking Logs"""

import sqlite3
import sys

DB_FILE = "pda_tracking.db"

def view_logs(limit=20):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, timestamp, zone_id, rssi, device_name 
        FROM tracking_log 
        ORDER BY id DESC 
        LIMIT ?
    """, (limit,))
    
    rows = cursor.fetchall()
    
    print(f"\n=== {len(rows)} DERNIERS LOGS ===\n")
    print(f"{'ID':<5} {'TIMESTAMP':<20} {'ZONE':<6} {'RSSI':<8} {'DEVICE'}")
    print("-" * 70)
    
    for row in rows:
        print(f"{row[0]:<5} {row[1]:<20} {row[2]:<6} {row[3]:<8} {row[4]}")
    
    conn.close()
    return rows

def view_stats():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT device_name, COUNT(*) as sightings, AVG(rssi) as avg_rssi, MIN(rssi) as closest
        FROM tracking_log
        GROUP BY device_name
    """)
    
    print("\n=== STATISTIQUES PAR PDA ===\n")
    for row in cursor.fetchall():
        print(f"PDA: {row[0]}")
        print(f"  Détections: {row[1]}")
        print(f"  RSSI moyen: {row[2]:.1f} dBm")
        print(f"  Plus proche: {row[3]} dBm")
        print()
    
    conn.close()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        view_stats()
    else:
        limit = int(sys.argv[1]) if len(sys.argv) > 1 else 20
        view_logs(limit)