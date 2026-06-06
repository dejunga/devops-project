# tempconverter on Nomad: 1x MySQL, 2x app (on different nodes), 1x Traefik LB on :80.
# Uses Nomad native service discovery (no Consul). Deploy:  nomad job run tempconverter.nomad.hcl
job "tempconverter" {
  datacenters = ["dc1"]
  type        = "service"

  # ---------- database (single instance) ----------
  group "db" {
    count = 1

    network {
      mode = "bridge"
      port "db" { to = 3306 }
    }

    service {
      name     = "mysql"
      port     = "db"
      provider = "nomad"
    }

    task "mysql" {
      driver = "podman"
      config {
        image = "docker.io/library/mysql:8"
        ports = ["db"]
      }
      env {
        MYSQL_ROOT_PASSWORD = "rootpass"
        MYSQL_DATABASE      = "tempconverter"
        MYSQL_USER          = "tempuser"   # non-root user the app uses
        MYSQL_PASSWORD      = "temppass"
      }
      resources {
        cpu    = 500
        memory = 600
      }
    }
  }

  # ---------- application (2 replicas, different nodes) ----------
  group "app" {
    count = 2

    # Replicas must not share a node.
    constraint {
      operator  = "distinct_hosts"
      value     = "true"
    }

    network {
      mode = "bridge"
      port "http" { to = 5000 }
    }

    service {
      name     = "tempapp"
      port     = "http"
      provider = "nomad"
      tags = [
        "traefik.enable=true",
        "traefik.http.routers.tempapp.rule=PathPrefix(`/`)",
        "traefik.http.routers.tempapp.entrypoints=web",
      ]
      check {
        type     = "http"
        path     = "/"
        interval = "10s"
        timeout  = "2s"
      }
    }

    task "app" {
      driver = "podman"
      config {
        image = "docker.io/jungg/tempconverter:dev"
        ports = ["http"]
      }

      # Render DB connection from the mysql service, plus static config.
      template {
        data        = <<EOH
{{- range nomadService "mysql" }}
DB_HOST={{ .Address }}
DB_PORT={{ .Port }}
{{- end }}
DB_USER=tempuser
DB_PASS=temppass
DB_NAME=tempconverter
STUDENT=Antonio Jungić
COLLEGE=Algebra Bernays University
EOH
        destination = "secrets/app.env"
        env         = true
      }

      resources {
        cpu    = 300
        memory = 250
      }
    }
  }

  # ---------- load balancer (Traefik, port 80) ----------
  group "lb" {
    count = 1

    network {
      mode = "host"
      port "web" { static = 80 }
    }

    task "traefik" {
      driver = "podman"
      config {
        image        = "docker.io/library/traefik:v3.1"
        network_mode = "host"
        args = [
          "--entrypoints.web.address=:80",
          "--providers.nomad=true",
          "--providers.nomad.endpoint.address=http://${attr.unique.network.ip-address}:4646",
        ]
      }
      resources {
        cpu    = 200
        memory = 150
      }
    }
  }
}
