#!/usr/bin/env python3
"""
Campus 3-Layer Network Topology with DMZ
Phase 1: Topology Design & OSPF Routing
"""

from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import Node
from mininet.log import setLogLevel, info
from mininet.cli import CLI
from mininet.link import TCLink
import os

class LinuxRouter(Node):
    """A Node with IP forwarding enabled, acting as a router."""
    def config(self, **params):
        super(LinuxRouter, self).config(**params)
        self.cmd('sysctl net.ipv4.ip_forward=1')

    def terminate(self):
        self.cmd('sysctl net.ipv4.ip_forward=0')
        super(LinuxRouter, self).terminate()

class CampusTopo(Topo):
    def build(self, **_opts):
        # 1. Add Routers
        core = self.addNode('core', cls=LinuxRouter, ip='10.0.0.1/30')
        dist1 = self.addNode('dist1', cls=LinuxRouter, ip='10.0.0.2/30')
        dist2 = self.addNode('dist2', cls=LinuxRouter, ip='10.0.0.6/30')

        # 2. Add Switches
        acc1 = self.addSwitch('acc1', dpid='0000000000000001', failMode='standalone') 
        acc2 = self.addSwitch('acc2', dpid='0000000000000002', failMode='standalone') 
        dmz_sw = self.addSwitch('dmz_sw', dpid='0000000000000003', failMode='standalone')

        # 3. Add Hosts
        hr_pc = self.addHost('hr_pc', ip='192.168.10.10/24', defaultRoute='via 192.168.10.1')
        it_pc = self.addHost('it_pc', ip='192.168.20.10/24', defaultRoute='via 192.168.20.1')
        server1 = self.addHost('server1', ip='172.16.1.10/24', defaultRoute='via 172.16.1.1')
        server2 = self.addHost('server2', ip='172.16.1.20/24', defaultRoute='via 172.16.1.1')
        outside = self.addHost('outside', ip='203.0.113.10/24', defaultRoute='via 203.0.113.1')

        # 4. Add Links
        self.addLink(core, dist1, intfName1='core-eth1', intfName2='dist1-eth1', params1={'ip': '10.0.0.1/30'}, params2={'ip': '10.0.0.2/30'})
        self.addLink(core, dist2, intfName1='core-eth2', intfName2='dist2-eth1', params1={'ip': '10.0.0.5/30'}, params2={'ip': '10.0.0.6/30'})
        self.addLink(dist1, dist2, intfName1='dist1-eth2', intfName2='dist2-eth2', params1={'ip': '10.0.0.9/30'}, params2={'ip': '10.0.0.10/30'})

        self.addLink(dist1, acc1, intfName1='dist1-eth3', params1={'ip': '192.168.10.1/24'})
        self.addLink(dist2, acc2, intfName1='dist2-eth3', params1={'ip': '192.168.20.1/24'})
        
        self.addLink(dist2, acc1, intfName1='dist2-eth4', params1={'ip': '192.168.10.2/24'})
        self.addLink(dist1, acc2, intfName1='dist1-eth4', params1={'ip': '192.168.20.2/24'})

        self.addLink(core, dmz_sw, intfName1='core-eth3', params1={'ip': '172.16.1.1/24'})
        self.addLink(core, outside, intfName1='core-eth4', params1={'ip': '203.0.113.1/24'})

        self.addLink(hr_pc, acc1)
        self.addLink(it_pc, acc2)
        self.addLink(server1, dmz_sw)
        self.addLink(server2, dmz_sw)

def setup_ospf(net):
    info('*** Setting up OSPF...\\n')
    os.system('mkdir -p /tmp/frr')
    os.system('chown frr:frr /tmp/frr')
    os.system('chmod 777 /tmp/frr')
    
    configs = {
        'core': '''
hostname core
password zebra
interface core-eth1
 ip ospf network point-to-point
!
interface core-eth2
 ip ospf network point-to-point
!
router ospf
 ospf router-id 1.1.1.1
 network 10.0.0.0/30 area 0
 network 10.0.0.4/30 area 0
 network 172.16.1.0/24 area 0
!
''',
        'dist1': '''
hostname dist1
password zebra
interface dist1-eth1
 ip ospf network point-to-point
!
interface dist1-eth2
 ip ospf network point-to-point
!
router ospf
 ospf router-id 2.2.2.2
 network 10.0.0.0/30 area 0
 network 10.0.0.8/30 area 0
 network 192.168.10.0/24 area 0
 network 192.168.20.0/24 area 0
!
''',
        'dist2': '''
hostname dist2
password zebra
interface dist2-eth1
 ip ospf network point-to-point
!
interface dist2-eth2
 ip ospf network point-to-point
!
router ospf
 ospf router-id 3.3.3.3
 network 10.0.0.4/30 area 0
 network 10.0.0.8/30 area 0
 network 192.168.20.0/24 area 0
 network 192.168.10.0/24 area 0
!
'''
    }

    for node_name, config in configs.items():
        router = net.get(node_name)
        cfg_path = f'/tmp/frr/{node_name}.conf'
        with open(cfg_path, 'w') as f:
            f.write(config)
        
        # We run them using the default users but make sure config is readable
        os.system(f'chmod 644 {cfg_path}')
        
        # Explicitly use -z and --vty_socket in /tmp/frr/ to bypass AppArmor directory issues
        z_out = router.cmd(f'/usr/lib/frr/zebra -f {cfg_path} -d -i /tmp/frr/{node_name}_zebra.pid -z /tmp/frr/{node_name}_zebra.api --vty_socket /tmp/frr/ --log file:/tmp/frr/{node_name}_zebra.log -u frr -g frr')
        o_out = router.cmd(f'/usr/lib/frr/ospfd -f {cfg_path} -d -i /tmp/frr/{node_name}_ospfd.pid -z /tmp/frr/{node_name}_zebra.api --vty_socket /tmp/frr/ --log file:/tmp/frr/{node_name}_ospfd.log -u frr -g frr')
        info(f'--- Started FRR on {node_name} | Z_OUT: {z_out.strip()} | O_OUT: {o_out.strip()}\\n')

def setup_nat(net):
    info('*** Setting up NAT/PAT on Core Router...\\n')
    core = net.get('core')
    
    # Ensure default policies are ACCEPT and flush
    for node in [net.get('core'), net.get('dist1'), net.get('dist2')]:
        node.cmd('iptables -F')
        node.cmd('iptables -P FORWARD ACCEPT')
    core.cmd('iptables -t nat -F')
    
    # PAT (Overload) for Inside (HR, IT) -> Outside
    core.cmd('iptables -t nat -A POSTROUTING -o core-eth4 -s 192.168.10.0/24 -j MASQUERADE')
    core.cmd('iptables -t nat -A POSTROUTING -o core-eth4 -s 192.168.20.0/24 -j MASQUERADE')
    
    # Assign Virtual Public IPs to core-eth4 so it responds to ARP requests from the Internet
    core.cmd('ip addr add 203.0.113.100/24 dev core-eth4')
    core.cmd('ip addr add 203.0.113.200/24 dev core-eth4')

    # Static NAT for DMZ Servers
    # Mapping Server1 (172.16.1.10) to Public IP 203.0.113.100
    core.cmd('iptables -t nat -A PREROUTING -i core-eth4 -d 203.0.113.100 -j DNAT --to-destination 172.16.1.10')
    core.cmd('iptables -t nat -A POSTROUTING -o core-eth4 -s 172.16.1.10 -j SNAT --to-source 203.0.113.100')
    
    # Mapping Server2 (172.16.1.20) to Public IP 203.0.113.200
    core.cmd('iptables -t nat -A PREROUTING -i core-eth4 -d 203.0.113.200 -j DNAT --to-destination 172.16.1.20')
    core.cmd('iptables -t nat -A POSTROUTING -o core-eth4 -s 172.16.1.20 -j SNAT --to-source 203.0.113.200')
    
    info('--- NAT Configuration Applied\\n')

def stop_ospf():
    info('*** Stopping OSPF...\\n')
    os.system('killall -9 zebra ospfd 2>/dev/null')
    os.system('rm -rf /tmp/frr')

def run():
    stop_ospf() # Clean up leftovers
    topo = CampusTopo()
    net = Mininet(topo=topo, link=TCLink, controller=None)
    net.start()
    
    setup_ospf(net)
    setup_nat(net)
    
    for node in [net['core'], net['dist1'], net['dist2'], net['outside'], net['it_pc'], net['hr_pc']]:
        node.cmd('sysctl -w net.ipv4.conf.all.rp_filter=0')
        node.cmd('sysctl -w net.ipv4.conf.default.rp_filter=0')

    info('*** Waiting for OSPF convergence (max 45s)...\\n')
    import time
    for _ in range(15):
        route_out = net['core'].cmd('ip route')
        if '192.168.20.0/24' in route_out:
            info('--- OSPF Converged!\\n')
            break
        time.sleep(3)
    else:
        info('--- OSPF did NOT converge! Proceeding anyway...\\n')
        info('*** Dumping FRR Logs for Debugging: ***\\n')
        os.system('cat /tmp/frr/*_zebra.log')
        os.system('cat /tmp/frr/*_ospfd.log')
        info('***************************************\\n')
        
    # Enable iptables logging for Mininet network namespaces
    os.system('sysctl -w net.netfilter.nf_log_all_netns=1 > /dev/null 2>&1')

    net['outside'].cmd('ip route add 192.168.0.0/16 via 203.0.113.1')
    net['outside'].cmd('ip route add 172.16.1.0/24 via 203.0.113.1')
    net['outside'].cmd('ip route add 203.0.113.100/32 via 203.0.113.1')
    net['outside'].cmd('ip route add 203.0.113.200/32 via 203.0.113.1')
    
    # Start iperf3 servers on port 80 (since ACL blocks default 5201)
    net['server1'].cmd('iperf3 -s -p 80 &')
    net['server2'].cmd('iperf3 -s -p 80 &')
    
    info('*** Routing Table on Core Router:\\n')
    info(net['core'].cmd('ip route'))
    
    CLI(net)
    net.stop()
    stop_ospf()

if __name__ == '__main__':
    setLogLevel('info')
    run()
