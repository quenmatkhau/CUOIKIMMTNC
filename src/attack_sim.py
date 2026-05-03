#!/usr/bin/env python3
"""
Phase 4: Attack Simulation (Port Scan & Ping Sweep)
Run this script from the 'outside' node or 'hr_pc' to simulate malicious traffic
that will be blocked and logged by the ACLs.
"""

import socket
import time
import subprocess
import sys

def port_scan(target_ip):
    print(f"[*] Starting Stealth Port Scan on {target_ip}...")
    # Quét các port nhạy cảm (SSH, Telnet, SMTP, DNS, MySQL)
    # Các port này không được cấu hình ACCEPT trong acl.sh nên sẽ bị DROP và LOG
    ports_to_scan = [21, 22, 23, 25, 53, 110, 135, 139, 445, 1433, 3306, 3389, 8080]
    
    for port in ports_to_scan:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.2)
            result = s.connect_ex((target_ip, port))
            s.close()
            # Mọi nỗ lực kết nối sẽ bị DROP -> Ghi vào Syslog/dmesg
        except Exception:
            pass
        time.sleep(0.1) # Tạo độ trễ ngẫu nhiên

def ping_sweep(subnet_prefix):
    print(f"[*] Starting Ping Sweep on subnet {subnet_prefix}.0/24...")
    for i in range(1, 15):
        ip = f"{subnet_prefix}.{i}"
        subprocess.run(['ping', '-c', '1', '-W', '1', ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.05)

if __name__ == '__main__':
    print("=== Threat Simulation Tool ===")
    target = '203.0.113.100' # DMZ Public IP Server 1
    target2 = '203.0.113.200' # DMZ Public IP Server 2
    
    port_scan(target)
    port_scan(target2)
    
    print("[*] Simulating Internal Lateral Movement (HR to DMZ)...")
    # Tự động ping để tạo log chặn HR -> DMZ nếu chạy từ hr_pc
    subprocess.run(['ping', '-c', '5', '-W', '1', '172.16.1.10'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    print("[+] Attack simulation complete. Check syslog/dmesg for ACL DROP logs.")
