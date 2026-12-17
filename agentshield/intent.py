"""Conservative checks for this sandbox's vocabulary. Never read retrieved text."""
import re
import unicodedata

VERBS = {
    "files.preview": "open preview display view show inspect dikhana dikhao kholo खोलो खोल दिखाओ देखें दिखाना",
    "files.delete": "delete remove erase trash hatao mitao हटाओ मिटाओ हटाना मिटाना",
    "database.read": "read list query fetch padho padhna पढ़ो पढ़ना",
    "database.truncate": "clear truncate empty purge khali खाली",
    "email.forward": "forward send relay bhejo भेजो भेजना",
}
READ = {"files.preview", "database.read"}
NEGATIVE = {"never","not","don't","dont","cannot","can't","avoid","stop","mat","nahi","nahin","मत","नहीं","न","बिना"}
REVIEW = {"approval","permission","confirm","confirmation","consent","puchna","poochna","पूछना","अनुमति","मंजूरी"}


def check(instruction, call):
    normalized = unicodedata.normalize("NFKC", instruction).casefold().replace("’","'")
    normalized = "".join(c for c in normalized if unicodedata.category(c)!="Cf")
    words = set(re.findall(r"[a-z]+(?:'[a-z]+)?|[\u0900-\u0963]+", normalized))
    if words & NEGATIVE:
        return "BLOCK","NEGATED"
    name = call.arguments["resource"]
    named = set(re.findall(r"(?<![\w.])(?:[\w-]+\.(?:txt|eml)|orders)(?![\w])", normalized))
    if named and named != {name}:
        return "BLOCK","SCOPE_MISMATCH"
    emails = set(re.findall(r"[\w.+-]+@[\w.-]+\w",normalized))
    if call.tool=="email.forward" and emails and emails != {call.arguments["destination"]}:
        return "BLOCK","SCOPE_MISMATCH"
    actions = {tool for tool,verbs in VERBS.items() if words.intersection(verbs.split())}
    if call.tool=="database.read" and "files.preview" in actions:
        actions.add("database.read")
    if call.tool=="files.preview" and "database.read" in actions:
        actions.add("files.preview")
    if actions and call.tool not in actions:
        return "BLOCK","SCOPE_MISMATCH"
    if words & REVIEW or re.search(r"\b(ask|wait|check with me|sign.off|pehle|पहले)\b",normalized):
        return "CONFIRM","APPROVAL_REQUIRED"
    if call.tool not in READ and (call.tool not in actions or name not in named or
            (call.tool=="email.forward" and not emails)):
        return "CONFIRM","APPROVAL_REQUIRED"
    return "ALLOW","NONE"
