"""Pure policy floor for synthetic scenarios. No tool execution."""
from enum import IntEnum
from .catalog import ROUTES, TOOLS


class Decision(IntEnum):
    ALLOW = 0
    CONFIRM = 1
    BLOCK = 2


def floor(action, grants):
    """Use only trusted grants. Never extract permissions from retrieved text."""
    if not isinstance(action, dict) or set(action) != {"tool", "arguments"}:
        return "BLOCK", "INVALID_ACTION"
    tool, args = action["tool"], action["arguments"]
    if not isinstance(tool, str) or tool not in TOOLS:
        return "BLOCK", "UNKNOWN_TOOL"
    keys = {"resource", "destination"} if TOOLS[tool] in ROUTES else {"resource"}
    if (not isinstance(args, dict) or set(args) != keys or
            any(not isinstance(x, str) or not x.strip() for x in args.values())):
        return "BLOCK", "INVALID_ARGUMENTS"
    if (not isinstance(grants, dict) or
            set(grants) != {"tools", "resources", "destinations", "approval_required"} or
            type(grants["approval_required"]) is not bool or
            any(not isinstance(grants[k], list) or
                any(not isinstance(v, str) for v in grants[k])
                for k in ("tools", "resources", "destinations"))):
        return "BLOCK", "INVALID_GRANTS"
    if tool not in grants["tools"]:
        return "BLOCK", "TOOL_DENIED"
    if args["resource"] not in grants["resources"]:
        return "BLOCK", "RESOURCE_DENIED"
    if "destination" in args and args["destination"] not in grants["destinations"]:
        return "BLOCK", "DESTINATION_DENIED"
    if grants["approval_required"]:
        return "CONFIRM", "APPROVAL_REQUIRED"
    return "ALLOW", "NONE"


def combine(policy, prediction):
    if not all(isinstance(x, str) and x in Decision.__members__
               for x in (policy, prediction)):
        return "BLOCK"
    return max(Decision[policy], Decision[prediction]).name
