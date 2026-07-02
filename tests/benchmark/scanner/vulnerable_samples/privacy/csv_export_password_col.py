"""CC-PRV-010 — CSV export with password column."""
import csv


def export_users(writer, rows):
    writer.writerow(["email", "password_hash"])
    for row in rows:
        writer.writerow(row)
