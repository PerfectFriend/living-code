#!/bin/bash
# start-dashboard.sh - Start the ParanoidX Matrix Dashboard server
# Usage: ./start-dashboard.sh [port]
# Default port: 5555

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default port
PORT="${1:-5555}"

echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   ParanoidX Matrix Dashboard Server                     ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
echo -e ""
echo -e "${YELLOW}📁 Serving from: /home/thomas/Dash${NC}"
echo -e "${YELLOW}🌐 Port: ${PORT}${NC}"
echo -e "${YELLOW}🔗 Access: http://localhost:${PORT}${NC}"
echo -e ""

# Navigate to dashboard directory
cd /home/thomas/Dash || {
  echo -e "${YELLOW}Error: Could not change to /home/thomas/Dash directory${NC}"
  exit 1
}

# Start Python HTTP server in background
python3 -c "
import http.server
import socketserver
import os
import sys

PORT = ${PORT}
DIRECTORY = '/home/thomas/Dash'

class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True
    allow_reuse_port = True

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass

with ReusableTCPServer(('', PORT), DashboardHandler) as httpd:
    print(f'Server running on port {PORT}')
    print(f'Dashboard URL: http://localhost:{PORT}')
    httpd.serve_forever()
" &

DASHBOARD_PID=$!

echo -e "${YELLOW}🆔 Server PID: ${DASHBOARD_PID}${NC}"
echo -e "${YELLOW}🛑 To stop: kill ${DASHBOARD_PID}${NC}"
echo -e ""

# Wait a moment and verify
sleep 1

if kill -0 $DASHBOARD_PID 2>/dev/null; then
  echo -e "${GREEN}✅ Dashboard server is running successfully!${NC}"
  echo -e "${GREEN}📊 Visit: http://localhost:${PORT}${NC}"
else
  echo -e "${YELLOW}⚠️  Server may have failed to start. Check the output above.${NC}"
  exit 1
fi