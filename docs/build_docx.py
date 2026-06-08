#!/usr/bin/env python3
"""Generate the filled project document from the Algebra Bernays template.

Keeps the template's styles, margins and section setup; replaces the
instructional body with the real project content, figures (the user's
screenshots), comparison tables, code appendices and references.

Run with the venv:  .venv\\Scripts\\python docs\\build_docx.py
Output: ..\\DevOps_Project_TempConverter_Antonio_Jungic.docx
"""
import os
import docx
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)                 # ...\tempconverter
PROJECT = os.path.dirname(REPO)              # ...\project
IMG = os.path.join(PROJECT, "images")
TPL = os.path.join(PROJECT, "project_template_algebra_bernays_EN_2025.docx")
OUT = os.path.join(PROJECT, "DevOps_Project_TempConverter_Antonio_Jungic.docx")

doc = docx.Document(TPL)

# --- clear the template body but keep the final sectPr (page setup/margins) ---
body = doc.element.body
sectPr = body.find(qn("w:sectPr"))
for child in list(body):
    if child is sectPr:
        continue
    body.remove(child)


def _move_sectpr_last():
    if sectPr is not None:
        body.remove(sectPr)
        body.append(sectPr)


def h1(text):
    doc.add_paragraph(text, style="Heading 1")


def h2(text):
    doc.add_paragraph(text, style="Heading 2")


def p(text="", bold=False, italic=False, size=11):
    par = doc.add_paragraph()
    r = par.add_run(text)
    r.font.size = Pt(size); r.bold = bold; r.italic = italic
    return par


def bullets(items):
    for it in items:
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Mm(6)
        par.add_run("•  " + it)


def figure(img_name, caption, width_in=6.3):
    path = os.path.join(IMG, img_name)
    if os.path.exists(path):
        par = doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = par.add_run()
        from docx.shared import Inches
        run.add_picture(path, width=Inches(width_in))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption); r.italic = True; r.font.size = Pt(9)


def _set_table_borders(t):
    from docx.oxml import OxmlElement
    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0"); e.set(qn("w:color"), "808080")
        borders.append(e)
    tblPr.append(borders)


def table(caption, header, rows):
    cap = doc.add_paragraph()
    r = cap.add_run(caption); r.italic = True; r.font.size = Pt(9)
    t = doc.add_table(rows=1, cols=len(header))
    _set_table_borders(t)
    for i, htext in enumerate(header):
        c = t.rows[0].cells[i]
        c.paragraphs[0].add_run(htext).bold = True
        for rn in c.paragraphs[0].runs:
            rn.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(val)
            run.font.size = Pt(9)
    doc.add_paragraph()


def code_appendix(title, rel_path):
    h2(title)
    full = os.path.join(REPO, rel_path)
    try:
        with open(full, encoding="utf-8") as f:
            lines = f.read().split("\n")
    except OSError:
        p("(file not found: " + rel_path + ")")
        return
    for line in lines:
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.line_spacing = 1.0
        run = par.add_run(line if line else " ")
        run.font.name = "Consolas"; run.font.size = Pt(8)


# ============================ TITLE ============================
ttl = doc.add_paragraph(); ttl.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = ttl.add_run("Intro to DevOps - Project\nContainerizing and Deploying the tempconverter Application")
r.bold = True; r.font.size = Pt(18)
sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Antonio Jungic  -  Algebra Bernays University"); r.font.size = Pt(12)
link = doc.add_paragraph(); link.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = link.add_run("Source code: https://github.com/dejunga/devops-project"); r.font.size = Pt(11)
doc.add_paragraph()

# ============================ ABSTRACT ============================
h1("Abstract")
p("This project takes an existing Python (Flask) web application, tempconverter, "
  "which converts temperatures and stores results in a MySQL 8 database, and turns it "
  "into a portable container image that is then deployed in several ways. The image is "
  "built, pushed to a public registry and updated. The application is first run locally "
  "with podman together with its database, validated by unit and integration tests and a "
  "small CI pipeline, and its resource use is measured against a virtual machine. It is "
  "then deployed on two container orchestration systems: a simpler one, HashiCorp Nomad, "
  "and a more complex one, Kubernetes (minikube). In both, the application is exposed on "
  "port 80 through a load balancer and runs as two replicas placed on different nodes. "
  "The document reports the procedures, results, problems encountered and a comparison of "
  "the two orchestrators.")

# ============================ INTRODUCTION ============================
h1("Introduction")
p("This section answers the five required questions.")

p("1. What is the problem we are solving?", bold=True)
p("The tempconverter application is delivered only as source code and is not "
  "containerized. The task is to package it as a container image and deploy it reliably, "
  "so it can be scaled out and run consistently across environments. The application "
  "needs a MySQL 8 database, must connect to that database as a non-root user, and must "
  "display the student name and college on its web page.")

p("2. How has this problem already been solved?", bold=True)
p("Packaging applications into containers is an established practice using the OCI image "
  "format and tools such as Docker and podman [1], [5]. Running multiple containers and "
  "keeping them available is solved by container orchestration systems; the two used here "
  "are HashiCorp Nomad [3] and Kubernetes [2]. Exposing services on a single port and "
  "balancing traffic is commonly done with a reverse proxy such as Traefik [6] or, in "
  "Kubernetes, an Ingress controller. The web application itself is built on the Flask "
  "framework [4].")

p("3. What did I do to solve the problem?", bold=True)
p("I wrote a Dockerfile to build the image, pushed it to Docker Hub and produced an "
  "updated version. I deployed the application locally with podman and a MySQL container, "
  "added automated tests and a CI pipeline, and measured container versus virtual-machine "
  "resource use. I then wrote deployment templates for Nomad and for Kubernetes and ran "
  "the application on both, each time exposing it on port 80 with two replicas on "
  "different nodes.")

p("4. What are the results and technical solutions?", bold=True)
p("All images build and run. The application connects to MySQL as a non-root user and "
  "shows the student name and college. The local deployment, the Nomad deployment and the "
  "Kubernetes deployment all serve the application successfully, with two replicas spread "
  "across nodes and a load balancer on port 80. The measurements show containers are far "
  "lighter and faster to start than a virtual machine. Details and screenshots are given "
  "in the next section.")

p("5. What are the next steps?", bold=True)
p("Possible next steps are: store database data on a managed/persistent volume in "
  "production, replace plaintext credentials with proper secrets management, add "
  "horizontal autoscaling, and move from local clusters to a managed cloud service such "
  "as AWS EKS, Azure AKS or Google GKE using the same manifests.")

# ============================ EXPLANATION ============================
h1("Explanation / What you did")

h2("1. Building the container image")
p("The image is built from a small Python base image. The Dockerfile (Appendix A) "
  "satisfies every requirement: it updates all operating-system packages, exposes TCP "
  "port 5000, installs the Python requirements, and starts the Flask application with the "
  "gunicorn WSGI server [1], [4]. For security the container runs as a non-root user. The "
  "image was pushed to Docker Hub as tempconverter:latest. After changing the HTML page "
  "title to TempConverter in templates/index.html, a second, updated image was built and "
  "pushed as tempconverter:dev. Both tags are visible in the registry and the image is "
  "only about 183 MB.")
figure("002_podman_images.png", "Illustration 1. Built images (latest and dev) available locally and on Docker Hub.")

h2("2. Container versus virtual machine (resource usage)")
p("To compare resource usage, the same application was run as a container (podman) and "
  "inside a real virtual machine (Ubuntu on VirtualBox via multipass). The application "
  "process itself uses almost the same memory in both cases, because the code is "
  "identical. The difference is the virtual machine also runs a complete guest operating "
  "system, which adds significant memory, disk and start-up time. The container shares "
  "the host kernel and is therefore much smaller and faster to start.")
table("Table 1. Resource usage: container versus virtual machine.",
      ["Metric", "Container (podman)", "Virtual machine"],
      [["Application memory (RSS)", "118.8 MB", "118.7 MB (same code)"],
       ["Total to run the app", "~119 MB (shared kernel)", "218 MB (160 MB OS + app)"],
       ["Disk footprint", "183 MB image", "2.2 GB used / 5 GB"],
       ["Start / boot time", "~1 s", "~83 s"],
       ["Isolation", "shared host kernel", "own kernel (hardware virt.)"]])
p("In short, the container is measured in megabytes and seconds while the virtual machine "
  "is measured in gigabytes and minutes: roughly twelve times less disk and about eighty "
  "times faster to start. Containers therefore win on density and speed, which is exactly "
  "why orchestrators schedule containers; virtual machines still provide stronger "
  "isolation. Figure 2 shows the live container memory use.")
figure("003_podman_stats.png", "Illustration 2. Live container resource usage (podman stats).", 6.0)

h2("3. Local deployment with podman and tests")
p("The application and a MySQL 8 database were deployed locally with podman on a shared "
  "network [5]. The database container creates a dedicated non-root user, and the "
  "application connects as that user, meeting the non-root requirement. A conversion "
  "performed on the web page is stored in the database, confirming that the application "
  "and the database work together.")
figure("004_podman_ps.png", "Illustration 3. The application and database containers running under podman.", 6.0)
figure("005_podman_exec_mysql.png", "Illustration 4. A stored conversion read back from MySQL as the non-root user tempuser.", 6.0)
p("Automated tests were added: unit tests for the conversion logic and integration tests "
  "that exercise the web endpoint together with the database. All seven tests pass. A "
  "GitHub Actions pipeline runs these tests and then builds the image, providing a simple "
  "continuous-integration workflow.")
figure("006_pytest.png", "Illustration 5. Unit and integration tests passing.", 6.0)

h2("4. Simpler orchestrator: HashiCorp Nomad")
p("Nomad was chosen as the simpler orchestrator because it is a single binary that acts "
  "as server, client and CLI, uses concise HCL job files and includes built-in service "
  "discovery without extra components [3]. A two-node cluster was created and the "
  "application deployed with one MySQL instance, two application replicas and a Traefik "
  "load balancer on port 80 [6]. The distinct_hosts constraint guarantees the two "
  "replicas run on different nodes, as required.")
figure("008_nomad_node_status.png", "Illustration 6. Nomad two-node cluster, both nodes ready.", 6.0)
figure("009_nomad_job_status_tempconverter.png", "Illustration 7. The job running: two app allocations on node1 and node2 (different nodes), plus database and load balancer.")
p("Requesting traffic on port 80 reaches the application through the Traefik load "
  "balancer, which distributes requests across the two replicas. The page shows the "
  "correct title and the student name and college.")
figure("010_curl_request.png", "Illustration 8. The application served through the Traefik load balancer on port 80.", 6.0)
p("Scaling the application to three replicas keeps the rule that each replica must run on "
  "a different node. With only two nodes the third replica stays queued with a placement "
  "failure; after adding a third node it is scheduled, one replica per node. The scaling "
  "command is: nomad job scale tempconverter app 3.")

h2("5. Complex orchestrator: Kubernetes (minikube)")
p("Kubernetes was used as the more complex orchestrator, run locally with minikube and a "
  "two-node cluster [2]. The deployment (Appendix E) contains a Secret and ConfigMap for "
  "configuration, a MySQL Deployment with a persistent volume and Service, an application "
  "Deployment with two replicas, a Service, and an Ingress that exposes the application on "
  "port 80. Required pod anti-affinity ensures the two application pods run on different "
  "nodes.")
figure("011_kubectl_get_nodes.png", "Illustration 9. Kubernetes two-node cluster.", 6.0)
figure("012_kubectl_get_pods_o_wide.png", "Illustration 10. Two application pods scheduled on different nodes, plus the MySQL pod.")
p("Scaling behaves like Nomad: scaling to three replicas leaves the third pod Pending "
  "because anti-affinity needs a third node; adding a node with minikube node add lets it "
  "schedule. The command is: kubectl scale deploy/tempapp --replicas=3. This shows the "
  "concept is the same on both systems, only the syntax differs.")

h2("6. Comparison and reflection")
p("Both orchestrators ran the same workload successfully. Nomad was faster to set up and "
  "easier to read, with a single binary and one job file. Kubernetes required more "
  "components but offers a much larger ecosystem and managed cloud services.")
table("Table 2. Nomad versus Kubernetes.",
      ["Aspect", "Nomad (simple)", "Kubernetes (complex)"],
      [["Install", "one binary", "kubectl + minikube + node images"],
       ["Bring-up", "seconds", "minutes"],
       ["Configuration", "one HCL file", "several YAML objects"],
       ["App-to-DB wiring", "service template", "Service DNS (simpler)"],
       ["Ecosystem", "smaller", "very large (Helm, operators, cloud)"]])
p("I would use Nomad for simpler or smaller environments where a small operational "
  "footprint matters, and Kubernetes for larger or more complex environments where the "
  "ecosystem and managed cloud offerings are worth the extra complexity.")

h2("7. Troubleshooting")
p("Several real problems were encountered and solved. The most important ones:")
bullets([
    "The application crashed at start-up when several workers or replicas created the "
    "database table at the same time; this was fixed by retrying and tolerating the "
    "'table already exists' error.",
    "Logging in and pushing to Docker Hub required a Personal Access Token because the "
    "account uses two-factor authentication, and the push had to be run inside the Linux "
    "virtual machine.",
    "Nomad bridge networking required installing CNI plugins and running the agents with "
    "root privileges against the rootful podman socket.",
    "In Kubernetes, a rolling update of an anti-affinity deployment deadlocked; it was "
    "fixed by setting maxSurge to 0 so no extra pod is created.",
    "Scaling beyond the number of nodes leaves the extra replica waiting until a node is "
    "added, on both orchestrators.",
])

# ============================ CONCLUSION ============================
h1("Conclusion")
p("The tempconverter application was successfully containerized and deployed in multiple "
  "ways. A working image was built, pushed and updated; the application was run locally "
  "with podman and a MySQL database, connecting as a non-root user and verified by "
  "automated tests; and resource usage was measured against a virtual machine, clearly "
  "showing the efficiency of containers. The application was then deployed on two "
  "orchestration systems, Nomad and Kubernetes, each exposing it on port 80 through a "
  "load balancer with two replicas on different nodes, and scaling was demonstrated and "
  "documented. The project shows that the same container image can be deployed across very "
  "different platforms, and that the choice of orchestrator depends on the size and "
  "complexity of the environment. Future work includes persistent storage, proper secrets "
  "management, autoscaling and deployment to a managed cloud cluster.")

# ============================ REFERENCES ============================
h1("References")
for ref in [
    "[1]  Docker Inc. (2024). Dockerfile reference. Available from: "
    "https://docs.docker.com/engine/reference/builder/",
    "[2]  The Kubernetes Authors (2024). Kubernetes Documentation. Available from: "
    "https://kubernetes.io/docs/",
    "[3]  HashiCorp (2024). Nomad Documentation. Available from: "
    "https://developer.hashicorp.com/nomad/docs",
    "[4]  Pallets (2024). Flask Documentation. Available from: "
    "https://flask.palletsprojects.com/",
    "[5]  Podman (2024). Podman Documentation. Available from: https://docs.podman.io/",
    "[6]  Traefik Labs (2024). Traefik Proxy Documentation. Available from: "
    "https://doc.traefik.io/traefik/",
]:
    par = doc.add_paragraph(); r = par.add_run(ref); r.font.size = Pt(10)

# ============================ APPENDICES ============================
h1("Appendices (source code and configuration)")
p("All source code and configuration files are available in the public Git repository at "
  "https://github.com/dejunga/devops-project. The most important files are listed below.")
code_appendix("Appendix A - Dockerfile", "Dockerfile")
code_appendix("Appendix B - compose.yaml (local podman deployment)", "compose.yaml")
code_appendix("Appendix C - app.py (application, key parts)", "app.py")
code_appendix("Appendix D - Nomad job (deploy/nomad/tempconverter.nomad.hcl)",
              os.path.join("deploy", "nomad", "tempconverter.nomad.hcl"))
code_appendix("Appendix E - Kubernetes manifests (deploy/k8s/tempconverter.yaml)",
              os.path.join("deploy", "k8s", "tempconverter.yaml"))
code_appendix("Appendix F - CI pipeline (.github/workflows/ci.yml)",
              os.path.join(".github", "workflows", "ci.yml"))

_move_sectpr_last()
doc.save(OUT)
print("SAVED:", OUT, "paragraphs:", len(doc.paragraphs))
