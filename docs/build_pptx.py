#!/usr/bin/env python3
"""Build the demo-video slide deck using the user's own screenshots (project/images).

Run with the project venv:  .venv\\Scripts\\python docs\\build_pptx.py
Produces: docs\\TempConverter_Presentation.pptx
"""
import os
import struct
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))   # ...\project
IMG = os.path.join(PROJECT, "images")

DARK = RGBColor(0x1E, 0x1E, 0x1E)
CODE_BG = RGBColor(0x0D, 0x11, 0x17)
GREEN = RGBColor(0x2E, 0x8B, 0x3D)
WHITE = RGBColor(0xF0, 0xF0, 0xF0)
ACCENT = RGBColor(0xCE, 0x1F, 0x6A)
GREY = RGBColor(0x55, 0x55, 0x55)

SW, SH = 13.333, 7.5
prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])  # width, height


def new(title=None, color=ACCENT):
    s = prs.slides.add_slide(BLANK)
    if title:
        box = s.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.9))
        tf = box.text_frame; tf.word_wrap = True
        r = tf.paragraphs[0].add_run(); r.text = title
        r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = color
    return s


def caption(slide, text, top):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(top), Inches(12.3), Inches(0.4))
    r = box.text_frame.paragraphs[0].add_run(); r.text = "$ " + text
    r.font.name = "Consolas"; r.font.size = Pt(13); r.font.color.rgb = DARK


def place(slide, name, top, max_w=11.8, max_h=5.0, left=None):
    path = os.path.join(IMG, name)
    if not os.path.exists(path):
        b = slide.shapes.add_textbox(Inches(1), Inches(top), Inches(11), Inches(1))
        r = b.text_frame.paragraphs[0].add_run(); r.text = "[missing image: " + name + "]"
        r.font.size = Pt(16); r.font.color.rgb = GREY
        return 1.0
    w, h = png_size(path)
    ratio = w / h
    width = max_w; height = width / ratio
    if height > max_h:
        height = max_h; width = height * ratio
    if left is None:
        left = (SW - width) / 2
    pic = slide.shapes.add_picture(path, Inches(left), Inches(top), width=Inches(width), height=Inches(height))
    pic.line.color.rgb = GREY; pic.line.width = Pt(0.75)
    return height


def code_box(slide, text, top, height, size=13):
    shape = slide.shapes.add_textbox(Inches(0.5), Inches(top), Inches(12.3), Inches(height))
    shape.fill.solid(); shape.fill.fore_color.rgb = CODE_BG; shape.line.color.rgb = GREY
    tf = shape.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.2); tf.margin_top = Inches(0.12)
    first = True
    for line in text.split("\n"):
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        r = p.add_run(); r.text = line or " "
        r.font.name = "Consolas"; r.font.size = Pt(size)
        r.font.color.rgb = GREEN if line.strip().startswith("$") else WHITE


def bullets(slide, items, top=1.4, size=20):
    box = slide.shapes.add_textbox(Inches(0.7), Inches(top), Inches(12), Inches(5.6))
    tf = box.text_frame; tf.word_wrap = True
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        lvl0 = not it.startswith("  ")
        r = p.add_run(); r.text = ("- " if lvl0 else "   . ") + it.strip()
        r.font.size = Pt(size if lvl0 else size - 3); r.font.color.rgb = DARK
        p.space_after = Pt(6)


def note(slide, text, top):
    box = slide.shapes.add_textbox(Inches(0.6), Inches(top), Inches(12), Inches(0.8))
    r = box.text_frame.paragraphs[0].add_run(); r.text = text
    r.font.size = Pt(16); r.font.color.rgb = DARK; r.font.italic = True


# ---------- Title ----------
s = new()
b = s.shapes.add_textbox(Inches(0.8), Inches(2.1), Inches(11.7), Inches(3))
tf = b.text_frame; tf.word_wrap = True
r = tf.paragraphs[0].add_run(); r.text = "Intro to DevOps - Project"
r.font.size = Pt(44); r.font.bold = True; r.font.color.rgb = ACCENT
for line, sz in [
    ("Containerizing & deploying the tempconverter application", 24),
    ("Antonio Jungic . Algebra Bernays University", 20),
    ("Flask + MySQL 8  .  image: docker.io/jungg/tempconverter (:latest, :dev)", 18),
]:
    p = tf.add_paragraph(); r = p.add_run(); r.text = line
    r.font.size = Pt(sz); r.font.color.rgb = DARK

# ---------- Agenda ----------
s = new("Agenda - Learning Outcomes")
bullets(s, [
    "LO1 - Container vs Virtual Machine resource usage",
    "LO2 - Build, push & update the container image",
    "LO3 - Local deployment with podman + tests/CI",
    "LO4 - Simple orchestrator: HashiCorp Nomad",
    "LO5 - Troubleshooting & reflection",
    "LO6 - Complex orchestrator: Kubernetes (minikube)",
])

# ---------- LO2 ----------
s = new("LO2 - Container image (Dockerfile)")
bullets(s, [
    "Base python:3.12-slim; apt-get update && upgrade (update all packages)",
    "EXPOSE 5000/tcp ; pip install -r requirements.txt (+ gunicorn)",
    "Start: gunicorn --bind 0.0.0.0:5000 --workers 2 app:app",
    "Runs as non-root user 'appuser'; title set to TempConverter for :dev",
], top=1.3, size=20)

s = new("LO2 - Images built & pushed")
caption(s, "podman images | grep tempconverter", 1.25)
place(s, "002_podman_images.png", top=1.8, max_h=4.8)

# ---------- LO1 ----------
s = new("LO1 - Container vs Virtual Machine")
code_box(s,
    "Metric                 Container (podman)     VM (multipass/VirtualBox)\n"
    "---------------------  ---------------------  -------------------------\n"
    "App process RSS        118.8 MB               118.7 MB (same code)\n"
    "Total to run the app   ~119 MB (shared krnl)  218 MB (160 OS + app)\n"
    "Disk footprint         183 MB image           2.2 GB used / 5 GB\n"
    "Start / boot           ~1 s                   ~83 s\n"
    "Isolation              shared host kernel      own kernel (HW virt)\n",
    top=1.3, height=3.0, size=14)
note(s, "~12x less disk, ~80x faster start; container shares the host kernel.", 4.5)
caption(s, "podman stats --no-stream", 5.1)
place(s, "003_podman_stats.png", top=5.55, max_h=1.6)

# ---------- LO3 ----------
s = new("LO3 - Local podman deploy (app + MySQL)")
caption(s, "podman ps", 1.2)
h1 = place(s, "004_podman_ps.png", top=1.65, max_h=2.0)
caption(s, "podman exec tempdb mysql -utempuser ... SELECT * FROM temperature;", 1.7 + h1 + 0.25)
place(s, "005_podman_exec_mysql.png", top=1.7 + h1 + 0.7, max_h=2.4)
note(s, "App connects to MySQL as the non-root user 'tempuser'.", 6.9)

s = new("LO3 - Unit & integration tests")
caption(s, ".venv\\Scripts\\python -m pytest -q", 1.25)
place(s, "006_pytest.png", top=1.8, max_h=4.6)

# ---------- LO4 Nomad ----------
s = new("LO4 - Nomad: 2-node cluster")
caption(s, "export NOMAD_ADDR=http://<ip>:4646 ; nomad node status", 1.25)
place(s, "008_nomad_node_status.png", top=1.8, max_h=4.6)

s = new("LO4 - Nomad: job (2 app replicas on different nodes)")
caption(s, "nomad job status tempconverter", 1.25)
place(s, "009_nomad_job_status_tempconverter.png", top=1.8, max_h=4.8)

s = new("LO4 - Nomad: app via Traefik (port 80)")
caption(s, "curl -s http://<ip>:80/", 1.25)
place(s, "010_curl_request.png", top=1.8, max_h=2.2)
note(s, "1 MySQL + 2 app replicas (different nodes) + Traefik load balancer on :80.", 4.4)

s = new("LO4 - Nomad: scaling to 3 replicas")
code_box(s,
    "$ nomad job scale tempconverter app 3\n\n"
    "Placement Failure\n"
    "Task Group \"app\":\n"
    "  * Constraint \"distinct_hosts\": 2 nodes excluded by filter\n\n"
    "$ bash deploy/nomad/add-node3.sh        # add a 3rd node\n"
    "$ nomad job scale tempconverter app 3   # -> 3/3, one per node",
    top=1.4, height=4.4, size=15)

# ---------- LO6 Kubernetes ----------
s = new("LO6 - Kubernetes: 2-node cluster")
caption(s, "kubectl get nodes", 1.25)
place(s, "011_kubectl_get_nodes.png", top=1.8, max_h=4.6)

s = new("LO6 - Kubernetes: pods on different nodes")
caption(s, "kubectl get pods -o wide", 1.25)
place(s, "012_kubectl_get_pods_o_wide.png", top=1.8, max_h=4.6)
note(s, "2 app pods on different NODEs (required podAntiAffinity); Ingress exposes :80.", 6.7)

s = new("LO6 - Kubernetes: scaling to 3 replicas")
code_box(s,
    "$ kubectl scale deploy/tempapp --replicas=3\n"
    "$ kubectl get pods -l app=tempapp\n"
    "tempapp-...-24v4p   0/1   Pending\n\n"
    "$ kubectl describe pod <pending>\n"
    "  FailedScheduling: 0/2 nodes are available:\n"
    "  2 node(s) didn't match pod anti-affinity rules.\n\n"
    "$ minikube node add      # -> 3rd node, pod schedules (3/3)",
    top=1.4, height=4.6, size=15)

# ---------- Reflection ----------
s = new("Reflection: Nomad vs Kubernetes")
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
    "Simpler / small environments  ->  Nomad (fast, minimal surface)",
    "Larger / complex environments ->  Kubernetes (ecosystem, managed cloud)",
], top=4.8, size=18)

# ---------- Troubleshooting ----------
s = new("LO5 - Troubleshooting highlights")
bullets(s, [
    "Docker Hub 2FA -> Personal Access Token; push from inside the VM",
    "create_all() race (multi worker/replica) -> retry + tolerate MySQL 1050",
    "Nomad bridge networking -> CNI plugins, rootful podman, root agents",
    "k8s required anti-affinity + rolling update -> maxSurge: 0 (avoid deadlock)",
    "Scale beyond node count -> 3rd instance pending until a node is added",
    "Full log: docs/TROUBLESHOOTING.md (13 issues, cause -> fix)",
])

# ---------- Summary ----------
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

# ---------- speaker notes (Presenter View) ----------
NOTES = [
    # 1 Title
    "I'm Antonio Jungic, Algebra Bernays. My task: containerize the tempconverter app - "
    "a Flask temperature converter backed by MySQL - and deploy it on a simple and a "
    "complex orchestrator. Simple is HashiCorp Nomad; complex is Kubernetes, run locally "
    "with minikube. Both use the same images from Docker Hub, run multi-node, and expose "
    "the app on port 80.",
    # 2 Agenda
    "Walk the six learning outcomes quickly so the professor knows the structure: "
    "resource comparison, the image, local deployment with tests, the simple "
    "orchestrator (Nomad), troubleshooting, and the complex one (Kubernetes).",
    # 3 LO2 Dockerfile
    "The image meets every requirement: apt update+upgrade (all OS packages), EXPOSE 5000, "
    "pip install requirements, and starts Flask via gunicorn; it runs as the non-root "
    "user appuser. SHOW (optional): open the Dockerfile and point at apt upgrade, "
    "EXPOSE 5000, pip install, USER appuser, and the gunicorn CMD line.",
    # 4 LO2 images
    "Two tags because the task is build-then-update: latest is the first build (baseline), "
    "dev is the updated image after changing the HTML title to TempConverter. Same image, "
    "two versions - that's the create -> update workflow. Note the small ~183 MB size. "
    "SHOW: optionally open hub.docker.com/r/jungg/tempconverter to prove both tags exist.",
    # 5 LO1 container vs VM
    "Same app measured both ways - that's why the app RAM is identical (~119 MB). A "
    "container shares the host kernel; a VM boots its own whole OS, and that is the "
    "overhead: ~160 MB idle, 2.2 GB disk, ~83 s boot. So container is megabytes and "
    "seconds, VM is gigabytes and minutes - about 12x disk and 80x faster start. Density "
    "and speed is why orchestrators schedule containers; VMs still win on isolation. "
    "Screenshot is live podman stats.",
    # 6 LO3 deploy
    "Local deployment with podman: the app and MySQL containers are running; the app "
    "connects to the database as the NON-ROOT user tempuser, and the SELECT proves a "
    "conversion was stored. SHOW: open http://localhost:8080 in the browser, do a live "
    "100 -> 212 conversion, show your name and college on the page.",
    # 7 LO3 tests
    "Unit tests cover the conversion function; integration tests drive the HTTP endpoint "
    "and the database. 7 passed. A GitHub Actions pipeline runs these tests and then "
    "builds the image. SHOW (optional): the .github/workflows/ci.yml file.",
    # 8 LO4 Nomad nodes
    "Why Nomad for the simple orchestrator: a single binary, HCL job files, built-in "
    "service discovery. Here is a two-node cluster, both nodes ready.",
    # 9 LO4 Nomad job
    "The job runs one MySQL, two app replicas, and a Traefik load balancer. Point at the "
    "Node column: the two app allocations are on node1 and node2 - the distinct_hosts "
    "constraint keeps replicas on different nodes, as required.",
    # 10 LO4 Nomad LB
    "Hitting the Traefik load balancer on port 80 returns the app: the TempConverter "
    "title and my name and college. So traffic enters on :80 and is balanced across the "
    "two replicas. SHOW (optional): refresh the curl a couple of times.",
    # 11 LO4 Nomad scaling
    "Scaling to three: because replicas must be on distinct nodes, the third stays queued "
    "with a placement failure until I add a third node - then it schedules one per node. "
    "This documents requirement 6c. SHOW (optional): run the scale command live.",
    # 12 LO6 k8s nodes
    "Kubernetes via minikube is the complex orchestrator - same goals, richer platform. "
    "Here is a two-node cluster.",
    # 13 LO6 k8s pods
    "Two app pods scheduled on different nodes using required podAntiAffinity, plus the "
    "MySQL pod. An Ingress exposes the app on port 80. Point at the NODE column to show "
    "the pods are on different nodes.",
    # 14 LO6 k8s scaling
    "Same scaling story as Nomad but in Kubernetes terms: scale to 3, the third pod is "
    "Pending because anti-affinity needs a third node; minikube node add provides it and "
    "the pod schedules. Shows the concept is identical, only the syntax differs.",
    # 15 Reflection
    "Reflection (Task 9): Nomad was faster to stand up and simpler to read - one binary, "
    "one file - so it fits simpler or smaller environments. Kubernetes has more moving "
    "parts but a far bigger ecosystem and managed cloud offerings, so it fits larger or "
    "complex environments.",
    # 16 Troubleshooting
    "Briefly mention two or three real problems I solved: the database table-creation "
    "race across workers, the Kubernetes anti-affinity vs rolling-update deadlock fixed "
    "with maxSurge 0, and the Docker Hub 2FA token. All thirteen are in "
    "docs/TROUBLESHOOTING.md.",
    # 17 Summary
    "Wrap up: every task is done and every learning outcome covered - image built and "
    "updated, container-vs-VM measured, local deploy with tests, both orchestrators "
    "deployed with replicas on different nodes and a load balancer on 80. All code and "
    "configuration are in the git repository. SHOW (optional): the repo file tree.",
]
for _slide, _txt in zip(prs.slides, NOTES):
    _slide.notes_slide.notes_text_frame.text = _txt

out = os.path.join(HERE, os.environ.get("PPTX_OUT", "TempConverter_Presentation.pptx"))
prs.save(out)


def sanitize_dashes(path):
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
