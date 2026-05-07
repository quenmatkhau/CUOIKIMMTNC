#!/usr/bin/env python3
"""
Generate a Matplotlib Line Chart from load balancer CSV data.
Shows traffic on Server 1 and Server 2, and indicates redirection events.
"""
import csv
import matplotlib.pyplot as plt
import os
import sys

def generate_chart():
    csv_file = 'result/lb_traffic.csv'
    if not os.path.exists(csv_file):
        print(f"Error: {csv_file} does not exist. Please run the load balancer and generate traffic first.")
        sys.exit(1)

    time_sec = []
    server1_mbps = []
    server2_mbps = []
    total_mbps = []
    events_s2 = []
    events_s1 = []

    try:
        with open(csv_file, 'r') as f:
            reader = csv.DictReader(f)
            start_time = None
            for row in reader:
                ts = int(row['timestamp'])
                if start_time is None:
                    start_time = ts
                
                t_sec = ts - start_time
                time_sec.append(t_sec)
                server1_mbps.append(float(row['server1_mbps']))
                server2_mbps.append(float(row['server2_mbps']))
                total_mbps.append(float(row['total_mbps']))
                
                if row['event'] == 'SWITCH_TO_S2':
                    events_s2.append(t_sec)
                elif row['event'] == 'SWITCH_TO_S1':
                    events_s1.append(t_sec)
                    
    except Exception as e:
        print(f"Error reading CSV: {e}")
        sys.exit(1)

    if not time_sec:
        print("CSV file is empty.")
        sys.exit(1)

    plt.figure(figsize=(12, 6))

    # Plot Server 1 and Server 2 Load
    plt.plot(time_sec, server1_mbps, label='Server 1 (Active)', color='blue', linewidth=2)
    plt.plot(time_sec, server2_mbps, label='Server 2 (Backup)', color='orange', linewidth=2)
    plt.plot(time_sec, total_mbps, label='Total Load', color='gray', linestyle='--', alpha=0.5)

    # Plot Threshold Line
    threshold = 20.0 # From load_balancer.py
    plt.axhline(y=threshold, color='red', linestyle=':', label='Threshold (20 Mbps)')

    # Mark Events
    for t in events_s2:
        plt.axvline(x=t, color='purple', linestyle='--', alpha=0.7)
        plt.text(t + 1, threshold + 5, 'Switch to S2', color='purple', rotation=90)

    for t in events_s1:
        plt.axvline(x=t, color='green', linestyle='--', alpha=0.7)
        plt.text(t + 1, threshold - 5, 'Switch to S1', color='green', rotation=90)

    plt.title('Dynamic Load Balancing: Traffic Redirection Over Time', fontsize=16)
    plt.xlabel('Time (seconds)', fontsize=12)
    plt.ylabel('Bandwidth (Mbps)', fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.legend(loc='upper right')
    plt.tight_layout()

    output_img = 'result/load_balancer_chart.png'
    plt.savefig(output_img, dpi=300)
    print(f"Chart generated successfully: {output_img}")

if __name__ == '__main__':
    generate_chart()
