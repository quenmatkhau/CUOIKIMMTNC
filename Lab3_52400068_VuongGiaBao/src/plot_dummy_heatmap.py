#!/usr/bin/env python3
import matplotlib.pyplot as plt
import os

def generate_heatmap():
    src_ips = ['192.168.10.10', '203.0.113.10']
    ports = ['21', '22', '25', '3306', '8080', 'ICMP']
    
    matrix = [
        [0, 0, 0, 0, 0, 5], # HR_PC blocked on ICMP
        [1, 1, 1, 1, 1, 0]  # Outside blocked on these ports
    ]
    max_val = 5

    fig, ax = plt.subplots(figsize=(10, 5))
    cax = ax.imshow(matrix, cmap='YlOrRd', aspect='auto')

    ax.set_xticks(range(len(ports)))
    ax.set_yticks(range(len(src_ips)))
    ax.set_xticklabels(ports)
    ax.set_yticklabels(src_ips)
    
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

    for i in range(len(src_ips)):
        for j in range(len(ports)):
            if matrix[i][j] > 0:
                color = "white" if matrix[i][j] > max_val/2 else "black"
                ax.text(j, i, matrix[i][j], ha="center", va="center", color=color, fontweight='bold')

    ax.set_title("Threat Intelligence Heatmap: Blocked Attack Vectors", fontsize=16)
    ax.set_xlabel("Target Port / Protocol", fontsize=12, fontweight='bold')
    ax.set_ylabel("Attacker Source IP", fontsize=12, fontweight='bold')
    
    fig.colorbar(cax, label="Number of Dropped Packets")
    fig.tight_layout()
    
    os.makedirs('result', exist_ok=True)
    out_file = 'result/threat_heatmap.png'
    plt.savefig(out_file, dpi=300)

if __name__ == '__main__':
    generate_heatmap()
