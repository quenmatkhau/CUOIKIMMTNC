#!/usr/bin/env python3
"""
Threshold-based Load Balancer for Mininet.
Monitors TX/RX on Core Router via iptables. Switches traffic to Server 2 when threshold is exceeded.
Implements Anti-Flapping logic (Hysteresis and Delay).
"""
import time
import subprocess

THRESHOLD_MBPS = 20.0  # 20 Mbps threshold for easier testing
CHECK_INTERVAL = 2  # seconds
ANTI_FLAPPING_DELAY = 10  # seconds to wait before allowing another switch
SERVER1_IP = '172.16.1.10'
SERVER2_IP = '172.16.1.20'
PUBLIC_IP = '203.0.113.100'

def setup_accounting():
    # Add dummy rules for byte counting in FORWARD chain (if not exists)
    try:
        subprocess.run(['iptables', '-C', 'FORWARD', '-d', SERVER1_IP], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        subprocess.run(['iptables', '-I', 'FORWARD', '1', '-d', SERVER1_IP])
    try:
        subprocess.run(['iptables', '-C', 'FORWARD', '-d', SERVER2_IP], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        subprocess.run(['iptables', '-I', 'FORWARD', '2', '-d', SERVER2_IP])

def get_server_load(server_ip):
    try:
        out = subprocess.check_output(['iptables', '-L', 'FORWARD', '-v', '-n', '-x']).decode('utf-8')
        for line in out.split('\n'):
            if server_ip in line:
                parts = line.split()
                # When there is no target, 'destination' is the last element. 'bytes' is always parts[1].
                if len(parts) >= 8 and parts[-1] == server_ip:
                    return int(parts[1])
        return 0
    except Exception as e:
        print(f"Error reading iptables: {e}")
        return 0

def switch_to_server(target_ip):
    # Rule 1 is assumed to be the DNAT rule for PUBLIC_IP (203.0.113.100)
    cmd = [
        'iptables', '-t', 'nat', '-R', 'PREROUTING', '1',
        '-i', 'core-eth4', '-d', PUBLIC_IP,
        '-j', 'DNAT', '--to-destination', target_ip
    ]
    subprocess.run(cmd)

import csv

def main():
    setup_accounting()
    print(f"[*] Starting Load Balancer Monitor for {PUBLIC_IP}...")
    print(f"[*] Threshold: {THRESHOLD_MBPS} Mbps | Anti-flapping: {ANTI_FLAPPING_DELAY}s")
    
    # Setup CSV Logging
    csv_file = open('result/lb_traffic.csv', 'w', newline='')
    csv_writer = csv.writer(csv_file)
    csv_writer.writerow(['timestamp', 'server1_mbps', 'server2_mbps', 'total_mbps', 'active_server', 'event'])
    
    last_bytes_s1 = get_server_load(SERVER1_IP)
    last_bytes_s2 = get_server_load(SERVER2_IP)
    last_switch_time = 0
    current_active = 1

    while True:
        time.sleep(CHECK_INTERVAL)
        cur_s1 = get_server_load(SERVER1_IP)
        cur_s2 = get_server_load(SERVER2_IP)
        
        diff_s1 = max(0, cur_s1 - last_bytes_s1)
        diff_s2 = max(0, cur_s2 - last_bytes_s2)
        
        bps_s1 = (diff_s1 * 8) / CHECK_INTERVAL
        bps_s2 = (diff_s2 * 8) / CHECK_INTERVAL
        
        last_bytes_s1 = cur_s1
        last_bytes_s2 = cur_s2
        
        mbps_s1 = bps_s1 / (1024 * 1024)
        mbps_s2 = bps_s2 / (1024 * 1024)
        total_mbps = mbps_s1 + mbps_s2
        
        print(f"[+] Load | S1: {mbps_s1:.2f} Mbps | S2: {mbps_s2:.2f} Mbps | Total: {total_mbps:.2f} Mbps")

        current_time = time.time()
        event_str = "NORMAL"
        
        # Anti-flapping check
        if current_time - last_switch_time < ANTI_FLAPPING_DELAY:
            print(f"    - Cooling down (Anti-flapping active)...")
            csv_writer.writerow([int(current_time), round(mbps_s1, 2), round(mbps_s2, 2), round(total_mbps, 2), current_active, "COOLDOWN"])
            csv_file.flush()
            continue
            
        # Decision Logic
        if current_active == 1 and mbps_s1 > THRESHOLD_MBPS:
            print(f"    !!! OVERLOAD DETECTED on Server 1 ({mbps_s1:.2f} > {THRESHOLD_MBPS} Mbps) !!!")
            print(f"    -> Switching incoming traffic to Server 2 ({SERVER2_IP})...")
            switch_to_server(SERVER2_IP)
            current_active = 2
            last_switch_time = current_time
            event_str = "SWITCH_TO_S2"
            
        elif current_active == 2 and total_mbps < (THRESHOLD_MBPS * 0.5): # 50% Hysteresis
            print(f"    !!! TOTAL LOAD NORMALIZED ({total_mbps:.2f} < {THRESHOLD_MBPS * 0.5} Mbps) !!!")
            print(f"    -> Switching incoming traffic back to Server 1 ({SERVER1_IP})...")
            switch_to_server(SERVER1_IP)
            current_active = 1
            last_switch_time = current_time
            event_str = "SWITCH_TO_S1"

        csv_writer.writerow([int(current_time), round(mbps_s1, 2), round(mbps_s2, 2), round(total_mbps, 2), current_active, event_str])
        csv_file.flush()

if __name__ == '__main__':
    main()
