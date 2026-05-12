from __future__ import annotations


def _friendly_error(e: ValueError) -> str:
    msg = str(e)
    if "not found" in msg.lower():
        if "employee" in msg.lower():
            return (
                "That staff member could not be found. "
                "Try listing employees to see who is available."
            )
        if "service" in msg.lower():
            return "That service could not be found. Try searching by name."
        if "appointment" in msg.lower() or "already cancelled" in msg.lower():
            return "That appointment could not be found or has already been cancelled."
    if "not assigned" in msg.lower():
        return (
            "That staff member is not assigned to this service. "
            "Try finding available employees first."
        )
    return msg
