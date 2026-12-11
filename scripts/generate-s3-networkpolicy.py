"""Generation des politiques reseau S3 regionales — D-10."""

import ipaddress
import json
import urllib.request

from pathlib import Path

import yaml


REGION = "eu-west-3"
SOURCE = "https://ip-ranges.amazonaws.com/ip-ranges.json"

OUTPUT = Path(
    "k8s/platform/networkpolicy-s3.yaml"
)


with urllib.request.urlopen(SOURCE, timeout=30) as response:
    document = json.load(response)


networks = {
    ipaddress.IPv4Network(entry["ip_prefix"])
    for entry in document["prefixes"]
    if entry["region"] == REGION
    and entry["service"] == "S3"
}

if not networks:
    raise RuntimeError("Aucune plage S3 regionale trouvee")

if any(network.prefixlen == 0 for network in networks):
    raise RuntimeError("Plage reseau non autorisee")


cidrs = [str(network) for network in sorted(networks)]

policies = []

for environment in ("test", "prod"):

    policies.append({
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {
            "name": "allow-s3",
            "namespace": environment,
        },
        "spec": {
            "podSelector": {
                "matchExpressions": [{
                    "key": "app.kubernetes.io/component",
                    "operator": "In",
                    "values": ["web", "worker"],
                }]
            },
            "policyTypes": ["Egress"],
            "egress": [{
                "to": [
                    {"ipBlock": {"cidr": cidr}}
                    for cidr in cidrs
                ],
                "ports": [{
                    "protocol": "TCP",
                    "port": 443,
                }],
            }],
        },
    })


OUTPUT.write_text(
    "# Source : plages IP officielles AWS\n"
    "# Region : eu-west-3 — Service : S3\n"
    + yaml.safe_dump_all(
        policies,
        sort_keys=False,
        explicit_start=True,
    )
)

print("AWS publication:", document["createDate"])
print("Regional S3 IPv4 ranges:", len(cidrs))

for cidr in cidrs:
    print(cidr)

print("PASS: Two S3 NetworkPolicies generated")
