#!/usr/bin/env python3
"""
Tuya Device Discovery Script
Discovers Tuya devices on local network using ARP/neighbor cache and optional UDP broadcast.
"""

import json
import socket
import subprocess
import sys
import time
from typing import Dict, List, Optional, Tuple

try:
    import tinytuya
except ImportError:
    print("Error: tinytuya not installed. Install with: pip install tinytuya")
    sys.exit(1)


def discover_via_neighbor_cache() -> List[Tuple[str, str]]:
    """
    Discover devices by checking neighbor cache (ARP table).
    Returns list of (ip, mac) tuples.
    """
    devices = []
    
    # Try ip neigh first (Linux)
    try:
        result = subprocess.run(['ip', 'neigh', 'show'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if 'lladdr' in line:
                    parts = line.split()
                    try:
                        lladdr_idx = parts.index('lladdr')
                        if lladdr_idx + 1 < len(parts):
                            mac_addr = parts[lladdr_idx + 1].lower()
                            ip_addr = parts[0]
                            devices.append((ip_addr, mac_addr))
                    except ValueError:
                        pass
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    # Fallback to /proc/net/arp
    try:
        with open('/proc/net/arp', 'r') as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 4:
                    ip_addr = parts[0]
                    mac_addr = parts[3].lower()
                    # Skip header and incomplete entries
                    if ip_addr != 'IP' and mac_addr != '00:00:00:00:00:00':
                        devices.append((ip_addr, mac_addr))
    except FileNotFoundError:
        pass
    
    return devices


def discover_via_udp_broadcast(timeout: float = 2.0) -> List[Dict]:
    """
    Discover devices by sending UDP broadcast on port 6668.
    Tuya devices respond with their device ID and other info.
    Returns list of device info dictionaries.
    """
    devices = []
    
    try:
        # Create UDP socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(timeout)
        
        # Tuya discovery message (empty payload often works)
        message = b""
        
        # Send to broadcast address
        sock.sendto(message, ('255.255.255.255', 6668))
        
        # Listen for responses
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                data, addr = sock.recvfrom(1024)
                try:
                    resp = json.loads(data.decode('utf-8'))
                    resp['ip'] = addr[0]
                    devices.append(resp)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    # Some devices might send non-JSON responses
                    pass
            except socket.timeout:
                break
                
    except Exception as e:
        print(f"UDP broadcast error: {e}")
    finally:
        sock.close()
    
    return devices


def validate_with_tinytuya(ip: str, device_id: str, local_key: str, version: float = 3.3) -> bool:
    """
    Validate that we can communicate with a Tuya device at the given IP.
    """
    try:
        device = tinytuya.OutletDevice(dev_id=device_id, address=ip, local_key=local_key, version=version)
        device.set_socketPersistent(False)
        device.set_socketTimeout(5)
        
        # Try to get status
        status = device.status()
        if status and 'dps' in status:
            return True
        return False
    except Exception:
        return False


def main():
    """Main discovery routine."""
    print("Tuya Device Discovery")
    print("=" * 50)
    
    # Step 1: Neighbor cache discovery
    print("\n1. Scanning neighbor cache (ARP table)...")
    neighbor_devices = discover_via_neighbor_cache()
    print(f"   Found {len(neighbor_devices)} devices in neighbor cache")
    
    # Step 2: UDP broadcast discovery
    print("\n2. Sending UDP broadcast on port 6668...")
    udp_devices = discover_via_udp_broadcast(timeout=3.0)
    print(f"   Found {len(udp_devices)} devices via UDP broadcast")
    
    # Combine and deduplicate by IP
    all_ips = set()
    combined = []
    
    for ip, mac in neighbor_devices:
        if ip not in all_ips:
            all_ips.add(ip)
            combined.append({'ip': ip, 'mac': mac, 'source': 'neighbor'})
    
    for device in udp_devices:
        ip = device.get('ip')
        if ip and ip not in all_ips:
            all_ips.add(ip)
            combined.append({'ip': ip, 'data': device, 'source': 'udp'})
    
    print(f"\nTotal unique IPs found: {len(combined)}")
    
    # Step 3: If we have device_id and local_key from environment or args, validate
    # For now, just show what we found
    print("\nDiscovered Devices:")
    print("-" * 50)
    for device in combined:
        ip = device['ip']
        print(f"IP: {ip}")
        if 'mac' in device:
            print(f"  MAC: {device['mac']}")
        if 'data' in device:
            data = device['data']
            if isinstance(data, dict):
                for key, value in data.items():
                    if key != 'ip':
                        print(f"  {key}: {value}")
        print()
    
    # Provide guidance for SuperGuard configuration
    print("\nNext Steps for SuperGuard:")
    print("-" * 50)
    print("1. Identify which IPs correspond to your Tuya plugs")
    print("2. Update sguard.env with the correct IPs:")
    print('   SG_ACTUATORS=[')
    print('     {"name":"plug1","type":"tuya","cameras":[1,2,3,4],')
    print('      "ip":"<IP_PLUG1>","device_id":"<DEVICE_ID_1>",')
    print('      "local_key":"<LOCAL_KEY_1>","version":3.4,"port":6668,"mac":"<MAC_1>"},')
    print('     {"name":"plug2","type":"tuya","cameras":[5,6,7,8],')
    print('      "ip":"<IP_PLUG2>","device_id":"<DEVICE_ID_2>",')
    print('      "local_key":"<LOCAL_KEY_2>","version":3.4,"port":6668,"mac":"<MAC_2>"}]')
    print("")
    print("3. Restart SuperGuard or wait for TuyaCloudSync to update")
    print("4. Test control via /plug command in Telegram bot or API")


if __name__ == "__main__":
    main()