from .models import AuditLog


def log_action(db, user, action, details=None):
    audit_entry = AuditLog(
        user=user,
        action=action,
        details=details
    )

    db.add(audit_entry)
    db.commit()