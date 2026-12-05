import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

# preconfigured demo accounts
# this generates them using actual auth service 

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from app.repositories.commerce_repository import CommerceRepository
from app.services.auth_service import AuthService


def main():
    demo_dir = Path(__file__).resolve().parent / "data"
    commerce_file = demo_dir / "commerce.json"

    if commerce_file.exists():
        raise SystemExit(
            "Demo commerce data already exists. Existing data was not changed."
        )

    demo_dir.mkdir(parents=True, exist_ok=True)

    for filename in ("restaurants.json", "items.json"):
        shutil.copy2(
            PROJECT_ROOT / "data" / filename,
            demo_dir / filename,
        )

    repo = CommerceRepository(path=commerce_file)
    auth = AuthService(repo=repo)

    accounts = [
        (
            "Test Customer",
            "testcart03@example.com",
            "Test123456!",
            "customer",
        ),
        (
            "Demo Admin",
            "admin@example.com",
            "Admin123456!",
            "admin",
        ),
    ]

    for name, email, password, role in accounts:
        customer = auth.register(
            SimpleNamespace(
                name=name,
                email=email,
                password=password,
                address="123 Test Street, Kelowna",
            )
        )

        db = repo.read()
        db["customers"][customer["id"]]["role"] = role
        repo.save(db)

        # Verify the generated credentials through the real login method.
        auth.login(email, password)

        print(f"Created {role} demo account: {email}")


if __name__ == "__main__":
    main()