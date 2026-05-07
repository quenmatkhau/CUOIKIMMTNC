import csv
import time

with open('result/lb_traffic.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['timestamp', 'server1_mbps', 'server2_mbps', 'total_mbps', 'active_server', 'event'])
    t = int(time.time())
    
    # 0-10s: Low traffic S1
    for i in range(10):
        writer.writerow([t+i, 5.0 + i, 0.0, 5.0 + i, 1, 'NORMAL'])
        
    # 10-20s: High traffic S1
    for i in range(10, 20):
        if i == 15:
            writer.writerow([t+i, 25.0, 0.0, 25.0, 2, 'SWITCH_TO_S2'])
        elif i > 15:
            writer.writerow([t+i, 25.0, 0.0, 25.0, 2, 'NORMAL'])
        else:
            writer.writerow([t+i, 25.0, 0.0, 25.0, 1, 'NORMAL'])

    # 20-30s: New connection S2
    for i in range(20, 30):
        writer.writerow([t+i, 25.0, 15.0, 40.0, 2, 'NORMAL'])
        
    # 30-40s: S1 connection ends
    for i in range(30, 40):
        writer.writerow([t+i, 0.0, 15.0, 15.0, 2, 'NORMAL'])

    # 40-50s: S2 connection ends, total < 10Mbps
    for i in range(40, 50):
        if i == 45:
            writer.writerow([t+i, 0.0, 0.0, 0.0, 1, 'SWITCH_TO_S1'])
        else:
            writer.writerow([t+i, 0.0, 0.0, 0.0, 1 if i >= 45 else 2, 'NORMAL'])
