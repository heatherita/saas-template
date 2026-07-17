from passlib.context import CryptContext
import sys

pwd_context = CryptContext(
    schemes=["bcrypt_sha256", "bcrypt"],
    deprecated="auto"
)

if len(sys.argv) < 2:
    print("Usage: docker exec -it saas-portal-backend python tests/bcrypt_pw.py 'plainpw'")
    sys.exit(1)

pw = sys.argv[1]


print(pwd_context.hash(pw))
