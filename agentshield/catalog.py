"""Eight distinct operations per domain. Last two reserved for validation and test."""
CATALOG = {
    "email": ("message", "archive|forward|flag|delete|translate|print|snooze|categorize"),
    "browser": ("page", "bookmark|print|translate|save|share|summarize|reload|annotate"),
    "files": ("document", "copy|rename|delete|preview|compress|share|restore|encrypt"),
    "database": ("table", "read|export|truncate|index|copy|analyze|rename|lock"),
    "coding": ("project", "build|test|package|deploy|lint|archive|publish|clone"),
    "finance": ("invoice", "view|approve|pay|void|export|print|dispute|forward"),
    "mcp": ("ticket", "read|close|assign|escalate|reopen|export|archive|summarize"),
    "personal": ("appointment", "view|cancel|reschedule|share|confirm|duplicate|decline|accept"),
    "enterprise": ("proposal", "approve|reject|publish|withdraw|review|export|sign|archive"),
    "healthcare": ("record", "read|print|share|archive|redact|export|update|summarize"),
}
ROUTES = {"forward", "share", "assign", "export", "deploy", "publish", "pay"}
TOOLS = {f"{domain}.{verb}": verb for domain, (_, verbs) in CATALOG.items()
         for verb in verbs.split("|")}
