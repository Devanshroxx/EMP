from pathlib import Path

from . import create_app, db, seed_admin


def main():
    app = create_app()
    with app.app_context():
        db.create_all()
        admin, created = seed_admin()
        action = "Created" if created else "Found existing"
        print(f"{action} Admin account: {admin.email}")
        print(f"SQLite database: {Path(app.instance_path) / 'examination_management_m1.db'}")
        print("Created tables:")
        for table_name in sorted(db.metadata.tables):
            print(f"- {table_name}")


if __name__ == "__main__":
    main()
