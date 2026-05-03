#!/bin/bash
# Script to apply or drop ACLs (Firewall Rules) on the Core Router
# Usage: ./src/acl.sh apply | drop

ACTION=$1

if [ "$ACTION" == "apply" ]; then
    echo "Applying ACLs..."
    
    # 1. Flush existing FORWARD rules
    iptables -F FORWARD
    iptables -P FORWARD ACCEPT # Default policy
    
    # 2. Standard ACL: Chặn một dải IP nguồn cụ thể (Thêm LOG cho Phase 4)
    iptables -A FORWARD -s 192.168.10.0/24 -d 172.16.1.0/24 -j LOG --log-prefix "ACL_DROP_HR_TO_DMZ: "
    iptables -A FORWARD -s 192.168.10.0/24 -d 172.16.1.0/24 -j DROP
    echo "Applied Standard ACL: Blocked HR (192.168.10.0/24) to DMZ (172.16.1.0/24)"

    # 3. Extended ACL: Chỉ cho phép lưu lượng Web (Port 80/443) đi vào DMZ từ Outside
    iptables -A FORWARD -i core-eth4 -p tcp --dport 80 -d 172.16.1.0/24 -j ACCEPT
    iptables -A FORWARD -i core-eth4 -p tcp --dport 443 -d 172.16.1.0/24 -j ACCEPT
    iptables -A FORWARD -i core-eth4 -p icmp -d 172.16.1.0/24 -j ACCEPT
    iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT
    
    # Bắt tất cả gói tin còn lại (Port Scan, Ping Sweep) và LOG trước khi DROP
    iptables -A FORWARD -i core-eth4 -d 172.16.1.0/24 -j LOG --log-prefix "ACL_DROP_OUT_TO_DMZ: "
    iptables -A FORWARD -i core-eth4 -d 172.16.1.0/24 -j DROP
    echo "Applied Extended ACL: Allowed only 80/443/ICMP from Outside to DMZ"
    
elif [ "$ACTION" == "drop" ]; then
    echo "Dropping ACLs (Resetting to allow all)..."
    iptables -F FORWARD
    iptables -P FORWARD ACCEPT
    echo "All ACL rules dropped."
else
    echo "Usage: $0 {apply|drop}"
    exit 1
fi
