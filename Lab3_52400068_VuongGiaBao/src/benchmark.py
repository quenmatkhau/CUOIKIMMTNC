#!/usr/bin/env python3
"""
Benchmark Script to measure Performance Overhead (Throughput/Latency)
with vs. without NAT/ACL in Mininet.
"""

from mininet.log import setLogLevel, info
from mininet.net import Mininet
from mininet.link import TCLink
import os
import time
import re
import importlib.util

# Import topology dynamically to avoid naming issues
spec = importlib.util.spec_from_file_location("topology", "src/topology(1).py")
topology = importlib.util.module_from_spec(spec)
spec.loader.exec_module(topology)

def run_benchmark():
    info("*** Starting topology for Benchmark...\n")
    topology.stop_ospf()
    # Clean up any leftover Mininet state from previous runs
    os.system('mn --clean > /dev/null 2>&1')
    topo = topology.CampusTopo()
    net = Mininet(topo=topo, link=TCLink, controller=None)
    net.start()

    
    topology.setup_ospf(net)
    
    core    = net.get('core')
    it_pc   = net.get('it_pc')
    outside = net.get('outside')
    dist1   = net.get('dist1')
    dist2   = net.get('dist2')



    info("*** Waiting for OSPF convergence (max 45s)...\n")
    for _ in range(15):
        route_out = core.cmd('ip route')
        if '192.168.20.0/24' in route_out:
            info('--- OSPF Converged!\n')
            break
        time.sleep(3)
    else:
        info('--- OSPF did NOT converge! Proceeding anyway...\n')
    
    # Add static routes on outside so it can reply to raw IPs when NAT is OFF
    outside.cmd('ip route add 192.168.0.0/16 via 203.0.113.1')
    outside.cmd('ip route add 172.16.1.0/24 via 203.0.113.1')
    
    # Add static route to outside subnet on dist1 and dist2 so IT_PC can ping outside
    dist1.cmd('ip route add 203.0.113.0/24 via 10.0.0.1')
    dist2.cmd('ip route add 203.0.113.0/24 via 10.0.0.5')
    
    # Ensure ACL and NAT are dropped initially
    core.cmd('./src/acl.sh drop')
    core.cmd('iptables -F')
    core.cmd('iptables -P FORWARD ACCEPT')
    dist1.cmd('iptables -F')
    dist2.cmd('iptables -F')
    core.cmd('iptables -t nat -F')
    
    # Disable rp_filter for all interfaces
    for node in [core, dist1, dist2, outside, it_pc]:
        node.cmd('sysctl -w net.ipv4.conf.all.rp_filter=0')
        node.cmd('sysctl -w net.ipv4.conf.default.rp_filter=0')
    
    info("\n--- [BASELINE] Testing WITHOUT NAT & ACL ---\n")
    
    # Latency Test
    info("Measuring Latency...\n")
    ping_out_base = it_pc.cmd('ping -c 10 203.0.113.10')
    with open('result/debug_ping.log', 'w') as f:
        f.write("--- BASELINE PING OUT ---\n" + ping_out_base)
    base_latency = re.search(r'rtt min/avg/max/mdev = [\d\.]+/([\d\.]+)/', ping_out_base)
    base_lat_val = base_latency.group(1) if base_latency else "N/A"
    
    # Throughput Test
    info("Measuring Throughput...\n")
    outside.cmd('iperf -s -p 5001 &')
    time.sleep(1)
    iperf_out_base = it_pc.cmd('iperf -c 203.0.113.10 -p 5001 -t 5')
    base_tput = re.search(r'([\d\.]+ [KMG]bits/sec)', iperf_out_base)
    base_tput_val = base_tput.group(1) if base_tput else "N/A"
    
    info(f"Baseline -> Latency: {base_lat_val} ms | Throughput: {base_tput_val}\n")
    
    info("\n--- [APPLIED] Testing WITH NAT & ACL ---\n")
    
    # Apply NAT and ACL
    topology.setup_nat(net)
    core.cmd('./src/acl.sh apply')
    
    # Latency Test
    info("Measuring Latency...\n")
    ping_out_app = it_pc.cmd('ping -c 10 203.0.113.10')
    app_latency = re.search(r'rtt min/avg/max/mdev = [\d\.]+/([\d\.]+)/', ping_out_app)
    app_lat_val = app_latency.group(1) if app_latency else "N/A"
    
    # Throughput Test
    info("Measuring Throughput...\n")
    iperf_out_app = it_pc.cmd('iperf -c 203.0.113.10 -p 5001 -t 5')
    app_tput = re.search(r'([\d\.]+ [KMG]bits/sec)', iperf_out_app)
    app_tput_val = app_tput.group(1) if app_tput else "N/A"
    
    outside.cmd('killall -9 iperf')
    
    info(f"Applied -> Latency: {app_lat_val} ms | Throughput: {app_tput_val}\n")
    
    # Write to Log
    result_text = f"""# Performance Overhead Benchmark (NAT & ACL)
Date: {time.strftime('%Y-%m-%d %H:%M:%S')}

## 1. Without NAT & ACL (Baseline)
- Average Latency: {base_lat_val} ms
- Throughput: {base_tput_val}

## 2. With NAT & ACL (Applied)
- Average Latency: {app_lat_val} ms
- Throughput: {app_tput_val}

## 3. Analysis
Latency difference reflects the processing time required for the firewall to inspect packets and iptables to translate addresses. Throughput difference highlights the CPU/bandwidth overhead of NAT/PAT state tracking and ACL rule matching on the core router.
"""
    
    with open('result/performance_overhead.txt', 'w') as f:
        f.write(result_text)
        
    info("\n*** Benchmark complete. Results saved to result/performance_overhead.txt\n")
    
    net.stop()
    topology.stop_ospf()

if __name__ == '__main__':
    setLogLevel('info')
    run_benchmark()
