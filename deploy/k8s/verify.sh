#!/bin/bash
# Verify the app through the Ingress on port 80.
IP=$(minikube ip)
echo "Ingress endpoint: http://$IP/"
code=$(curl -s -o /tmp/k8s_page.html -w "%{http_code}" "http://$IP/")
echo "HTTP=$code"
echo -n "title : "; grep -oE '<title>[^<]*</title>' /tmp/k8s_page.html || echo "(none)"
grep -q "Antonio" /tmp/k8s_page.html && echo "student: OK" || echo "student: MISSING"
grep -q "Algebra" /tmp/k8s_page.html && echo "college: OK" || echo "college: MISSING"
echo "--- app pods placement ---"
kubectl get pods -l app=tempapp -o wide --no-headers | awk '{print $1, $7}'
