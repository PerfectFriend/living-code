#!/usr/bin/env python3
"""
Dashboard Fullstack Verification Script
Run this AFTER every deployment to catch fuckups before claiming success.

Usage: python verify_dashboard.py
"""

import urllib.request
import json
import re
import sys

BASE_URL = "http://localhost:8000"
USERNAME = "admin"
PASSWORD = "BabaYaga#878"

def login():
    """Login and return cookie and token"""
    data = json.dumps({"username": USERNAME, "password": PASSWORD}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/api/auth/login",
        data=data,
        headers={"Content-Type": "application/json"}
    )
    resp = urllib.request.urlopen(req, timeout=5)
    cookie = resp.headers.get('Set-Cookie', '')
    result = json.loads(resp.read().decode())
    token = result.get('access_token')
    return cookie, token

def test_dashboard_page(cookie):
    """Test dashboard page serves correct HTML"""
    req = urllib.request.Request(f"{BASE_URL}/dashboard/", headers={"Cookie": cookie})
    resp = urllib.request.urlopen(req, timeout=5)
    dash = resp.read().decode()
    
    pages = re.findall(r'data-page="([^"]+)"', dash)
    expected = {'audit', 'bridge', 'bridge-control', 'config', 'dashboard', 'invites', 
                'logs', 'metrics', 'network', 'onion', 'settings', 'system-config', 
                'transport', 'users', 'vpn1', 'vpn2'}
    found = set(pages)
    
    assert resp.status == 200, f"Dashboard status {resp.status}"
    assert len(pages) == 16, f"Expected 16 pages, got {len(pages)}: {sorted(pages)}"
    assert found == expected, f"Pages mismatch. Missing: {expected - found}, Extra: {found - expected}"
    
    # Verify NOT login page
    assert 'onboarding-center.jpg' not in dash, "Served login page instead of dashboard!"
    assert 'map-field' not in dash, "Served login page instead of dashboard!"
    
    return True

def test_main_js():
    """Test main.js syntax"""
    req = urllib.request.Request(f"{BASE_URL}/dashboard/assets/js/main.js")
    resp = urllib.request.urlopen(req, timeout=5)
    js = resp.read().decode()
    
    assert resp.status == 200, f"main.js status {resp.status}"
    
    # Syntax checks
    assert js.count('{') == js.count('}'), f"Unbalanced braces: {js.count('{')} vs {js.count('}')}"
    assert js.count('(') == js.count(')'), f"Unbalanced parens: {js.count('(')} vs {js.count(')')}"
    assert js.count('[') == js.count(']'), f"Unbalanced brackets: {js.count('[')} vs {js.count(']')}"
    assert js.count('`') % 2 == 0, f"Unbalanced backticks: {js.count('`')}"
    assert '\\${' not in js, f"Invalid escape \\${{ found {js.count('\\${')} times"
    assert '\\`' not in js, f"Invalid escape \\` found {js.count('\\`')} times"
    
    # Structure checks
    assert 'initDashboard()' in js, "initDashboard() not called at end"
    assert 'window.dashboard' in js, "window.dashboard not assigned"
    assert 'class UserDashboard' in js, "UserDashboard class missing"
    
    return True

def test_apis(token):
    """Test all API endpoints"""
    headers = {"Authorization": f"Bearer {token}"}
    endpoints = [
        '/api/health',
        '/api/user/profile',
        '/api/paranoidx/status',
        '/api/bridge/status',
        '/api/transport/info',
        '/api/admin/invites',
        '/api/admin/users',
        '/api/admin/audit-logs',
        '/api/admin/metrics/system',
        '/api/config/list',
        '/api/config/system'
    ]
    
    for ep in endpoints:
        req = urllib.request.Request(f"{BASE_URL}{ep}", headers=headers)
        resp = urllib.request.urlopen(req, timeout=5)
        assert resp.status == 200, f"{ep} returned {resp.status}"
    
    return True

def main():
    print("=" * 60)
    print("DASHBOARD FULLSTACK VERIFICATION")
    print("=" * 60)
    
    try:
        print("\n1. Logging in...")
        cookie, token = login()
        print("   ✅ Login successful")
        
        print("\n2. Testing dashboard page...")
        test_dashboard_page(cookie)
        print("   ✅ Dashboard page: 16 pages, NOT login page")
        
        print("\n3. Testing main.js syntax...")
        test_main_js()
        print("   ✅ main.js: syntax valid, structure complete")
        
        print("\n4. Testing API endpoints...")
        test_apis(token)
        print("   ✅ All 11 API endpoints: 200 OK")
        
        print("\n" + "=" * 60)
        print("✅ ALL CHECKS PASSED - DASHBOARD FULLY FUNCTIONAL")
        print("=" * 60)
        return 0
        
    except AssertionError as e:
        print(f"\n❌ ASSERTION FAILED: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())