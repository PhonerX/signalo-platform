"""Generation securisee des identifiants Signalo."""

import secrets
import string

PASSWORD_LENGTH = 32

SPECIAL_CHARACTERS = "!#$%&()*+,-.:;<=>?[]^_{|}~"

ALPHABET = (
    string.ascii_letters
    + string.digits
    + SPECIAL_CHARACTERS
)

def validate_password(password):

    if not isinstance(password, str):
        raise ValueError("Mot de passe invalide")

    if len(password) != PASSWORD_LENGTH:
        raise ValueError("Longueur non conforme")

    if any(char not in ALPHABET for char in password):
        raise ValueError("Caractere non autorise")

    conditions = (
        any(char in string.ascii_lowercase for char in password),
        any(char in string.ascii_uppercase for char in password),
        any(char in string.digits for char in password),
        any(char in SPECIAL_CHARACTERS for char in password),
    )

    if not all(conditions):
        raise ValueError("Composition non conforme")

    return True

def generate_password():

    while True:

        password = "".join(
            secrets.choice(ALPHABET)
            for _ in range(PASSWORD_LENGTH)
        )

        try:
            validate_password(password)
        except ValueError:
            continue

        return password
