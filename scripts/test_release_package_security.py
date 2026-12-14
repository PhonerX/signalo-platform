#!/usr/bin/env python3
"""Regression de securite des packages de livraison."""

import contextlib
import hashlib
import io
import json
import runpy
import subprocess
import tempfile
import unittest
import warnings
import zipfile

from pathlib import Path

from release_package_inventory import SOURCE_FILES

from release_package_metadata import (
    canonical_metadata,
    from_ci_descriptor,
)

from release_package_tools import (
    WHEEL,
    collect_tools,
    read_lock,
)


ROOT = Path(__file__).resolve().parents[1]

BUILDER = runpy.run_path(
    str(ROOT / "scripts/build-release-package.py")
)

VERIFIER = runpy.run_path(
    str(ROOT / "scripts/verify-release-package.py")
)

COMMIT = "6dd4d4ca9d0e64013114bff864b770c0371ce035"


def digest(data):

    return hashlib.sha256(data).hexdigest()


class PackageSecurityTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.archive = self.root / "package.zip"

        self.tools = self.root / "tools"

        (self.tools / "wheels").mkdir(parents=True)

        self.lock_path = self.root / "tools.lock.json"

        self.descriptor = {
            "schema_version": 1,
            "application": "signalo",
            "version": "1.1.0",
            "repository": "PhonerX/signalo-platform",
            "commit": "a" * 40,
            "execution": "123456",
            "attempt": "1",
            "region": "eu-west-3",
            "ecr_repository": "signalo",
            "tag": "1.1.0-aaaaaaaaaaaa-123456-1",
            "digest": "sha256:" + "b" * 64,
        }

        self.metadata = from_ci_descriptor(
            self.descriptor,
            COMMIT,
        )

        self.descriptor_path = self.root / "descriptor.json"

        self.descriptor_path.write_text(
            json.dumps(self.descriptor)
        )

        fixtures = {
            "kubectl": (b"kubectl-fictif", "1.36.2"),
            "requirements.lock": (b"requirements-fictifs", "1"),
            f"wheels/{WHEEL}": (b"wheel-fictive", "6.0.2"),
        }

        self.lock = {
            "schema_version": 1,
            "platform": "linux-amd64",
            "python_version": "3.12",
            "files": {},
        }

        for name, (content, version) in fixtures.items():

            (self.tools / name).write_bytes(content)

            self.lock["files"][name] = {
                "version": version,
                "size": len(content),
                "sha256": digest(content),
                "source": "fixture",
            }

        self.write_lock()

        self.files = {
            name: b"contenu fictif\n"
            for name in SOURCE_FILES
        }

        self.files["release.json"] = canonical_metadata(
            self.metadata
        )

    def write_lock(self):

        self.lock_path.write_text(
            json.dumps(self.lock)
        )

    def add_tools(self):

        with contextlib.redirect_stdout(io.StringIO()):

            self.files.update(
                collect_tools(self.tools, self.lock_path)
            )

    def refresh_checksums(self):

        self.files.pop("SHA256SUMS", None)

        self.files["SHA256SUMS"] = (
            BUILDER["checksum_manifest"](self.files)
        )

    def create(self, refresh=True):

        if refresh:

            self.refresh_checksums()

        BUILDER["create_archive"](
            self.archive,
            self.files,
        )

    def verify(self, complete=False, sha=None, commit=COMMIT):

        if sha is None:

            sha = digest(self.archive.read_bytes())

        with contextlib.redirect_stdout(io.StringIO()):

            return VERIFIER["verify"](
                self.archive,
                sha,
                commit,
                self.lock_path if complete else None,
            )

    def reject(self, message, complete=False, **kwargs):

        with self.assertRaisesRegex(ValueError, message):

            self.verify(complete=complete, **kwargs)

    def test_01_package_source_conforme(self):

        self.create()

        self.assertEqual(self.verify(), self.metadata)

    def test_02_package_complet_conforme(self):

        self.add_tools()

        self.create()

        self.assertEqual(
            self.verify(complete=True),
            self.metadata,
        )

    def test_03_empreinte_externe_incorrecte(self):

        self.create()

        self.reject(
            "Empreinte externe du package incorrecte",
            sha="0" * 64,
        )

    def test_04_commit_non_autorise(self):

        self.create()

        self.reject(
            "Commit de deploiement non autorise",
            commit="c" * 40,
        )

    def test_05_fichier_absent(self):

        self.files.pop("k8s/app/base/web.yaml")

        self.create()

        self.reject("Inventaire ZIP non conforme")

    def test_06_fichier_supplementaire(self):

        self.files["unexpected.txt"] = b"unexpected"

        self.create()

        self.reject("Inventaire ZIP non conforme")

    def test_07_chemin_parent(self):

        self.files["../unexpected.txt"] = b"unexpected"

        self.create()

        self.reject("Inventaire ZIP non conforme")

    def test_08_chemin_absolu(self):

        self.files["/unexpected.txt"] = b"unexpected"

        self.create()

        self.reject("Inventaire ZIP non conforme")

    def test_09_chemin_duplique(self):

        self.create()

        with warnings.catch_warnings():

            warnings.simplefilter("ignore", UserWarning)

            with zipfile.ZipFile(self.archive, "a") as archive:

                archive.writestr(
                    "release.json",
                    b"duplicate",
                )

        self.reject("Chemin ZIP duplique")

    def test_10_empreinte_interne_incorrecte(self):

        self.refresh_checksums()

        self.files["k8s/app/base/web.yaml"] = b"modifie"

        self.create(refresh=False)

        self.reject("Empreinte incorrecte")

    def test_11_empreinte_interne_absente(self):

        self.refresh_checksums()

        lines = self.files["SHA256SUMS"].splitlines()

        self.files["SHA256SUMS"] = (
            b"\n".join(lines[1:]) + b"\n"
        )

        self.create(refresh=False)

        self.reject(
            "Inventaire des empreintes non conforme"
        )

    def test_12_empreinte_interne_dupliquee(self):

        self.refresh_checksums()

        line = self.files["SHA256SUMS"].splitlines()[0]

        self.files["SHA256SUMS"] += line + b"\n"

        self.create(refresh=False)

        self.reject("Empreinte dupliquee")

    def test_13_empreinte_interne_malformee(self):

        self.refresh_checksums()

        self.files["SHA256SUMS"] = b"invalide\n"

        self.create(refresh=False)

        self.reject("Ligne SHA256SUMS invalide")

    def test_14_metadonnees_training(self):

        metadata = dict(self.metadata)

        metadata["delivery_mode"] = "training"

        self.files["release.json"] = json.dumps(
            metadata
        ).encode()

        self.create()

        self.reject("Champ non autorise: delivery_mode")

    def test_15_outil_modifie_empreintes_recalculees(self):

        self.add_tools()

        self.files["tools/kubectl"] = b"X" * len(
            self.files["tools/kubectl"]
        )

        self.create()

        self.reject(
            "Empreinte outil incorrecte",
            complete=True,
        )

    def test_16_taille_outil_incorrecte(self):

        self.add_tools()

        self.files["tools/kubectl"] += b"x"

        self.create()

        self.reject(
            "Taille outil incorrecte",
            complete=True,
        )

    def test_17_outil_absent(self):

        self.add_tools()

        self.files.pop("tools/kubectl")

        self.create()

        self.reject(
            "Inventaire ZIP non conforme",
            complete=True,
        )

    def test_18_package_source_interdit_en_mode_complet(self):

        self.create()

        self.reject(
            "Inventaire ZIP non conforme",
            complete=True,
        )

    def test_19_package_complet_sans_verrou(self):

        self.add_tools()

        self.create()

        self.reject("Inventaire ZIP non conforme")

    def test_20_version_python_non_autorisee(self):

        self.lock["python_version"] = "3.13"

        self.write_lock()

        with self.assertRaisesRegex(
            ValueError,
            "Version Python non autorisee",
        ):

            read_lock(self.lock_path)

    def test_21_plateforme_non_autorisee(self):

        self.lock["platform"] = "linux-arm64"

        self.write_lock()

        with self.assertRaisesRegex(
            ValueError,
            "Plateforme des outils invalide",
        ):

            read_lock(self.lock_path)

    def test_22_version_kubectl_absente(self):

        del self.lock["files"]["kubectl"]["version"]

        self.write_lock()

        with self.assertRaisesRegex(
            ValueError,
            "Version kubectl non autorisee",
        ):

            read_lock(self.lock_path)

    def test_23_outil_local_modifie(self):

        path = self.tools / "kubectl"

        path.write_bytes(b"X" * path.stat().st_size)

        with self.assertRaisesRegex(
            ValueError,
            "Empreinte outil incorrecte",
        ):

            collect_tools(
                self.tools,
                self.lock_path,
            )

    def test_24_outil_local_symbolique(self):

        path = self.tools / "kubectl"

        target = self.root / "target"

        target.write_bytes(path.read_bytes())

        path.unlink()

        path.symlink_to(target)

        with self.assertRaisesRegex(
            ValueError,
            "Outil absent ou interdit",
        ):

            collect_tools(
                self.tools,
                self.lock_path,
            )

    def custom_archive(self, name, mode, compression):

        self.refresh_checksums()

        with zipfile.ZipFile(self.archive, "w") as archive:

            for filename in sorted(self.files):

                info = zipfile.ZipInfo(filename)

                info.create_system = 3

                expected = (
                    0o100755
                    if filename.endswith(".sh")
                    or filename == "tools/kubectl"
                    else 0o100644
                )

                info.external_attr = (
                    mode if filename == name else expected
                ) << 16

                info.compress_type = (
                    compression
                    if filename == name
                    else zipfile.ZIP_STORED
                )

                archive.writestr(
                    info,
                    self.files[filename],
                )

    def test_25_lien_symbolique_zip(self):

        self.custom_archive(
            "k8s/app/base/web.yaml",
            0o120777,
            zipfile.ZIP_STORED,
        )

        self.reject("Type de fichier interdit")

    def test_26_permissions_zip_incorrectes(self):

        self.custom_archive(
            "scripts/render-signalo-prod.sh",
            0o100777,
            zipfile.ZIP_STORED,
        )

        self.reject("Permissions ZIP non conformes")

    def test_27_compression_non_autorisee(self):

        self.custom_archive(
            "k8s/app/base/web.yaml",
            0o100644,
            zipfile.ZIP_DEFLATED,
        )

        self.reject("Compression non autorisee")

    def test_28_fichier_vide(self):

        self.files["k8s/app/base/web.yaml"] = b""

        self.create()

        self.reject("Taille de fichier invalide")

    def test_29_fichier_trop_volumineux(self):

        self.files["k8s/app/base/web.yaml"] = (
            b"x" * (2 * 1024 * 1024 + 1)
        )

        self.create()

        self.reject("Taille de fichier invalide")

    def test_30_archive_existante_non_ecrasee(self):

        self.archive.write_bytes(b"original")

        with self.assertRaisesRegex(
            ValueError,
            "Le package de destination existe deja",
        ):

            self.create()

        self.assertEqual(
            self.archive.read_bytes(),
            b"original",
        )

    def test_31_constructeur_git_reproductible(self):

        # Utilisation du commit valide, sans fichiers locaux.

        first = self.root / "first.zip"

        second = self.root / "second.zip"

        with contextlib.redirect_stdout(io.StringIO()):

            for output in (first, second):

                BUILDER["build"](
                    self.descriptor_path,
                    COMMIT,
                    output,
                )

        self.assertEqual(
            first.read_bytes(),
            second.read_bytes(),
        )

        self.assertEqual(
            digest(first.read_bytes()),
            "1fae14621b8ce74ba996299eacee006eacd13ed1ae47a75550b3b21b91d085e5",
        )

    def test_32_parametres_outils_incomplets(self):

        with self.assertRaisesRegex(
            ValueError,
            "Les deux parametres outils sont obligatoires",
        ):

            BUILDER["build"](
                self.descriptor_path,
                COMMIT,
                self.archive,
                tools_dir=self.tools,
            )

        self.assertFalse(self.archive.exists())


if __name__ == "__main__":

    unittest.main()
