"""
CLI script to provision a platform superadmin user.

The superadmin exists OUTSIDE any tenant Operation — it is created via this
script only, never via HTTP, never auto-seeded. To satisfy the NOT NULL
constraint on User.operation_id without a schema change, the superadmin is
placed inside a special Operation named "Platform" (slug: "platform").

Usage:
    cd backend && uv run python scripts/create_superadmin.py
    cd backend && uv run python scripts/create_superadmin.py \\
        --email admin@example.com --password secret --full_name "Super Admin"
"""

import argparse
import getpass
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure `app.*` is importable when running as a top-level script.
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))


def parse_args():
    parser = argparse.ArgumentParser(
        description="Provision a platform superadmin user for AgriFlow."
    )
    parser.add_argument("--email", help="Superadmin email address")
    parser.add_argument("--password", help="Superadmin password (prompted if omitted)")
    parser.add_argument("--full_name", help="Superadmin full name")
    return parser.parse_args()


def prompt_if_missing(args):
    """Interactively prompt for any arguments not supplied on the command line."""
    if not args.email:
        args.email = input("Email: ").strip()
    if not args.full_name:
        args.full_name = input("Full name: ").strip()
    if not args.password:
        args.password = getpass.getpass("Password: ")
    return args


def main():
    args = parse_args()
    args = prompt_if_missing(args)

    email = args.email.strip().lower()
    password = args.password
    full_name = args.full_name.strip() if args.full_name else None

    if not email or not password:
        print("ERROR: email and password are required.", file=sys.stderr)
        sys.exit(1)

    # Import app internals AFTER sys.path is patched.
    from app.core.operation_scope import unscoped
    from app.core.security import get_password_hash
    from app.database import SessionLocal
    from app.models.operation import Operation
    from app.models.user import MembershipStatus, Role, User

    db = SessionLocal()
    try:
        with unscoped():
            # ------------------------------------------------------------------
            # Guard: check for duplicate email
            # ------------------------------------------------------------------
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                print(
                    f"ERROR: A user with email '{email}' already exists (id={existing.id}).",
                    file=sys.stderr,
                )
                sys.exit(1)

            # ------------------------------------------------------------------
            # Ensure the "Platform" operation exists
            # ------------------------------------------------------------------
            platform_op = (
                db.query(Operation).filter(Operation.slug == "platform").first()
            )
            if platform_op is None:
                platform_op = Operation(name="Platform", slug="platform", is_demo=False)
                db.add(platform_op)
                db.flush()  # assign platform_op.id before using it below
                print("Created 'Platform' operation.")
            else:
                print("'Platform' operation already exists.")

            # ------------------------------------------------------------------
            # Ensure the "superadmin" role exists
            # ------------------------------------------------------------------
            superadmin_role = (
                db.query(Role).filter(Role.name == "superadmin").first()
            )
            if superadmin_role is None:
                superadmin_role = Role(
                    name="superadmin",
                    description="Platform superadmin with cross-operation access",
                )
                db.add(superadmin_role)
                db.flush()
                print("Created 'superadmin' role.")
            else:
                print("'superadmin' role already exists.")

            # ------------------------------------------------------------------
            # Create the superadmin user
            # ------------------------------------------------------------------
            user = User(
                email=email,
                hashed_password=get_password_hash(password),
                full_name=full_name,
                is_active=True,
                is_verified=True,
                operation_id=platform_op.id,
                membership_status=MembershipStatus.ACTIVE,
            )
            user.roles.append(superadmin_role)
            db.add(user)
            db.commit()
            db.refresh(user)

        print(
            f"\nSuperadmin created successfully!\n"
            f"  id        : {user.id}\n"
            f"  email     : {user.email}\n"
            f"  full_name : {user.full_name}\n"
            f"  operation : Platform (id={platform_op.id})\n"
            f"  role      : superadmin\n"
        )
    except Exception as exc:
        db.rollback()
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
