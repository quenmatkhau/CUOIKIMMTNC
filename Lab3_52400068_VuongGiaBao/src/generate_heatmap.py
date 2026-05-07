#!/usr/bin/env python3
"""
Phase 4: Threat Intelligence Heatmap Generator
Reads kernel logs (dmesg) to find iptables ACL_DROP events,
extracts Attacker IPs and Target Ports, and generates a Heatmap.
"""

import subprocess
import re
import matplotlib.pyplot as plt
import os
from datetime import datetime


def port_sort(p):
    """Sort key for port values: numeric ports first, string protocols last."""
    try:
        return int(p)
    except ValueError:
        return 999999  # Put string protocols (like ICMP) at the end


def generate_heatmap():
    print("[*] Parsing dmesg logs for ACL drops...")
    try:
        result = subprocess.run(
            ['sudo', 'dmesg'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        # Check for permission errors or command failure
        if result.returncode != 0:
            err_msg = result.stderr.decode('utf-8', errors='ignore').strip()
            print(f"[-] dmesg failed (return code {result.returncode}): {err_msg}")
            return
        logs = result.stdout.decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"[-] Error running dmesg: {e}")
        return

    drop_data = {}  # (SRC_IP, PORT): count
    src_ips = set()
    ports = set()

    for line in logs.split('\n'):
        if 'ACL_DROP' in line:
            src_match = re.search(r'SRC=([0-9\.]+)', line)
            dpt_match = re.search(r'DPT=([0-9]+)', line)
            proto_match = re.search(r'PROTO=([A-Z]+)', line)

            if src_match:
                src_ip = src_match.group(1)
                # DPT (Destination Port) or Protocol (ICMP)
                port = (
                    dpt_match.group(1) if dpt_match
                    else proto_match.group(1) if proto_match
                    else 'Unknown'
                )

                src_ips.add(src_ip)
                ports.add(port)

                key = (src_ip, port)
                drop_data[key] = drop_data.get(key, 0) + 1

    if not drop_data:
        print("[-] No ACL DROP logs found. Please run the attack simulation from Mininet first!")
        return

    src_ips = sorted(list(src_ips))
    ports = sorted(list(ports), key=port_sort)

    matrix = []
    max_val = 0
    for ip in src_ips:
        row = []
        for port in ports:
            val = drop_data.get((ip, port), 0)
            row.append(val)
            if val > max_val:
                max_val = val
        matrix.append(row)

    print(f"[*] Found {len(src_ips)} Attacker IPs and {len(ports)} targeted Ports/Protocols.")

    # Generate Heatmap
    fig, ax = plt.subplots(figsize=(12, 6))
    cax = ax.imshow(matrix, cmap='YlOrRd', aspect='auto')

    ax.set_xticks(range(len(ports)))
    ax.set_yticks(range(len(src_ips)))
    ax.set_xticklabels([str(p) for p in ports])
    ax.set_yticklabels(src_ips)

    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

    # Annotate cells with text
    threshold = max_val / 2
    for i in range(len(src_ips)):
        for j in range(len(ports)):
            if matrix[i][j] > 0:
                color = "white" if matrix[i][j] > threshold else "black"
                ax.text(j, i, matrix[i][j], ha="center", va="center", color=color, fontweight='bold')

    ax.set_title("Threat Intelligence Heatmap: Blocked Attack Vectors (IP vs Port)", fontsize=16)
    ax.set_xlabel("Target Port / Protocol", fontsize=12, fontweight='bold')
    ax.set_ylabel("Attacker Source IP", fontsize=12, fontweight='bold')

    fig.colorbar(cax, label="Number of Dropped Packets")
    fig.tight_layout()

    # Use script-relative output directory to avoid path issues when running from different cwd
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, 'result')
    os.makedirs(out_dir, exist_ok=True)

    # Add timestamp to filename to avoid silently overwriting previous results
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    out_file = os.path.join(out_dir, f'threat_heatmap_{ts}.png')

    plt.savefig(out_file, dpi=300)
    plt.close(fig)  # Release memory

    print(f"[+] Heatmap successfully generated at {out_file}")


if __name__ == '__main__':
    generate_heatmap()
