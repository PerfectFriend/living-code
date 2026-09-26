---
name: tuya-network-discovery
description: Discover Tuya devices on LAN to get IPs for local control.
version: 1.0
---

# Tuya Network Discovery

Discover Tuya devices (plugs, bulbs, etc.) on the local network to obtain their IP addresses and verify connectivity before controlling them via local API.

## When to Use
Use when you need to find the current IP addresses of Tuya devices after a network change (e.g., Wi‑Fi password update, router reboot, DHCP lease renewal) or when setting up a new SuperGuard installation.

## Steps
1. **Verify you are on the same LAN as the devices**  
   - Ensure your host machine is connected to the same Wi‑Fi subnet as the Tuya plugs.  
   - Check your own IP address (`ip a` or `ipconfig`) and note the subnet (e.g., `192.168.1.0/24`).

2. **Passive discovery via ARP/neighbor cache**  
   - Run `ip neigh show` (Linux) or `arp -a` (Windows/macOS) to see recent MAC‑to‑IP mappings.  
   - Look for MAC addresses matching the known OUI of Tuya devices (`D0:CF:5E`, `D8:C8:0C`, `DC:4F:22`, etc.).  
   - Record any IP addresses that correspond to those MACs.

3. **Active broadcast discovery (optional)**  
   - Tuya devices respond to UDP broadcast on port **6668** with a JSON payload containing `gwId` (device ID) and `activeTime`.  
   - Send a broadcast packet (`ff:ff:ff:ff:ff:ff` or `255.255.255.255`) and listen for responses.  
   - Tools: `tuya-cli` scan, or a simple Python script using socket.  
   - This works even if the device has not recently communicated.

4. **Query Tuya Cloud API (if cloud‑connected)**  
   - If you have access to the Tuya IoT Platform (Access ID/Secret), you can call `/v1.0/devices` to get the list of bound devices and their current online status.  
   - Note: This does not give the local IP, but confirms the device is reachable via cloud.

5. **Validate with tinytuya**  
   - For each candidate IP, attempt to create a `tinytuya.OutletDevice` with the known `device_id` and `local_key`.  
   - Call `get_status()` or `get_power()` to verify communication.  
   - If successful, you have the correct IP.

6. **Update configuration**  
   - Replace the `ip` field in your `sguard.env` (or config file) with the discovered IP for each actuator.  
   - Keep the `device_id`, `local_key`, `mac`, and `version` unchanged.  
   - Restart the SuperGuard service (or wait for the TuyaCloudSync thread to refresh).

## Pitfalls & Troubleshooting
- **Wrong subnet**: If you are on a different VLAN or guest network, you will not see the devices. Double‑check your Wi‑Fi SSID and IP address.
- **Firewall/AP isolation**: Some routers enable “AP isolation” or “client isolation” which prevents LAN‑to‑LAN traffic. Disable this feature for reliable local control.
- **Device asleep**: Some Tuya plugs may drop into a low‑power state and not respond to ARP until they receive traffic. Try sending a UDP packet to port 6668 first to wake them.
- **Multiple devices with similar MAC OUI**: Verify the MAC address matches exactly (or at least the vendor part) and cross‑check with the device label or Tuya app.
- **Local key mismatch**: If you get a “Invalid key” error from tinytuya, the local key may be incorrect (re‑pair the device to obtain a fresh key).
- **Connection timeout**: Increase `connection_timeout` in the TuyaActuator config if the network is laggy.
- **ARP table stale**: Some routers do not immediately update ARP tables after a DHCP change. Wait a few seconds or generate traffic (e.g., ping) to refresh the cache.
- **Using `arp -a` on Windows**: Output format differs; the skill’s discovery function normalizes MAC to lowercase hyphens for matching.

## References
- Tinytuya library: https://github.com/jasonacox/tinytuya
- Tuya IoT Cloud API: https://developer.tuya.com/en/docs/iot/openapi
- Example discovery script: `references/tuya_discover.py` (see below)