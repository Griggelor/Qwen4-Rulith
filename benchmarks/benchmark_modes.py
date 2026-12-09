"""Single source of truth for configured draft width and verification cap."""
MTP_MODES = tuple(f"fixed{i}" for i in range(1,8)) + ("adaptive",)
DFLASH_SPLIT = tuple(f"dflash7v{i}" for i in range(1,7))
DFLASH_MODES = tuple(f"dflash{i}" for i in range(1,8)) + DFLASH_SPLIT + ("dflashadaptive",)
DUAL_MODE = "dualadaptive" # selects one of AR/MTP/DFlash2 per cycle, not joint speculation
MODES = ("off",) + MTP_MODES + DFLASH_MODES + (DUAL_MODE,)
TIMED_MODES = ("adaptive", "dflashadaptive", DUAL_MODE)


def draft_limit(mode):
    if mode not in MODES or mode == "off":
        raise ValueError("invalid active speculation mode")
    if mode == "adaptive":
        return "4"
    if mode in ("dflashadaptive", DUAL_MODE) or mode in DFLASH_SPLIT:
        return "7"
    return mode[-1]


def verify_limit(mode):
    if mode in DFLASH_SPLIT:
        return mode[-1]
    return draft_limit(mode)


def validate_sampling_mode(mode, profile):
    if profile != "greedy" and mode in TIMED_MODES:
        raise ValueError("explicit seeded sampling requires fixed-width benchmark modes")
