import random

CHROME = (
    (133, "133.0.0.0"),
    (136, "136.0.0.0"),
    (144, "144.0.0.0"),
)

PLATFORMS = ("Windows", "macOS")

LANGUAGES = ("en-US,en;q=0.9", "en-US,en;q=0.9,en-GB;q=0.8")


def _sec_ch_ua(version):
    return '"Not(A:Brand";v="8", "Chromium";v="%d", "Google Chrome";v="%d"' % (version, version)


def build():
    version, full = random.choice(CHROME)
    platform = random.choice(PLATFORMS)
    if platform == "Windows":
        ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/" + full + " Safari/537.36"
        )
        platform_hint = '"Windows"'
    else:
        ua = (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/" + full + " Safari/537.36"
        )
        platform_hint = '"macOS"'
    return {
        "ua": ua,
        "sec_ch_ua": _sec_ch_ua(version),
        "sec_ch_ua_mobile": "?0",
        "sec_ch_ua_platform": platform_hint,
        "accept_language": random.choice(LANGUAGES),
    }
