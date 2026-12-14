"""Tests hors ligne de la generation des identifiants."""

import unittest

from credential_generation import (
    generate_password,
    validate_password,
    PASSWORD_LENGTH,
)

class CredentialGenerationTests(unittest.TestCase):

    def test_longueur(self):

        self.assertEqual(
            len(generate_password()),
            PASSWORD_LENGTH,
        )

    def test_composition(self):

        for _ in range(100):

            self.assertTrue(
                validate_password(generate_password())
            )

    def test_echantillon_sans_collision(self):

        passwords = {
            generate_password()
            for _ in range(1000)
        }

        self.assertEqual(len(passwords), 1000)

    def test_type_invalide(self):

        for value in (None, 123, [], {}, True):

            with self.subTest(value_type=type(value)):

                with self.assertRaises(ValueError):

                    validate_password(value)

    def test_longueur_invalide(self):

        for length in (0, 1, 16, 31, 33, 128):

            with self.subTest(length=length):

                with self.assertRaises(ValueError):

                    validate_password("a" * length)

    def test_absence_minuscule(self):

        with self.assertRaises(ValueError):

            validate_password("A1!" + "A" * 29)

    def test_absence_majuscule(self):

        with self.assertRaises(ValueError):

            validate_password("a1!" + "a" * 29)

    def test_absence_chiffre(self):

        with self.assertRaises(ValueError):

            validate_password("Aa!" + "a" * 29)

    def test_absence_caractere_special(self):

        with self.assertRaises(ValueError):

            validate_password("Aa1" + "a" * 29)

    def test_caracteres_interdits(self):

        for char in (" ", "\n", "\t", "\x00", "é"):

            with self.subTest():

                with self.assertRaises(ValueError):

                    validate_password(
                        "Aa1!" + "a" * 27 + char
                    )

if __name__ == "__main__":
    unittest.main()
