#!/usr/bin/env python3
"""Generation des politiques d'admission Signalo."""

import argparse
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "k8s/platform/admission-prod.yaml"

API = "admissionregistration.k8s.io/v1"

GROUP = "signalo-deploy-prod"

AUTHORIZATION_NAME = "signalo-release-authorization"

PARAMETERIZED_POLICIES = {
    "signalo-prod-deployments",
    "signalo-prod-jobs",
    "signalo-prod-configmaps",
}

IMAGE_PATTERN = (
    "^[0-9]{12}[.]dkr[.]ecr[.]eu-west-3"
    "[.]amazonaws[.]com/signalo@sha256:[a-f0-9]{64}$"
)

def literal(value):
    return json.dumps(value, ensure_ascii=True)

def validation(expression, message):
    return {
        "expression": expression,
        "message": message,
    }

def policy(name, group, version, resource, checks, variables=None):

    spec = {
        "failurePolicy": "Fail",
        "matchConstraints": {
            "matchPolicy": "Equivalent",
            "namespaceSelector": {
                "matchLabels": {
                    "kubernetes.io/metadata.name": "prod",
                },
            },
            "resourceRules": [{
                "apiGroups": [group],
                "apiVersions": [version],
                "operations": ["CREATE", "UPDATE"],
                "resources": [resource],
                "scope": "Namespaced",
            }],
        },
        "matchConditions": [{
            "name": "identite-deploiement-production",
            "expression": (
                f"{literal(GROUP)} in request.userInfo.groups"
            ),
        }],
        "validations": checks + metadata_checks(),
    }

    if name in PARAMETERIZED_POLICIES:
        spec["paramKind"] = {
            "apiVersion": "v1",
            "kind": "ConfigMap",
        }

    if variables:
        spec["variables"] = variables

    definition = {
        "apiVersion": API,
        "kind": "ValidatingAdmissionPolicy",
        "metadata": {"name": name},
        "spec": spec,
    }

    binding = {
        "apiVersion": API,
        "kind": "ValidatingAdmissionPolicyBinding",
        "metadata": {"name": name},
        "spec": {
            "policyName": name,
            "validationActions": ["Deny", "Audit"],
        },
    }

    if name in PARAMETERIZED_POLICIES:
        binding["spec"]["paramRef"] = {
            "name": AUTHORIZATION_NAME,
            "namespace": "prod",
            "parameterNotFoundAction": "Deny",
        }

    return [definition, binding]

def metadata_checks():

    return [
        validation(
            "!has(object.metadata.ownerReferences) || "
            "object.metadata.ownerReferences.size() == 0",
            "Les references de proprietaires sont interdites.",
        ),
        validation(
            "!has(object.metadata.finalizers) || "
            "object.metadata.finalizers.size() == 0",
            "Les finalizers supplementaires sont interdits.",
        ),
        validation(
            "!has(object.metadata.annotations) || "
            "object.metadata.annotations.all(k, "
            "request.operation == 'UPDATE' && "
            "has(oldObject.metadata.annotations) && "
            "k in oldObject.metadata.annotations && "
            "object.metadata.annotations[k] == "
            "oldObject.metadata.annotations[k])",
            "Les nouvelles annotations sont interdites.",
        ),
    ]


def additional_pod_checks():

    p = "variables.pod"
    c = "variables.container"

    return [
        validation(
            "!has(object.spec.template.metadata.annotations) || "
            "object.spec.template.metadata.annotations.size() == 0",
            "Les annotations du pod sont interdites.",
        ),
        validation(
            f"!has({p}.hostAliases) || "
            f"{p}.hostAliases.size() == 0",
            "Les alias de l'hote sont interdits.",
        ),
        validation(
            f"!has({p}.dnsConfig) && "
            f"{p}.dnsPolicy == 'ClusterFirst'",
            "La configuration DNS personnalisee est interdite.",
        ),
        validation(
            f"{p}.schedulerName == 'default-scheduler'",
            "Le scheduler standard est obligatoire.",
        ),
        validation(
            f"!has({p}.runtimeClassName)",
            "Une RuntimeClass personnalisee est interdite.",
        ),
        validation(
            f"!has({c}.ports) || {c}.ports.all(port, "
            "(!has(port.hostPort) || port.hostPort == 0) && "
            "(!has(port.hostIP) || port.hostIP == ''))",
            "Les ports de l'hote sont interdits.",
        ),
        validation(
            f"!has({p}.imagePullSecrets) || "
            f"{p}.imagePullSecrets.size() == 0",
            "Les secrets de registre supplementaires sont interdits.",
        ),
        validation(
            f"!has({c}.workingDir) || {c}.workingDir == ''",
            "Le repertoire de travail personnalise est interdit.",
        ),
    ]


def final_pod_checks():

    p = "variables.pod"
    c = "variables.container"

    checks = [
        validation(
            f"{c}.imagePullPolicy == 'IfNotPresent'",
            "La politique de recuperation image doit rester conforme.",
        ),
        validation(
            f"!has({p}.affinity) && "
            f"(!has({p}.nodeSelector) || "
            f"{p}.nodeSelector.size() == 0)",
            "Les contraintes de placement supplementaires sont interdites.",
        ),
        validation(
            f"!has({p}.tolerations) || "
            f"{p}.tolerations.size() == 0",
            "Les tolerations supplementaires sont interdites.",
        ),
        validation(
            f"!has({p}.shareProcessNamespace) || "
            f"!{p}.shareProcessNamespace",
            "Le partage des processus est interdit.",
        ),
        validation(
            f"!has({c}.securityContext.seccompProfile) || "
            f"{c}.securityContext.seccompProfile.type == 'RuntimeDefault'",
            "Le profil seccomp du conteneur doit rester conforme.",
        ),
        validation(
            f"!has({c}.securityContext.seLinuxOptions) && "
            f"!has({p}.securityContext.seLinuxOptions)",
            "Les substitutions SELinux sont interdites.",
        ),
        validation(
            f"!has({p}.securityContext.sysctls) || "
            f"{p}.securityContext.sysctls.size() == 0",
            "Les sysctls supplementaires sont interdits.",
        ),
        validation(
            f"!has({p}.securityContext.supplementalGroups) || "
            f"{p}.securityContext.supplementalGroups.size() == 0",
            "Les groupes supplementaires sont interdits.",
        ),
        validation(
            f"{p}.volumes.all(v, "
            "v.name != 'rds-ca' || "
            "(v.configMap.defaultMode == 292 && "
            "(!has(v.configMap.optional) || !v.configMap.optional) && "
            "(!has(v.configMap.items) || "
            "v.configMap.items.size() == 0)))",
            "La configuration du volume RDS CA doit rester conforme.",
        ),
        validation(
            f"{p}.volumes.all(v, "
            "v.name != 'tmp' || "
            "(!has(v.emptyDir.medium) || "
            "v.emptyDir.medium == ''))",
            "Le volume temporaire doit utiliser le stockage standard.",
        ),
    ]

    return checks


def component_resource_checks(component, cpu_request, cpu_limit, tmp_size):

    p = "variables.pod"
    c = "variables.container"

    checks = []

    for field, cpu, memory in (
        ("requests", cpu_request, "256Mi"),
        ("limits", cpu_limit, "512Mi"),
    ):

        resource = f"{c}.resources.{field}"

        checks.append(
            validation(
                f"has({c}.resources) && "
                f"has({resource}) && "
                f"{resource}.size() == 2 && "
                f"'cpu' in {resource} && "
                f"'memory' in {resource} && "
                f"quantity({resource}['cpu']).compareTo("
                f"quantity('{cpu}')) == 0 && "
                f"quantity({resource}['memory']).compareTo("
                f"quantity('{memory}')) == 0",
                f"Ressources {field} {component} non conformes.",
            )
        )

    checks.append(
        validation(
            f"{p}.volumes.exists_one(v, "
            "v.name == 'tmp' && "
            "has(v.emptyDir.sizeLimit) && "
            "quantity(v.emptyDir.sizeLimit).compareTo("
            f"quantity('{tmp_size}')) == 0)",
            f"Taille du volume temporaire {component} non conforme.",
        )
    )

    return checks


def topology_checks(component):

    p = "variables.pod"

    constraints = f"{p}.topologySpreadConstraints"

    checks = [
        validation(
            f"has({constraints}) && "
            f"{constraints}.size() == 2",
            f"Deux contraintes de repartition {component} obligatoires.",
        )
    ]

    for topology in (
        "kubernetes.io/hostname",
        "topology.kubernetes.io/zone",
    ):

        checks.append(
            validation(
                f"{constraints}.exists_one(t, "
                f"t.topologyKey == '{topology}' && "
                "t.maxSkew == 1 && "
                "t.whenUnsatisfiable == 'ScheduleAnyway' && "
                "t.labelSelector.matchLabels.size() == 2 && "
                "t.labelSelector.matchLabels"
                "['app.kubernetes.io/name'] == 'signalo' && "
                "t.labelSelector.matchLabels"
                "['app.kubernetes.io/component'] == "
                f"'{component}' && "
                "(!has(t.labelSelector.matchExpressions) || "
                "t.labelSelector.matchExpressions.size() == 0) && "
                "!has(t.minDomains) && "
                "(!has(t.matchLabelKeys) || "
                "t.matchLabelKeys.size() == 0))",
                f"Repartition {component} non conforme: {topology}.",
            )
        )

    return checks


def common_pod_checks():

    p = "variables.pod"
    c = "variables.container"

    return [
        validation(
            f"{p}.containers.size() == 1",
            "Un seul conteneur applicatif est autorise.",
        ),
        validation(
            f"!has({p}.initContainers) || "
            f"{p}.initContainers.size() == 0",
            "Les initContainers sont interdits.",
        ),
        validation(
            f"!has({p}.ephemeralContainers) || "
            f"{p}.ephemeralContainers.size() == 0",
            "Les conteneurs ephemeres sont interdits.",
        ),
        validation(
            f"{c}.image.matches({literal(IMAGE_PATTERN)})",
            "Une image ECR Signalo par digest est obligatoire.",
        ),
        validation(
            "params != null && has(params.data) && "
            "'IMAGE' in params.data && "
            f"{c}.image == params.data['IMAGE']",
            "L'image doit correspondre a la livraison autorisee.",
        ),
        validation(
            f"has({p}.automountServiceAccountToken) && "
            f"!{p}.automountServiceAccountToken",
            "Le montage du jeton Kubernetes est interdit.",
        ),
        validation(
            f"{p}.priorityClassName == 'signalo-prod'",
            "La priorite production est obligatoire.",
        ),
        validation(
            f"(!has({p}.hostNetwork) || !{p}.hostNetwork) && "
            f"(!has({p}.hostPID) || !{p}.hostPID) && "
            f"(!has({p}.hostIPC) || !{p}.hostIPC)",
            "Les namespaces de l'hote sont interdits.",
        ),
        validation(
            f"!has({p}.nodeName) || {p}.nodeName == ''",
            "La selection directe d'un noeud est interdite.",
        ),
        validation(
            f"has({p}.securityContext) && "
            f"{p}.securityContext.runAsNonRoot && "
            f"{p}.securityContext.runAsUser == 10001 && "
            f"{p}.securityContext.runAsGroup == 10001 && "
            f"{p}.securityContext.fsGroup == 10001 && "
            f"{p}.securityContext.seccompProfile.type == "
            "'RuntimeDefault'",
            "Le contexte de securite du pod est obligatoire.",
        ),
        validation(
            f"has({c}.securityContext) && "
            f"!{c}.securityContext.allowPrivilegeEscalation && "
            f"{c}.securityContext.readOnlyRootFilesystem && "
            f"(!has({c}.securityContext.privileged) || "
            f"!{c}.securityContext.privileged)",
            "Le contexte de securite du conteneur est obligatoire.",
        ),
        validation(
            f"{c}.securityContext.capabilities.drop == ['ALL'] && "
            f"(!has({c}.securityContext.capabilities.add) || "
            f"{c}.securityContext.capabilities.add.size() == 0)",
            "Les capacites Linux supplementaires sont interdites.",
        ),
        validation(
            f"(!has({c}.securityContext.runAsUser) || "
            f"{c}.securityContext.runAsUser == 10001) && "
            f"(!has({c}.securityContext.runAsGroup) || "
            f"{c}.securityContext.runAsGroup == 10001) && "
            f"(!has({c}.securityContext.runAsNonRoot) || "
            f"{c}.securityContext.runAsNonRoot)",
            "Le conteneur ne doit pas modifier l'identite du pod.",
        ),
        validation(
            f"!has({c}.args) || {c}.args.size() == 0",
            "Les arguments supplementaires sont interdits.",
        ),
        validation(
            f"!has({c}.lifecycle)",
            "Les hooks de cycle de vie sont interdits.",
        ),
        validation(
            f"!has({c}.stdin) || !{c}.stdin",
            "Le mode interactif est interdit.",
        ),
        validation(
            f"!has({c}.tty) || !{c}.tty",
            "Le terminal interactif est interdit.",
        ),
        validation(
            f"has({p}.volumes) && {p}.volumes.size() == 2 && "
            f"{p}.volumes.exists_one(v, "
            "v.name == 'rds-ca' && "
            "has(v.configMap) && "
            "v.configMap.name == 'signalo-rds-ca') && "
            f"{p}.volumes.exists_one(v, "
            "v.name == 'tmp' && has(v.emptyDir))",
            "Seuls les volumes RDS CA et temporaires sont autorises.",
        ),
        validation(
            f"{c}.volumeMounts.size() == 2 && "
            f"{c}.volumeMounts.exists_one(m, "
            "m.name == 'rds-ca' && "
            "m.mountPath == '/etc/ssl/certs/rds-global-bundle.pem' && "
            "m.subPath == 'rds-global-bundle.pem' && "
            "has(m.readOnly) && m.readOnly && "
            "!has(m.subPathExpr)) && "
            f"{c}.volumeMounts.exists_one(m, "
            "m.name == 'tmp' && m.mountPath == '/tmp' && "
            "!has(m.subPath) && !has(m.subPathExpr))",
            "Les montages de volumes doivent rester conformes.",
        ),
        validation(
            f"!has({c}.volumeDevices) || "
            f"{c}.volumeDevices.size() == 0",
            "Les peripheriques de stockage sont interdits.",
        ),
    ]

def secret_expression(name, secret):

    return (
        "e.name == " + literal(name) +
        " && !has(e.value) && has(e.valueFrom) && "
        "has(e.valueFrom.secretKeyRef) && "
        "e.valueFrom.secretKeyRef.name == " + literal(secret) +
        " && e.valueFrom.secretKeyRef.key == " + literal(name) +
        " && (!has(e.valueFrom.secretKeyRef.optional) || "
        "!e.valueFrom.secretKeyRef.optional) && "
        "!has(e.valueFrom.configMapKeyRef) && "
        "!has(e.valueFrom.fieldRef) && "
        "!has(e.valueFrom.resourceFieldRef)"
    )

def exact_secrets(mapping):

    c = "variables.container"

    expressions = [
        f"has({c}.env)",
        f"{c}.env.size() == {len(mapping)}",
    ]

    for name, secret in mapping.items():

        expressions.append(
            f"{c}.env.exists_one(e, "
            f"{secret_expression(name, secret)})"
        )

    return " && ".join(expressions)

def application_envfrom():

    c = "variables.container"

    return (
        f"has({c}.envFrom) && {c}.envFrom.size() == 2 && "
        f"{c}.envFrom.all(e, "
        "has(e.configMapRef) && !has(e.secretRef) && "
        "(!has(e.prefix) || e.prefix == '') && "
        "(!has(e.configMapRef.optional) || "
        "!e.configMapRef.optional)) && "
        f"{c}.envFrom.exists_one(e, "
        "e.configMapRef.name == 'signalo-config') && "
        f"{c}.envFrom.exists_one(e, "
        "e.configMapRef.name == 'signalo-storage')"
    )

def probe_checks():

    checks = []

    for probe in (
        "startupProbe",
        "readinessProbe",
        "livenessProbe",
    ):

        c = "variables.container"

        checks.append(
            validation(
                f"has({c}.{probe}) && "
                f"has({c}.{probe}.httpGet) && "
                f"!has({c}.{probe}.exec) && "
                f"!has({c}.{probe}.tcpSocket) && "
                f"!has({c}.{probe}.grpc) && "
                f"(!has({c}.{probe}.httpGet.host) || "
                f"{c}.{probe}.httpGet.host == '')",
                "Les sondes applicatives HTTP sont obligatoires.",
            )
        )

    return checks

def pod_variables():

    return [
        {
            "name": "pod",
            "expression": "object.spec.template.spec",
        },
        {
            "name": "container",
            "expression": "variables.pod.containers[0]",
        },
    ]

def deployments():

    checks = (
        common_pod_checks()
        + additional_pod_checks()
        + final_pod_checks()
        + probe_checks()
    )

    p = "variables.pod"
    c = "variables.container"

    checks.extend([
        validation(
            "object.metadata.name in "
            "['signalo-web', 'signalo-worker']",
            "Deployment de production non autorise.",
        ),
        validation(
            "object.spec.replicas == 2",
            "Deux replicas sont obligatoires.",
        ),
        validation(
            "!has(object.spec.paused) || !object.spec.paused",
            "La suspension du Deployment est interdite.",
        ),
        validation(
            "object.spec.strategy.type == 'RollingUpdate' && "
            "object.spec.strategy.rollingUpdate.maxSurge == 1 && "
            "object.spec.strategy.rollingUpdate.maxUnavailable == 0",
            "La strategie RollingUpdate doit rester conforme.",
        ),
        validation(
            application_envfrom(),
            "Les ConfigMaps applicatives autorisees sont obligatoires.",
        ),
    ])

    for component in ("web", "worker"):

        expected = {
            "DATABASE_URL": "db-app",
            "REDIS_URL": "redis",
        }

        if component == "web":
            expected["AGENT_PASSWORD"] = "agent-password"

        prefix = (
            f"object.metadata.name != 'signalo-{component}' || "
        )

        command = (
            f"(!has({c}.command) || {c}.command.size() == 0)"
            if component == "web"
            else
            f"{c}.command == ['python', '-m', 'signalo', 'worker']"
        )

        for probe in (
            "startupProbe",
            "readinessProbe",
            "livenessProbe",
        ):

            expected_path = (
                "/ready" if probe == "readinessProbe" else "/health"
            ) if component == "web" else "/metrics"

            expected_port = (
                "http" if component == "web" else "metrics"
            )

            checks.append(
                validation(
                    prefix + "(" +
                    f"{c}.{probe}.httpGet.path == "
                    + literal(expected_path)
                    + " && "
                    + f"{c}.{probe}.httpGet.port == "
                    + literal(expected_port)
                    + " && "
                    + f"{c}.{probe}.httpGet.scheme == 'HTTP' && "
                    + f"(!has({c}.{probe}.httpGet.httpHeaders) || "
                    + f"{c}.{probe}.httpGet.httpHeaders.size() == 0)"
                    + ")",
                    f"Sonde {probe} {component} non conforme.",
                )
            )

        checks.extend([
            validation(
                prefix + "(" +
                f"{p}.serviceAccountName == 'signalo-{component}' && "
                f"{c}.name == '{component}' && " +
                command +
                ")",
                f"Identite ou commande {component} non autorisee.",
            ),
            validation(
                prefix + "(" + exact_secrets(expected) + ")",
                f"References de secrets {component} non autorisees.",
            ),
            validation(
                prefix + "(" +
                "object.spec.template.metadata.labels"
                "['app.kubernetes.io/name'] == 'signalo' && "
                "object.spec.template.metadata.labels"
                "['app.kubernetes.io/component'] == "
                f"'{component}'"
                ")",
                f"Labels {component} non conformes.",
            ),
            validation(
                prefix + "(" +
                "object.spec.selector.matchLabels.size() == 2 && "
                "object.spec.selector.matchLabels"
                "['app.kubernetes.io/name'] == 'signalo' && "
                "object.spec.selector.matchLabels"
                "['app.kubernetes.io/component'] == "
                f"'{component}' && "
                "(!has(object.spec.selector.matchExpressions) || "
                "object.spec.selector.matchExpressions.size() == 0)"
                ")",
                f"Selecteur {component} non conforme.",
            ),
            validation(
                prefix +
                "object.spec.template.metadata.labels.size() == 2",
                f"Labels supplementaires {component} interdits.",
            ),
            validation(
                prefix + "(" +
                f"{c}.ports.size() == 1 && "
                f"{c}.ports[0].name == "
                + literal("http" if component == "web" else "metrics")
                + " && "
                + f"{c}.ports[0].containerPort == "
                + str(8000 if component == "web" else 9101)
                + ")",
                f"Ports applicatifs {component} non conformes.",
            ),
        ])

    checks.append(
        validation(
            "object.spec.minReadySeconds == 10 && "
            "object.spec.progressDeadlineSeconds == 300 && "
            "object.spec.revisionHistoryLimit == 2",
            "Les delais Deployment doivent rester conformes.",
        )
    )

    for component, cpu_request, grace_period in (
        ("web", "200m", 30),
        ("worker", "100m", 60),
    ):

        prefix = (
            f"object.metadata.name != 'signalo-{component}' || "
        )

        component_checks = (
            component_resource_checks(
                component,
                cpu_request,
                "500m",
                "128Mi",
            )
            + topology_checks(component)
        )

        component_checks.append(
            validation(
                "variables.pod.terminationGracePeriodSeconds == "
                + str(grace_period),
                f"Delai arret {component} non conforme.",
            )
        )

        for check in component_checks:

            checks.append(
                validation(
                    prefix + "(" + check["expression"] + ")",
                    check["message"],
                )
            )

    return policy(
        "signalo-prod-deployments",
        "apps",
        "v1",
        "deployments",
        checks,
        pod_variables(),
    )

def jobs():

    p = "variables.pod"
    c = "variables.container"

    checks = (
        common_pod_checks()
        + additional_pod_checks()
        + final_pod_checks()
    )

    checks.extend([
        validation(
            "object.metadata.name.matches("
            "'^signalo-migrate(-[a-z0-9-]+)?$')",
            "Seuls les jobs de migration sont autorises.",
        ),
        validation(
            "object.spec.completions == 1 && "
            "object.spec.parallelism == 1 && "
            "object.spec.backoffLimit == 0 && "
            "object.spec.activeDeadlineSeconds == 300",
            "Les parametres de migration doivent rester conformes.",
        ),
        validation(
            f"{p}.serviceAccountName == 'signalo-migrate' && "
            f"{p}.restartPolicy == 'Never' && "
            f"{c}.name == 'migrate' && "
            f"{c}.command == ['python', '-m', 'signalo', 'migrate']",
            "Identite ou commande de migration non autorisee.",
        ),
        validation(
            exact_secrets({
                "DATABASE_URL": "db-migrate",
            }),
            "Seul le secret PostgreSQL de migration est autorise.",
        ),
        validation(
            f"!has({c}.envFrom) || {c}.envFrom.size() == 0",
            "Les sources envFrom sont interdites pour la migration.",
        ),
        validation(
            f"!has({c}.startupProbe) && "
            f"!has({c}.livenessProbe) && "
            f"!has({c}.readinessProbe)",
            "Les sondes supplementaires sont interdites.",
        ),
        validation(
            "object.spec.template.metadata.labels"
            "['app.kubernetes.io/name'] == 'signalo' && "
            "object.spec.template.metadata.labels"
            "['app.kubernetes.io/component'] == 'migration'",
            "Les labels de migration sont obligatoires.",
        ),
    ])

    checks.extend(
        component_resource_checks(
            "migration",
            "100m",
            "250m",
            "64Mi",
        )
    )

    checks.extend([
        validation(
            "(!has(object.spec.suspend) || !object.spec.suspend) && "
            "(!has(object.spec.manualSelector) || "
            "!object.spec.manualSelector)",
            "La suspension et le selecteur manuel sont interdits.",
        ),
        validation(
            "(!has(object.spec.completionMode) || "
            "object.spec.completionMode == 'NonIndexed') && "
            "!has(object.spec.backoffLimitPerIndex) && "
            "!has(object.spec.maxFailedIndexes)",
            "Le mode execution migration doit rester conforme.",
        ),
        validation(
            "!has(object.spec.ttlSecondsAfterFinished)",
            "La suppression automatique du job est interdite.",
        ),
        validation(
            "!has(variables.pod.topologySpreadConstraints) || "
            "variables.pod.topologySpreadConstraints.size() == 0",
            "Les contraintes topologiques migration sont interdites.",
        ),
        validation(
            "!has(variables.container.ports) || "
            "variables.container.ports.size() == 0",
            "Les ports migration sont interdits.",
        ),
    ])

    return policy(
        "signalo-prod-jobs",
        "batch",
        "v1",
        "jobs",
        checks,
        pod_variables(),
    )

def services():

    checks = [
        validation(
            "object.metadata.name in "
            "['signalo-web', 'signalo-worker']",
            "Service de production non autorise.",
        ),
        validation(
            "object.spec.type == 'ClusterIP' && "
            "(!has(object.spec.externalIPs) || "
            "object.spec.externalIPs.size() == 0) && "
            "!has(object.spec.externalName)",
            "Seuls les services internes ClusterIP sont autorises.",
        ),
        validation(
            "object.spec.ports.size() == 1",
            "Un seul port de service est autorise.",
        ),
    ]

    for component, name, port in (
        ("web", "http", 8000),
        ("worker", "metrics", 9101),
    ):

        checks.append(
            validation(
                f"object.metadata.name != 'signalo-{component}' || "
                "(object.spec.selector.size() == 2 && "
                "object.spec.selector['app.kubernetes.io/name'] == "
                "'signalo' && "
                "object.spec.selector['app.kubernetes.io/component'] == "
                f"'{component}' && "
                "object.spec.ports[0].protocol == 'TCP' && "
                f"object.spec.ports[0].port == {port} && "
                f"object.spec.ports[0].targetPort == '{name}')",
                f"Configuration du service {component} non conforme.",
            )
        )

    return policy(
        "signalo-prod-services",
        "",
        "v1",
        "services",
        checks,
    )

def configmaps():

    expected = {
        "SIGNALO_ENV": "prod",
        "STORAGE_BACKEND": "s3",
        "AWS_REGION": "eu-west-3",
        "MAX_PHOTO_MB": "8",
        "LOG_LEVEL": "INFO",
        "WORKER_METRICS_PORT": "9101",
    }

    checks = [
        validation(
            "object.metadata.name in "
            "['signalo-config', 'signalo-storage']",
            "ConfigMap de production non autorisee.",
        ),
        validation(
            "!has(object.binaryData) || "
            "object.binaryData.size() == 0",
            "Les donnees binaires sont interdites.",
        ),
        validation(
            "object.metadata.name != 'signalo-config' || "
            f"(has(object.data) && object.data == {literal(expected)})",
            "La configuration applicative doit rester conforme.",
        ),
        validation(
            "object.metadata.name != 'signalo-storage' || "
            "(has(object.data) && object.data.size() == 1 && "
            "object.data['S3_BUCKET'].matches("
            "'^signalo-prod-photos-[a-z0-9]+(-[a-z0-9]+)*$') && "
            "object.data['S3_BUCKET'].size() <= 63)",
            "Un bucket de production est obligatoire.",
        ),
        validation(
            "object.metadata.name != 'signalo-storage' || "
            "(params != null && has(params.data) && "
            "'S3_BUCKET' in params.data && "
            "object.data['S3_BUCKET'] == params.data['S3_BUCKET'])",
            "Le bucket doit correspondre au stockage autorise.",
        ),
    ]

    return policy(
        "signalo-prod-configmaps",
        "",
        "v1",
        "configmaps",
        checks,
    )

def disruption_budgets():

    checks = [
        validation(
            "object.metadata.name in "
            "['signalo-web', 'signalo-worker']",
            "Budget de disruption non autorise.",
        ),
        validation(
            "has(object.spec.minAvailable) && "
            "object.spec.minAvailable == 1 && "
            "!has(object.spec.maxUnavailable)",
            "Un replica disponible est obligatoire.",
        ),
        validation(
            "object.spec.selector.matchLabels.size() == 2 && "
            "object.spec.selector.matchLabels"
            "['app.kubernetes.io/name'] == 'signalo' && "
            "object.metadata.name == "
            "'signalo-' + object.spec.selector.matchLabels"
            "['app.kubernetes.io/component'] && "
            "(!has(object.spec.selector.matchExpressions) || "
            "object.spec.selector.matchExpressions.size() == 0)",
            "Le budget doit cibler le workload autorise.",
        ),
    ]

    return policy(
        "signalo-prod-pdb",
        "policy",
        "v1",
        "poddisruptionbudgets",
        checks,
    )

def render():

    documents = (
        deployments()
        + jobs()
        + services()
        + configmaps()
        + disruption_budgets()
    )

    return (
        "# Fichier genere par scripts/generate-prod-admission.py\n"
        "# Ne pas modifier manuellement.\n"
        + yaml.safe_dump_all(
            documents,
            sort_keys=False,
            explicit_start=True,
            width=100,
        )
    )

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--check",
        action="store_true",
    )

    args = parser.parse_args()

    content = render()

    if args.check:

        if TARGET.read_text() != content:

            raise SystemExit(
                "FAIL: Politiques generees non concordantes"
            )

        print("PASS: Politiques generees concordantes")

    else:

        TARGET.write_text(
            content,
            encoding="utf-8",
        )

        print("SUCCESS: Politiques d'admission generees")

if __name__ == "__main__":
    main()
