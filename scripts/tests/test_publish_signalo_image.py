#!/usr/bin/env python3

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SCRIPT = ROOT / "scripts/publish-signalo-image.sh"

SHA = "a" * 40
DIGEST = "sha256:" + "b" * 64
ACCOUNT = "123456789012"

REGISTRY = f"{ACCOUNT}.dkr.ecr.eu-west-3.amazonaws.com"


class TestPublicationSignalo(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.workdir = Path(self.temp.name)
        self.bin = self.workdir / "bin"
        self.bin.mkdir()

        self.output = self.workdir / "github-output.txt"
        self.log = self.workdir / "commandes.log"

        self.env = os.environ.copy()

        self.env.update({
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "SIGNALO_VERSION": "1.0.0",
            "GITHUB_SHA": SHA,
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "1",
            "AWS_REGION": "eu-west-3",
            "AWS_ECR_REPOSITORY": "signalo",
            "GITHUB_OUTPUT": str(self.output),
            "MOCK_LOG": str(self.log),
            "MOCK_DIGEST": DIGEST,
            "MOCK_PUSH_DIGEST": DIGEST,
            "MOCK_ARCHITECTURE": "amd64",
            "MOCK_USER": "10001:10001",
            "MOCK_LOGIN_FAIL": "0",
            "MOCK_PUSH_FAIL": "0",
        })

        # Neutralisation des appels AWS reels.

        self.create_mock("aws", """#!/usr/bin/env bash
set -euo pipefail

echo "aws $*" >> "$MOCK_LOG"

case "$1 $2" in
    "sts get-caller-identity")
        echo "123456789012"
        ;;
    "ecr get-login-password")
        if [[ "$MOCK_LOGIN_FAIL" = "1" ]]; then
            exit 1
        fi
        echo "jeton-fictif"
        ;;
    "ecr describe-images")
        echo "$MOCK_DIGEST"
        ;;
    *)
        echo "Commande AWS inattendue" >&2
        exit 1
        ;;
esac
""")

        # Neutralisation des appels Docker reels.

        self.create_mock("docker", """#!/usr/bin/env bash
set -euo pipefail

echo "docker $*" >> "$MOCK_LOG"

case "$1" in
    image)
        test "$2" = "inspect"

        case "$*" in
            *Architecture*)
                echo "$MOCK_ARCHITECTURE"
                ;;
            *Config.User*)
                echo "$MOCK_USER"
                ;;
        esac
        ;;
    login)
        cat > /dev/null
        ;;
    logout|tag)
        ;;
    push)
        if [[ "$MOCK_PUSH_FAIL" = "1" ]]; then
            exit 1
        fi
        if [[ -n "$MOCK_PUSH_DIGEST" ]]; then
            echo "tag: digest: $MOCK_PUSH_DIGEST size: 1234"
        fi
        ;;
    *)
        echo "Commande Docker inattendue" >&2
        exit 1
        ;;
esac
""")

    def create_mock(self, name, content):
        path = self.bin / name
        path.write_text(content, encoding="utf-8")
        path.chmod(0o755)

    def execute(self, *arguments, **overrides):
        env = self.env.copy()
        env.update(overrides)

        return subprocess.run(
            ["bash", str(SCRIPT), *arguments],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )

    def commands(self):
        if not self.log.exists():
            return ""
        return self.log.read_text(encoding="utf-8")

    def outputs(self):
        return dict(
            line.split("=", 1)
            for line in self.output.read_text(
                encoding="utf-8"
            ).splitlines()
        )

    def assert_rejected(self, result):
        self.assertNotEqual(
            result.returncode,
            0,
            result.stdout
        )

        self.assertFalse(self.output.exists())

    def assert_no_push(self):
        self.assertNotIn(
            "docker push ",
            self.commands()
        )

    def test_01_publication_valide(self):
        result = self.execute()

        self.assertEqual(
            result.returncode,
            0,
            result.stderr
        )

        self.assertIn(
            "PASS: Publication applicative ECR",
            result.stdout
        )

        self.assertIn("docker push ", self.commands())
        self.assertIn("docker logout ", self.commands())

    def test_02_tag_unique(self):
        result = self.execute()

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.outputs()["tag"],
            "1.0.0-aaaaaaaaaaaa-12345-1"
        )

    def test_03_tracabilite(self):
        result = self.execute()

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.outputs(),
            {
                "version": "1.0.0",
                "tag": "1.0.0-aaaaaaaaaaaa-12345-1",
                "digest": DIGEST,
                "image_reference":
                    f"{REGISTRY}/signalo@{DIGEST}",
            }
        )

        self.assertIn(f"Commit: {SHA}", result.stdout)
        self.assertIn("Execution: 12345", result.stdout)
        self.assertIn("Tentative: 1", result.stdout)

    def test_04_nouvelle_tentative(self):
        result = self.execute(
            GITHUB_RUN_ATTEMPT="2"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.outputs()["tag"],
            "1.0.0-aaaaaaaaaaaa-12345-2"
        )

    def test_05_version_absente(self):
        self.env.pop("SIGNALO_VERSION")

        self.assert_rejected(self.execute())
        self.assert_no_push()

    def test_06_version_invalide(self):
        self.assert_rejected(
            self.execute(SIGNALO_VERSION="latest")
        )
        self.assert_no_push()

    def test_07_commit_invalide(self):
        self.assert_rejected(
            self.execute(GITHUB_SHA="abc")
        )
        self.assert_no_push()

    def test_08_region_incorrecte(self):
        self.assert_rejected(
            self.execute(AWS_REGION="us-east-1")
        )
        self.assert_no_push()

    def test_09_registre_incorrect(self):
        self.assert_rejected(
            self.execute(AWS_ECR_REPOSITORY="autre")
        )
        self.assert_no_push()

    def test_10_descripteur_absent(self):
        self.assert_rejected(
            self.execute(SIGNALO_VERSION="99.99.99")
        )
        self.assert_no_push()

    def test_11_architecture_incorrecte(self):
        self.assert_rejected(
            self.execute(MOCK_ARCHITECTURE="arm64")
        )
        self.assert_no_push()

    def test_12_utilisateur_root(self):
        self.assert_rejected(
            self.execute(MOCK_USER="0:0")
        )
        self.assert_no_push()

    def test_13_echec_authentification(self):
        self.assert_rejected(
            self.execute(MOCK_LOGIN_FAIL="1")
        )
        self.assert_no_push()

    def test_14_echec_publication(self):
        self.assert_rejected(
            self.execute(MOCK_PUSH_FAIL="1")
        )

        self.assertIn("docker push ", self.commands())
        self.assertIn("docker logout ", self.commands())

        self.assertNotIn(
            "aws ecr describe-images",
            self.commands()
        )

    def test_15_digest_invalide(self):
        self.assert_rejected(
            self.execute(MOCK_DIGEST="None")
        )

        self.assertIn("docker push ", self.commands())
        self.assertIn("docker logout ", self.commands())


    def test_16_digests_differents(self):
        result = self.execute(
            MOCK_PUSH_DIGEST="sha256:" + "c" * 64
        )

        self.assert_rejected(result)

        self.assertIn(
            "FAIL: Divergence entre les digests Docker et ECR",
            result.stdout
        )

        self.assertIn("docker push ", self.commands())
        self.assertIn(
            "aws ecr describe-images",
            self.commands()
        )
        self.assertIn("docker logout ", self.commands())

    def test_17_digest_docker_absent(self):
        result = self.execute(
            MOCK_PUSH_DIGEST=""
        )

        self.assert_rejected(result)

        self.assertIn(
            "FAIL: Digest de publication Docker absent ou invalide",
            result.stdout
        )

        self.assertNotIn(
            "aws ecr describe-images",
            self.commands()
        )
        self.assertIn("docker logout ", self.commands())

    def test_18_digest_docker_invalide(self):
        result = self.execute(
            MOCK_PUSH_DIGEST="sha256:abc"
        )

        self.assert_rejected(result)

        self.assertIn(
            "FAIL: Digest de publication Docker absent ou invalide",
            result.stdout
        )

        self.assertNotIn(
            "aws ecr describe-images",
            self.commands()
        )
        self.assertIn("docker logout ", self.commands())



    def test_19_publication_training(self):

        result = self.execute(
            "training",
            "--accept-training-exception"
        )

        self.assertEqual(
            result.returncode,
            0,
            result.stdout + result.stderr
        )

        self.assertEqual(
            self.outputs()["tag"],
            "1.0.0-training-aaaaaaaaaaaa-12345-1"
        )

        self.assertEqual(
            self.outputs()["digest"],
            DIGEST
        )

        self.assertIn(
            "Promotion en production interdite",
            result.stdout
        )

    def test_20_training_nouvelle_tentative(self):

        result = self.execute(
            "training",
            "--accept-training-exception",
            GITHUB_RUN_ATTEMPT="2"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.outputs()["tag"],
            "1.0.0-training-aaaaaaaaaaaa-12345-2"
        )

    def test_21_training_sans_derogation(self):

        self.assert_rejected(
            self.execute("training")
        )

        self.assert_no_push()

    def test_22_training_derogation_invalide(self):

        self.assert_rejected(
            self.execute(
                "training",
                "--invalid"
            )
        )

        self.assert_no_push()

    def test_23_mode_inconnu(self):

        self.assert_rejected(
            self.execute("production")
        )

        self.assert_no_push()

    def test_24_standard_arguments_excedentaires(self):

        self.assert_rejected(
            self.execute(
                "standard",
                "--accept-training-exception"
            )
        )

        self.assert_no_push()

    def test_25_training_divergence_digest(self):

        result = self.execute(
            "training",
            "--accept-training-exception",
            MOCK_PUSH_DIGEST="sha256:" + "c" * 64
        )

        self.assert_rejected(result)

        self.assertIn(
            "FAIL: Divergence entre les digests Docker et ECR",
            result.stdout
        )

    def test_26_training_echec_publication(self):

        result = self.execute(
            "training",
            "--accept-training-exception",
            MOCK_PUSH_FAIL="1"
        )

        self.assert_rejected(result)

        self.assertIn(
            "docker logout ",
            self.commands()
        )

        self.assertNotIn(
            "aws ecr describe-images",
            self.commands()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
