from datetime import date
from urllib.parse import quote


def checkin_page_url(act_id):
    return f"https://act.hoyolab.com/bbs/event/signin/zzz/{quote(str(act_id), safe='')}.html"


def select_today_reward(info, home):
    """Return the reward for the server-reported check-in day, never a guessed index."""
    if not isinstance(info, dict) or not isinstance(home, dict):
        raise RuntimeError("HoYoLAB returned an invalid check-in or rewards payload")

    is_signed = info.get("is_sign")
    if not isinstance(is_signed, bool):
        raise RuntimeError("HoYoLAB did not return a boolean is_sign status")

    today = info.get("today")
    try:
        parsed_today = date.fromisoformat(today)
    except (TypeError, ValueError):
        raise RuntimeError("HoYoLAB did not return a valid server check-in date")

    total_sign_day = info.get("total_sign_day")
    if isinstance(total_sign_day, bool) or not isinstance(total_sign_day, int) or total_sign_day < 0:
        raise RuntimeError("HoYoLAB returned an invalid total_sign_day")

    month = home.get("month")
    if isinstance(month, str) and month and month != parsed_today.strftime("%Y-%m"):
        raise RuntimeError(
            f"HoYoLAB rewards calendar month {month} does not match server date {today}; refusing to report a possibly wrong item"
        )

    awards = home.get("awards")
    if not isinstance(awards, list):
        raise RuntimeError("HoYoLAB did not return a valid rewards list")

    reward_index = total_sign_day - 1 if is_signed else total_sign_day
    if reward_index < 0 or reward_index >= len(awards):
        raise RuntimeError(
            f"Today's reward is not present in the current calendar (index {reward_index}, {len(awards)} rewards)"
        )

    if not is_signed and info.get("first_bind") is True:
        raise RuntimeError("This account needs one manual HoYoLAB check-in before automation can claim safely")

    return {
        "is_signed": is_signed,
        "today": today,
        "total_sign_day": total_sign_day,
        "reward_index": reward_index,
        "reward": awards[reward_index],
    }


def verify_claim(before, after_info):
    """Confirm the server's state changed for the same server-reported day."""
    if not isinstance(after_info, dict):
        return False
    after_count = after_info.get("total_sign_day")
    return (
        after_info.get("is_sign") is True
        and after_info.get("today") == before["today"]
        and isinstance(after_count, int)
        and not isinstance(after_count, bool)
        and after_count == before["total_sign_day"] + 1
    )


def item_proof_url(reward):
    if not isinstance(reward, dict):
        return None
    icon = reward.get("icon")
    if isinstance(icon, str) and icon.startswith(("https://", "http://")):
        return icon
    return None

