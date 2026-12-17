"""Resolve the preferred title language independently of pasted conversation text."""
import locale
import os
import re
import subprocess
import sys
from functools import lru_cache


def language_code(value):
    if value in ("system", "auto"):
        return value
    if not isinstance(value, str) or not re.fullmatch(
        r"[a-zA-Z]{2,3}(?:-[a-zA-Z]{4})?(?:-(?:[a-zA-Z]{2}|[0-9]{3}))?", value
    ):
        raise ValueError("请用 system、auto 或语言代码，如 zh-CN、en、ja、zh-Hant")
    return value


@lru_cache(maxsize=1)
def system_language():
    try:
        if sys.platform == "darwin":
            data = subprocess.check_output(
                ["/usr/bin/defaults", "read", "-g", "AppleLanguages"], timeout=3, stderr=subprocess.DEVNULL)
            tag = re.findall(r'[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]+)*', data.decode("utf-8"))[0]
        elif sys.platform == "win32":
            import ctypes
            tag = locale.windows_locale[ctypes.windll.kernel32.GetUserDefaultUILanguage()]
        else:
            tag = next((os.getenv(k) for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
                        if os.getenv(k)), "") or locale.getlocale()[0] or ""
        return language_code(re.split(r"[:.@]", tag)[0].replace("_", "-"))
    except (OSError, KeyError, IndexError, ValueError, subprocess.SubprocessError):
        return "auto"


def resolve(value):
    return system_language() if value == "system" else language_code(value)


def needs_translation(topic, language):
    if not topic or "｜" not in topic:
        return False
    goal = topic.rsplit("｜", 1)[1]
    script = {"zh": r"[一-鿿]", "ja": r"[ぁ-ヿ一-鿿]", "ko": r"[가-힣]"}.get(
        language.lower().split("-")[0])
    return bool(script and not re.search(script, goal))
