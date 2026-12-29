"""Exercise the application and its Kubernetes wiring without a cluster."""
import unittest
from pathlib import Path

import yaml

from app.main import REQUEST_COUNT, app


def manifest(name):
    return yaml.safe_load(Path(f"k8s/{name}.yaml").read_text(encoding="utf-8"))


class LabTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.deploy = manifest("deployment")
        self.pod = self.deploy["spec"]["template"]
        self.container = self.pod["spec"]["containers"][0]

    def test_probes_do_not_count_as_visits(self):
        counter = REQUEST_COUNT.labels(method="GET", endpoint="/")
        before = counter._value.get()
        for kind in ("readinessProbe", "livenessProbe"):
            probe = self.container[kind]["httpGet"]
            self.assertEqual(probe["port"], self.container["ports"][0]["name"])
            self.assertEqual(probe["path"], "/healthz")
            self.assertEqual(self.client.get(probe["path"]).status_code, 200)
        self.assertEqual(counter._value.get(), before)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(counter._value.get(), before + 1)

    def test_monitor_to_service_to_pod(self):
        svc = manifest("service")
        monitor = manifest("servicemonitor")["spec"]
        self.assertEqual(svc["spec"]["type"], "ClusterIP")
        self.assertEqual(svc["spec"]["selector"], self.pod["metadata"]["labels"])
        self.assertEqual(monitor["selector"]["matchLabels"], svc["metadata"]["labels"])
        port = svc["spec"]["ports"][0]
        self.assertEqual(port["targetPort"], self.container["ports"][0]["name"])
        endpoint = monitor["endpoints"][0]
        self.assertEqual(endpoint["port"], port["name"])
        response = self.client.get(endpoint["path"])
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"app_requests_total", response.data)

    def test_cpu_scaling_has_a_target_and_request(self):
        hpa = manifest("hpa")["spec"]
        self.assertEqual(hpa["scaleTargetRef"]["name"], self.deploy["metadata"]["name"])
        self.assertEqual(hpa["metrics"][0]["resource"]["name"], "cpu")
        self.assertRegex(self.container["resources"]["requests"]["cpu"], r"^[1-9]\d*m$")
        self.assertLess(hpa["minReplicas"], hpa["maxReplicas"])
