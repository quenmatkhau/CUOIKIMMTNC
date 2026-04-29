#!/bin/bash
# Script to apply or drop ACLs (Firewall Rules) on the Core Router
# Usage: ./acl.sh apply | drop

ACTION=$1

if [ "$ACTION" == "apply" ]; then
    echo "Applying ACLs..."
    
    # 1. Flush existing FORWARD rules
    iptables -F FORWARD
    iptables -P FORWARD ACCEPT # Default policy
    
    # 2. Standard ACL: Chặn một dải IP nguồn cụ thể (VD: HR không được truy cập DMZ)
    # Giả sử HR (192.168.10.0/24) bị cấm truy cập vào DMZ (172.16.1.0/24)
    iptables -A FORWARD -s 192.168.10.0/24 -d 172.16.1.0/24 -j DROP
    echo "Applied Standard ACL: Blocked HR (192.168.10.0/24) to DMZ (172.16.1.0/24)"

    # 3. Extended ACL: Chỉ cho phép lưu lượng Web (Port 80/443) đi vào DMZ từ Outside
    # Giao diện Outside là core-eth4. DMZ là 172.16.1.0/24
    
    # Cho phép HTTP (80) và HTTPS (443) vào DMZ
    iptables -A FORWARD -i core-eth4 -p tcp --dport 80 -d 172.16.1.0/24 -j ACCEPT
    iptables -A FORWARD -i core-eth4 -p tcp --dport 443 -d 172.16.1.0/24 -j ACCEPT
    
    # Cho phép gói tin ICMP (Ping) để dễ debug (có thể điều chỉnh tắt nếu muốn bảo mật strict)
    iptables -A FORWARD -i core-eth4 -p icmp -d 172.16.1.0/24 -j ACCEPT
    
    # Cho phép các kết nối đã thiết lập từ trước (để trả packet về)
    iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT

    # Chặn toàn bộ các lưu lượng khác từ Outside vào DMZ (VD: chặn 22, 23)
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
