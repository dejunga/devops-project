#!/usr/bin/env python3
"""Build the demo-video slide deck from captured command outputs.

Run with the project venv:  .venv\\Scripts\\python docs\\build_pptx.py
Produces: docs\\TempConverter_Presentation.pptx
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, "evidence")

# colors
DARK = RGBColor(0x1E, 0x1E, 0x1E)
CODE_BG = RGBColor(0x0D, 0x11, 0x17)
GREEN = RGBColor(0x3F, 0xB9, 0x50)
WHITE = RGBColor(0xF0, 0xF0, 0xF0)
ACCENT = RGBColor(0xCE, 0x1F, 0x6A)   # Algebra Bernays pink-ish
GREY = RGBColor(0x55, 0x55, 0x55)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def ev(name):
    p = os.path.join(EV, name)
    try:
        with open(p, encoding="utf-8") as f:
            return f.read().strip("\n")
    except OSError:
        return f"(missing {name})"


def title_only(slide, text, color=ACCENT):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.9))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = text
    r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = color
    return slide


def code_box(slide, text, top=1.3, height=5.6, size=12):
    shape = slide.shapes.add_textbox(Inches(0.5), Inches(top), Inches(12.3), Inches(height))
    # background
    shape.fill.solid(); shape.fill.fore_color.rgb = CODE_BG
    shape.line.color.rgb = GREY
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
    tf.margin_top = Inches(0.12); tf.margin_bottom = Inches(0.12)
    first = True
    for line in text.split("\n"):
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        r = p.add_run(); r.text = line if line else " "
        r.font.name = "Consolas"; r.font.size = Pt(size)
        # command lines (start with $) in green, else white
        r.font.color.rgb = GREEN if line.strip().startswith("$") else WHITE
    return slide


def bullets(slide, items, top=1.4, size=20):
    box = slide.shapes.add_textbox(Inches(0.7), Inches(top), Inches(12), Inches(5.6))
    tf = box.text_frame; tf.word_wrap = True
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        lvl0 = not it.startswith("  ")
        r = p.add_run(); r.text = ("• " if lvl0 else "   - ") + it.strip()
        r.font.size = Pt(size if lvl0 else size-3)
        r.font.color.rgb = DARK
        p.space_after = Pt(6)


def new(title=None, color=ACCENT):
    s = prs.slides.add_slide(BLANK)
    if title:
        title_only(s, title, color)
    return s

# ---------------- 1. Title ----------------
s = new()
b = s.shapes.add_textbox(Inches(0.8), Inches(2.2), Inches(11.7), Inches(3))
tf = b.text_frame; tf.word_wrap = True
p = tf.paragraphs[0]; r = p.add_run(); r.text = "Intro to DevOps - Project"
r.font.size = Pt(44); r.font.bold = True; r.font.color.rgb = ACCENT
for line, sz in [
    ("Containerizing & deploying the tempconverter application", 24),
    ("Antonio Jungić · Algebra Bernays University", 20),
    ("Flask + MySQL 8  ·  image: docker.io/jungg/tempconverter (:latest, :dev)", 18),
]:
    p = tf.add_paragraph(); r = p.add_run(); r.text = line
    r.font.size = Pt(sz); r.font.color.rgb = DARK

# ---------------- 2. Agenda ----------------
s = new("Agenda - Learning Outcomes")
bullets(s, [
    "LO1 - Container vs Virtual Machine resource usage",
    "LO2 - Build, push & update the container image",
    "LO3 - Local deployment with podman + tests/CI",
    "LO4 - Simple orchestrator: HashiCorp Nomad",
    "LO5 - Troubleshooting & reflection",
    "LO6 - Complex orchestrator: Kubernetes (minikube)",
])

# ---------------- LO2 ----------------
s = new("LO2 - Container image (Dockerfile)")
bullets(s, [
    "Base python:3.12-slim; apt-get update && upgrade (update all packages)",
    "EXPOSE 5000/tcp",
    "pip install -r requirements.txt  (+ gunicorn)",
    "Start: gunicorn --bind 0.0.0.0:5000 --workers 2 app:app",
    "Runs as non-root user 'appuser'",
], top=1.3, size=20)
code_box(s, ev("lo2_images.txt"), top=4.4, height=2.4, size=14)

s = new("LO2 - Push & update (latest / dev)")
code_box(s,
    "$ podman build -t docker.io/jungg/tempconverter:latest .\n"
    "$ podman push  docker.io/jungg/tempconverter:latest\n\n"
    "# Task 3: change templates/index.html <title> to TempConverter\n"
    "$ podman build -t docker.io/jungg/tempconverter:dev .\n"
    "$ podman push  docker.io/jungg/tempconverter:dev\n\n"
    "[screenshot here: Docker Hub repo showing latest + dev tags]",
    top=1.3, height=4.8, size=14)

# ---------------- LO1 ----------------
s = new("LO1 - Container vs Virtual Machine")
table_txt = (
    "Metric                 Container (podman)     VM (multipass/VirtualBox)\n"
    "---------------------  ---------------------  -------------------------\n"
    "App process RSS        118.8 MB               118.7 MB (same code)\n"
    "Total to run the app   ~119 MB (shared krnl)  218 MB (160 OS + app)\n"
    "Disk footprint         183 MB image           2.2 GB used / 5 GB\n"
    "Start / boot           ~1 s                   ~83 s\n"
    "Isolation              shared host kernel      own kernel (HW virt)\n"
)
code_box(s, table_txt, top=1.3, height=2.9, size=14)
code_box(s, ev("lo1_stats.txt"), top=4.4, height=2.4, size=14)

# ---------------- LO3 ----------------
s = new("LO3 - Local podman deploy (app + MySQL)")
code_box(s, ev("lo3_ps.txt") + "\n\n" + ev("lo3_curl.txt") + "\n\n" + ev("lo3_mysql.txt"),
         top=1.3, height=5.6, size=13)

s = new("LO3 - Unit & integration tests")
_pt = ev("lo3_pytest.txt").splitlines()
_pt_tail = "\n".join(_pt[-6:]) if len(_pt) > 6 else "\n".join(_pt)
code_box(s, "$ pytest -q\n\n" + _pt_tail, top=1.3, height=3.0, size=12)
bullets(s, [
    "5 unit tests (celsius_to_fahrenheit) + 2 integration tests (HTTP + DB)",
    "CI: .github/workflows/ci.yml runs tests, then builds the image",
], top=4.6, size=18)

# ---------------- LO4 Nomad ----------------
s = new("LO4 - Nomad: cluster & job")
code_box(s, ev("nomad_nodes.txt") + "\n\n" + ev("nomad_job.txt"), top=1.3, height=5.6, size=10)

s = new("LO4 - Nomad: app via Traefik (port 80)")
code_box(s, ev("nomad_curl.txt") +
    "\n\n2 app replicas placed on different nodes (node1 + node2)\n"
    "1 MySQL, 1 Traefik load balancer on :80",
    top=1.3, height=3.0, size=14)

s = new("LO4 - Nomad: scaling to 3 replicas")
code_box(s,
    "$ nomad job scale tempconverter app 3\n\n"
    "Placement Failure\n"
    "Task Group \"app\":\n"
    "  * Constraint \"distinct_hosts\": 2 nodes excluded by filter\n\n"
    "$ bash deploy/nomad/add-node3.sh      # add a 3rd node\n"
    "$ nomad job scale tempconverter app 3 # -> 3/3, one per node",
    top=1.3, height=4.6, size=14)

# ---------------- LO6 Kubernetes ----------------
s = new("LO6 - Kubernetes: nodes & pods")
code_box(s, ev("k8s_nodes.txt") + "\n\n" + ev("k8s_pods.txt"), top=1.3, height=5.6, size=10)

s = new("LO6 - Kubernetes: app via Ingress (port 80)")
code_box(s, ev("k8s_curl.txt") +
    "\n\n2 app pods on different nodes (podAntiAffinity)\n"
    "MySQL (PVC) + Service + Ingress on :80",
    top=1.3, height=3.0, size=14)

s = new("LO6 - Kubernetes: scaling to 3 replicas")
code_box(s,
    "$ kubectl scale deploy/tempapp --replicas=3\n"
    "$ kubectl get pods -l app=tempapp\n"
    "tempapp-...-24v4p   0/1   Pending\n\n"
    "$ kubectl describe pod <pending>\n"
    "  FailedScheduling: 0/2 nodes are available:\n"
    "  2 node(s) didn't match pod anti-affinity rules.\n\n"
    "$ minikube node add            # -> 3rd node\n"
    "$ kubectl scale deploy/tempapp --replicas=3   # 3/3 on 3 nodes",
    top=1.3, height=4.8, size=14)

# ---------------- Reflection ----------------
s = new("LO6 - Reflection: Nomad vs Kubernetes")
code_box(s,
    "Aspect             Nomad (simple)         Kubernetes (complex)\n"
    "-----------------  ---------------------  ----------------------\n"
    "Install            1 binary               kubectl+minikube+nodes\n"
    "Bring-up           seconds                minutes\n"
    "Config             1 HCL file (~110 ln)   8 YAML objects (~190)\n"
    "App<->DB wiring    service template       Service DNS (simpler)\n"
    "Ecosystem          smaller                huge (Helm, operators)\n",
    top=1.3, height=3.2, size=13)
bullets(s, [
    "Simpler / small environments  →  Nomad (fast, minimal surface)",
    "Larger / complex environments →  Kubernetes (ecosystem, managed cloud)",
], top=4.8, size=18)

# ---------------- LO5 Troubleshooting ----------------
s = new("LO5 - Troubleshooting highlights")
bullets(s, [
    "Docker Hub 2FA → use a Personal Access Token; push from inside the VM",
    "create_all() race (multi worker/replica) → retry + tolerate MySQL 1050",
    "Nomad bridge networking → install CNI plugins, rootful podman, root agents",
    "k8s required anti-affinity + rolling update → maxSurge: 0 (avoid deadlock)",
    "Scale beyond node count → 3rd instance pending until a node is added",
    "Full log: docs/TROUBLESHOOTING.md (13 issues, cause → fix)",
])

# ---------------- Closing ----------------
s = new("Summary")
bullets(s, [
    "Image built, pushed (latest + dev), updated - LO2",
    "Container vs VM measured: ~12x disk, ~80x faster start - LO1",
    "Local podman deploy, non-root DB user, 7 tests, CI - LO3",
    "Nomad: 2 replicas on different nodes, Traefik :80, scale doc - LO4",
    "Kubernetes: 2 pods on different nodes, Ingress :80, scale doc - LO6",
    "Troubleshooting + reflection documented - LO5",
    "All code & configs in the git repository",
])

out = os.path.join(HERE, os.environ.get("PPTX_OUT", "TempConverter_Presentation.pptx"))
prs.save(out)


def sanitize_dashes(path):
    """Replace em/en dashes with '-' across every XML part (incl. the template master)."""
    import zipfile
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(".xml"):
                data = data.replace("—".encode(), b"-").replace("–".encode(), b"-")
            zout.writestr(item, data)
    os.replace(tmp, path)


sanitize_dashes(out)
print("SAVED:", out, "slides:", len(prs.slides._sldIdLst))
