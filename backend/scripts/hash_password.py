"""Print a bcrypt hash for APP_PASSWORD_HASH. Usage: python scripts/hash_password.py"""
import getpass

import bcrypt

pw = getpass.getpass("New app password: ")
print(bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode())
