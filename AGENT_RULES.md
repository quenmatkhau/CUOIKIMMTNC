# Agent Rules for Project: Campus 3-Layer Network (Mininet/FRRouting)

## 1. Project Overview
This project simulates a Campus 3-Layer Network (Core - Distribution - Access) with a DMZ using Mininet and FRRouting (OSPF).
Key features include OSPF routing, NAT/PAT, ACLs/Firewalls, and threshold-based load balancing using Python.

## 2. Directory Structure Conventions
- `/src/`: All Python scripts (Mininet topology, load balancing loop, monitoring, etc.) and shell scripts (acl.sh).
- `/report/`: LaTeX files for the final report.
- `/logs/` or `/output/`: Any generated PCAP files, syslogs, Matplotlib charts, or heatmaps.

## 3. Technology Stack & Rules
- **Mininet**: Used for topology creation. Must define Core, Distribution, Access layers + DMZ.
- **Routing**: OSPF must be used (via FRRouting/Quagga). Show route convergence and redundant links (HA).
- **NAT**: PAT (Overload) for inside hosts. Static NAT for DMZ servers.
- **Security (ACL)**: `acl.sh` script to apply/drop rules. Standard ACLs near destinations, Extended ACLs near sources. Block all ports except 80/443 for DMZ.
- **Load Balancing**: Monitor throughput. If Server 1 > 80%, forward to Server 2. If < 20%, revert. MUST implement anti-flapping (hold-down timer, EWMA).
- **Documentation**: Provide detailed logs, latency/throughput comparisons with and without NAT/ACL.

## 4. Quality & Grading Criteria (Must Achieve "Mức 3/4" Level)
- Explain **WHY** we place L3 at Distribution, **WHY** Standard ACL is placed near destination.
- Show High Availability (link down -> convergence time).
- Generate Threat Intelligence Heatmap from ACL drops (simulate Ping sweep/port scan).
- Show Cross-Validation metrics (graphs must align logically with load-balancing events).
- If implementing Mức 4 (Bonus): Use Machine Learning (ARIMA/LSTM) for predictive load balancing, or Dynamic ACL via Python Syslog parsing.

## 5. Agent Instructions
- **Do not overwrite working network configs without backing up.**
- **Always verify network convergence (ping, show ip route) after topology changes.**
- **Code must be well-commented in Vietnamese or English** to explain the design decisions according to the grading criteria.
- **Report updates**: Whenever an experiment is successful, automatically extract logs/graphs and update the LaTeX report in `/report/main.tex`.
- **Git & Change Logging**: The workspace is initialized with Git. Before and after major changes, agents must commit the work. Every significant file change must be explicitly logged in the `/result/changelog.txt` (or separate log files in the `/result/` folder) to maintain a transparent history of operations.
