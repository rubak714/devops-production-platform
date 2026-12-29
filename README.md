# How does Kubernetes know a Flask app is ready?

[![Local lab checks](https://github.com/rubak714/devops-production-platform/actions/workflows/ci-cd.yaml/badge.svg)](https://github.com/rubak714/devops-production-platform/actions/workflows/ci-cd.yaml)

A small Docker and Kubernetes learning project by **Rubaiya Kabir Pranti**. The repository name comes from a deployment exercise. The application is a lab example.

A customer visits `/`. Kubernetes visits `/healthz` again and again to check the process. Both need an answer, but only the customer's visit should increase the homepage counter.

## Explain it to a ten-year-old

Imagine two checkout counters in a shop. A supervisor checks whether each counter is ready before sending a customer there. That check should never count as a sale. Kubernetes asks the app whether it can answer, and Prometheus counts real visits to the homepage.

## Trace one request

| Question | Where to look | Expected behaviour |
| --- | --- | --- |
| Can the process answer? | [Flask](app/main.py) and [probes](k8s/deployment.yaml) | Readiness controls traffic. Repeated liveness failures can restart the container. |
| Where does traffic go? | [Service](k8s/service.yaml) | ClusterIP port 80 routes to the Pod's named HTTP port 5000. |
| What gets measured? | [ServiceMonitor](k8s/servicemonitor.yaml) | The monitor selects the Service and reads `/metrics` every 15 seconds. |
| What drives scaling? | [HPA](k8s/hpa.yaml) | 2 to 6 replicas with a 10% CPU target for a demo. Scaling needs a metrics source and CPU requests. |

Prometheus scraping and CPU autoscaling are separate paths. The current health endpoint checks process responsiveness only. A service with a database would need a separate readiness decision.

## Try it locally

Use Python 3.11 in an isolated environment. Run from the repository root.

```sh
python -m pip install -r app/requirements.txt PyYAML
python -m unittest discover -s tests -v
```

With Docker available you can also check the packaged app without opening a network port.

```sh
docker build -t devops-app:lab ./app
docker run --rm --network none devops-app:lab python -c "from main import app; print(app.test_client().get('/healthz').status_code)"
```

Expected output is `200`. The [CI job](.github/workflows/ci-cd.yaml) builds and tests the image on its runner. It has read-only repository access and deploys nothing.

## Evidence and limits

Three local tests passed in the Codex-assisted verification. The tests exercise HTTP requests, parse the manifests and compare their wiring. See [the assertions](tests/test_lab.py). They cannot prove that a live cluster scaled or that a monitoring operator discovered a target.

[Earlier scaling screenshot](images/hpa.png) · [Earlier Minikube notes](docs/minikube-hpa.md) · [Original cloud lab notes](https://github.com/rubak714/devops-production-platform/blob/2a559ed/README.md)

Historical notes describe earlier settings. The current manifests use a local-only image and ClusterIP. The [Terraform GKE example](terraform/main.tf) requires an explicit project ID. Cloud resources can cost money and are outside the walkthrough.

## If something breaks

- No endpoints? Compare Service selectors against Pod labels. A readiness failure can also remove Pods from traffic.
- Image unavailable? The example uses `imagePullPolicy: Never`. A local cluster would need the image loaded on its nodes.
- Graph empty? Check the named Service port and the target namespace. A ServiceMonitor also needs a compatible operator.
- Avoid exposing `/work` to the internet. This synthetic load endpoint deliberately consumes CPU.

## What I learned and my proof

I can separate two questions about the app. Can it answer a request? Has user traffic increased? The [earlier Minikube screenshot](images/hpa.png) is evidence from the scaling exercise. The [automated health check](tests/test_lab.py) verifies the counter behaviour separately. My own run of the new checks is still open.

## Remaining practice for Rubaiya

In a scratch branch, change the Service target port to an unmatched name. Run the tests, explain the failure, fix it and capture your own before-and-after output. This exercise is open.

## Credit

Rubaiya is the sole human project lead and owns the project decisions and analysis. OpenAI Codex assisted with the health endpoint, lab configuration, automated checks and this guide. Automated results are separate from personal demonstration evidence.

The beginner-friendly writing style follows the earlier [NYC Taxi Dashboard](https://github.com/rubak714/nyc-taxi-dashboard) portfolio example developed with Claude. That credit is for the reference style.
