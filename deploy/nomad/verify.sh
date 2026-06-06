#!/bin/bash
# Verify the deployed app through the Traefik load balancer on port 80.
IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')
echo "Traefik endpoint: http://$IP:80/"
code=$(curl -s -o /tmp/page.html -w "%{http_code}" "http://$IP:80/")
echo "HTTP=$code"
echo -n "title : "; grep -oE '<title>[^<]*</title>' /tmp/page.html || echo "(none)"
grep -q "Antonio" /tmp/page.html && echo "student: OK" || echo "student: MISSING"
grep -q "Algebra" /tmp/page.html && echo "college: OK" || echo "college: MISSING"
