import os
import re
import json
import platform
import random
import shutil
import tempfile
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import urllib.parse
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser, simpledialog
from tkinter import font as tkfont

# The build check runs in a separate process with disposable config and settings.
CHECK_UI = __name__ == "__main__" and sys.argv[1:] == ["--check-ui"]
if CHECK_UI:
    _check_folder = tempfile.TemporaryDirectory(prefix="AngelTune_check_")
    os.environ["LOCALAPPDATA"] = _check_folder.name

APP_NAME = "AngelTune"
APP_VERSION = "2.6"

GITHUB_REPOSITORY = "AngelNeedsSupervision/AngelTune"
GITHUB_LATEST_API = (
    "https://api.github.com/repos/"
    + GITHUB_REPOSITORY
    + "/releases/latest"
)
GITHUB_LATEST_RELEASE_URL = (
    "https://github.com/"
    + GITHUB_REPOSITORY
    + "/releases/latest"
)

GITHUB_NEW_ISSUE_URL = (
    "https://github.com/"
    + GITHUB_REPOSITORY
    + "/issues/new"
)

DEFAULT_PINNED_ACTIONS = [
    "save",
    "reload",
    "diff",
    "backup",
]

GREMLIN_MESSAGES = [
    "Ready to poke some configs. Gently. Probably. ♡",
    "No wires chewed yet. Excellent progress. :3",
    "Configs supervised. Angel... less supervised.",
    "Tiny buttons, suspiciously serious backup habits. ♡",
    "The config gremlin is awake and pretending to behave.",
    "Everything looks cute. This is clearly important engineering.",
]

HOME_ACTION_TOOLTIPS = {
    "Save changes": (
        "Writes the currently changed editor values to the loaded config files. "
        "AngelTune creates a backup before a successful save."
    ),
    "Reload from disk": (
        "Reloads Game.ini and GameUserSettings.ini from disk and discards the "
        "current unsaved editor state."
    ),
    "Config diff viewer": (
        "Shows pending changes as Current value -> New value. "
        "Opening the viewer does not write anything."
    ),
    "Create backup": (
        "Creates a manual backup of the currently loaded config files without "
        "changing the live files."
    ),
    "Undo since load": (
        "Reverts all unsaved editor changes to the last loaded or saved state. "
        "Nothing is written until you save."
    ),
    "Reset current tab": (
        "Reverts unsaved settings on the currently selected tab to the last "
        "loaded or saved values."
    ),
    "Config health check": (
        "Checks for duplicate keys, malformed known colors, invalid booleans, "
        "volume ranges, and basic numeric problems. It does not auto-repair."
    ),
    "Export diagnostics": (
        "Creates a privacy-friendly diagnostic report for troubleshooting. "
        "Text Hat text, profile IDs, and config values are excluded."
    ),
    "Report a bug": (
        "Helps create a diagnostic report and opens AngelTune's GitHub issue page."
    ),
    "About AngelTune": (
        "Shows AngelTune version, features, creator information, and disclaimer."
    ),
}

SEARCH_ALIAS_GROUPS = {
    "jack-o'-lanterns": ["jackolantern", "lanterns", "pumpkins", "kürbis", "kürbislaternen", "kuerbis"],
    "christmas": ["weihnachten", "weihnachtsevent", "winter", "xmas", "holiday", "holiday2023",
                  "snowhat", "snow pals", "snowmen", "geschenke", "rentiere", "schneemänner"],
    "fps": ["fps", "frame rate", "framerate", "frame limit", "max fps"],
    "resolution": ["resolution", "screen size", "display size", "width", "height"],
    "volume": ["volume", "audio", "sound", "loudness"],
    "hud": ["hud", "interface", "ui", "heads up display"],
    "chat": ["chat", "message", "region filter"],
    "text hat": ["text hat", "texthat", "hat text", "item text"],
    "graphics": ["graphics", "visual", "quality", "render"],
    "fullscreen": ["fullscreen", "borderless", "windowed", "display mode"],
    "mouse": ["mouse", "sensitivity", "cursor"],
    "voice": ["voice", "voice chat", "voip"],
    "workshop": ["workshop", "ugc", "custom model"],
    "condo": ["condo", "permissions", "home"],
    "privacy": ["privacy", "presence", "rich presence"],
    "backup": ["backup", "restore", "recovery"],
}

VERSION_HISTORY = [
    (
        "2.6",
        [
            "Events now has separate Christmas and Halloween panels and a read-only refresh button.",
            "Green bars show collected items. Check marks show completed quests. Expand Details for IDs.",
            "AngelTune checks for external edits before replacing a config and creates uniquely named backups.",
            "Reload and file selection now warn about unsaved edits. Failed loads clear stale settings.",
        ],
    ),
    (
        "2.5",
        [
            "Config loading now supports UTF-8, UTF-8 BOM, UTF-16 LE/BE, and preserves the original encoding and line endings when saving.",
            "Config detection and reload handling were hardened, including stale-editor prevention and external file change detection before overwrite.",
            "Saving writes only changed known keys and uses safer backup/recovery handling, including backup compare, single-setting restore, cleanup, and crash recovery.",
            "Added config diff, health check, compatibility check, unknown-key discovery, and value-source inspection tools.",
            "Search/navigation now includes aliases, reliable target scrolling/highlighting, favorites folders, and config-key context actions.",
            "Preset/profile changes can be previewed before saving, and Random Text Hat monitoring remains opt-in with no polling while disabled.",
            "GitHub update checking is explicit opt-in at startup and now supports release notes plus ZIP asset discovery/download assistance.",
            "Runtime UI behavior was improved with tooltips, keyboard shortcuts, compact mode, working UI scaling, and isolated dropdown mouse-wheel scrolling.",
            "Recent Activity and diagnostics now keep meaningful config-change details, session grouping, and exported-file path handling.",
        ],
    ),
    (
        "2.4",
        [
            "Baseline public release before the v2.5 technical update.",
        ],
    ),
]


THEME_LABELS = {
    "angel": "Angel",
    "soft": "Angel Soft",
    "dark": "Angel Dark",
    "neon": "Angel Neon",
    "default": "Default",
}

THEME_DESCRIPTIONS = {
    "angel": "Original plum and pink AngelTune look.",
    "soft": "Light blush pink with softer panels and contrast.",
    "dark": "Deeper plum and near-black for a darker Angel look.",
    "neon": "Dark purple with brighter pink and violet accents.",
    "default": "Use the normal Windows / system ttk appearance.",
}

THEME_PALETTES = {
    "angel": {
        "bg": "#21151D",
        "panel": "#32202A",
        "panel2": "#422837",
        "fg": "#FFEAF1",
        "muted": "#DDAFC0",
        "field": "#FFF1F5",
        "field_fg": "#3B1E2A",
        "accent": "#F07BA7",
        "accent_hover": "#FF95BC",
        "accent_dark": "#9D4268",
        "button": "#6D304C",
        "button_hover": "#88405F",
        "border": "#B95D82",
        "selection": "#F2A1BE",
        "selection_fg": "#2D1720",
    },
    "soft": {
        "bg": "#F7E8EE",
        "panel": "#FFF4F8",
        "panel2": "#F1D7E2",
        "fg": "#432433",
        "muted": "#8D6474",
        "field": "#FFFFFF",
        "field_fg": "#3B1E2A",
        "accent": "#D85E91",
        "accent_hover": "#EE7CA8",
        "accent_dark": "#B34374",
        "button": "#E8B3C8",
        "button_hover": "#DC98B4",
        "border": "#D88BAA",
        "selection": "#F1A7C4",
        "selection_fg": "#3B1E2A",
    },
    "dark": {
        "bg": "#120B11",
        "panel": "#1C111A",
        "panel2": "#281724",
        "fg": "#FFEAF4",
        "muted": "#C28FA5",
        "field": "#2F1B29",
        "field_fg": "#FFEAF4",
        "accent": "#FF6FA9",
        "accent_hover": "#FF9CC3",
        "accent_dark": "#8B315A",
        "button": "#3A2031",
        "button_hover": "#573047",
        "border": "#71364F",
        "selection": "#BD4B79",
        "selection_fg": "#FFF5F9",
    },
    "neon": {
        "bg": "#100819",
        "panel": "#1A0D29",
        "panel2": "#25123A",
        "fg": "#FFF4FF",
        "muted": "#D2A7F4",
        "field": "#160B23",
        "field_fg": "#FFF4FF",
        "accent": "#FF4FD8",
        "accent_hover": "#FF8BE8",
        "accent_dark": "#8D33D8",
        "button": "#3D1B5C",
        "button_hover": "#59277F",
        "border": "#B44CFF",
        "selection": "#6B3DEB",
        "selection_fg": "#FFFFFF",
    },
}

BUILTIN_PROFILE_PRESETS = {
    "Angel": {
        "description": "Cute HUD styling with Angel pink UI colors.",
        "hud_style": "Cute",
        "colors_hex": {
            "Inventory.Color": "#F07BA7",
            "HUD.KeyPrompt.Color": "#F07BA7",
            "Item.TextHatColor": "#F07BA7",
        },
    },
    "Minimal HUD": {
        "description": "Cuts down several HUD elements for a cleaner view.",
        "game_vars": {
            "HUD.EnableFloatingChat": False,
            "HUD.PlayerNames.AlwaysShow": False,
            "HUD.ShowLeaderboards": False,
            "HUD.ShowAwards": False,
            "HUD.KeyPrompt.Flash": False,
        },
    },
    "Performance": {
        "description": "Disables several optional visual effects that can cost performance.",
        "game_vars": {
            "Graphics.AOEnabled": False,
            "Graphics.DecalsEnabled": False,
            "Graphics.EnableWeatherParticles": False,
            "Graphics.EnableWeatherScenery": False,
            "Graphics.ShowMediaDynamicLights": False,
            "Graphics.PlaceableDynamicLights": False,
            "Graphics.GunFlashEnabled": False,
        },
    },
    "Pretty": {
        "description": "Enables several optional visual effects for a prettier presentation.",
        "game_vars": {
            "Graphics.AOEnabled": True,
            "Graphics.DecalsEnabled": True,
            "Graphics.EnableWeatherParticles": True,
            "Graphics.EnableWeatherScenery": True,
            "Graphics.ShowMediaDynamicLights": True,
            "Graphics.PlaceableDynamicLights": True,
            "Graphics.GunFlashEnabled": True,
        },
    },
    "Streamer": {
        "description": "Reduces a few chat/UI distractions while recording or streaming.",
        "game_vars": {
            "Chat.EnableGlobalChat": False,
            "Chat.EnableURLs": False,
            "HUD.EnableFloatingChat": False,
        },
    },
}

HUD_STYLES = {
    "Default": "NewEnumerator0",
    "TU Alpha": "NewEnumerator5",
    "Minimalistic": "NewEnumerator6",
    "Cute": "NewEnumerator7",
    "Cursive": "NewEnumerator8",
}
HUD_STYLES_REV = {v: k for k, v in HUD_STYLES.items()}

DEFAULT_PATH = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "Tower"
    / "Saved"
    / "Config"
    / "WindowsNoEditor"
    / "Game.ini"
)

DEFAULT_USER_SETTINGS_PATH = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "Tower"
    / "Saved"
    / "Config"
    / "WindowsNoEditor"
    / "GameUserSettings.ini"
)


def detect_tower_config_paths():
    """Return the most likely active Tower Unite config pair.

    Tower Unite normally uses WindowsNoEditor, but AngelTune also checks other
    immediate platform config folders so it does not silently load an older
    file if the active folder changes.
    """
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    base = local / "Tower" / "Saved" / "Config"

    dirs = []
    preferred_names = ("WindowsNoEditor", "Windows")
    for name in preferred_names:
        d = base / name
        if d not in dirs:
            dirs.append(d)

    try:
        if base.exists():
            for d in base.iterdir():
                if d.is_dir() and d not in dirs:
                    dirs.append(d)
    except OSError:
        pass

    candidates = []
    for d in dirs:
        game = d / "Game.ini"
        gus = d / "GameUserSettings.ini"
        existing = [p for p in (game, gus) if p.exists()]
        if not existing:
            continue
        try:
            newest = max(p.stat().st_mtime for p in existing)
        except OSError:
            newest = 0
        # Prefer a complete pair, then the newest files on disk.
        candidates.append((2 if len(existing) == 2 else 1, newest, game, gus))

    if not candidates:
        return DEFAULT_PATH, DEFAULT_USER_SETTINGS_PATH

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    _complete, _mtime, game, gus = candidates[0]
    return game, gus


def file_modified_text(path):
    try:
        stamp = datetime.fromtimestamp(Path(path).stat().st_mtime)
        return stamp.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "not found"

DISPLAY_MODE_LABELS = {
    "Fullscreen": "0",
    "Borderless Windowed": "1",
    "Windowed": "2",
}
DISPLAY_MODE_VALUES = {v: k for k, v in DISPLAY_MODE_LABELS.items()}

COMMON_RESOLUTIONS = [
    "1280 x 720",
    "1600 x 900",
    "1920 x 1080",
    "2560 x 1080",
    "2560 x 1440",
    "3440 x 1440",
    "3840 x 2160",
]

def application_install_dir():
    """Directory beside AngelTune.exe, or beside the source file when developing."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


INSTALL_DIR = application_install_dir()
PORTABLE_FLAG_PATH = (Path(_check_folder.name) if CHECK_UI else INSTALL_DIR) / "portable.flag"
PORTABLE_DATA_DIR = INSTALL_DIR / "AngelTune_Data"
DEFAULT_APP_SETTINGS_DIR = (
    Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AngelTune"
)
APP_SETTINGS_DIR = (
    PORTABLE_DATA_DIR if PORTABLE_FLAG_PATH.exists() else DEFAULT_APP_SETTINGS_DIR
)
APP_SETTINGS_FILE = APP_SETTINGS_DIR / "settings.json"

BUILTIN_COLOR_PRESETS = {
    "Angel Pink": "#F07BA7",
    "Soft Pink": "#F2A1BE",
    "Deep Berry": "#9D4268",
    "Lavender": "#C7A7FF",
    "Purple": "#A56BFF",
    "White": "#FFFFFF",
    "Black": "#000000",
}


def version_tuple(value):
    """Turn tags like v2.10, 2.9.1 or AngelTune-v3.0 into comparable numbers."""
    match = re.search(r"(\d+(?:\.\d+)+)", str(value))
    if not match:
        return ()
    return tuple(int(part) for part in match.group(1).split("."))


def compare_versions(left, right):
    """Return -1, 0 or 1 for numeric dotted versions."""
    a = version_tuple(left)
    b = version_tuple(right)
    if not a or not b:
        return 0
    size = max(len(a), len(b))
    a += (0,) * (size - len(a))
    b += (0,) * (size - len(b))
    return (a > b) - (a < b)


def active_app_settings_dir():
    return PORTABLE_DATA_DIR if PORTABLE_FLAG_PATH.exists() else DEFAULT_APP_SETTINGS_DIR


def active_app_settings_file():
    return active_app_settings_dir() / "settings.json"


def load_app_settings():
    try:
        settings_file = active_app_settings_file()
        if settings_file.exists():
            data = json.loads(settings_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def save_app_settings(data):
    try:
        settings_dir = active_app_settings_dir()
        settings_file = settings_dir / "settings.json"
        settings_dir.mkdir(parents=True, exist_ok=True)
        settings_file.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except Exception:
        return False


# Player-emote display names documented in the Tower Unite emote menu /
# official update notes. The exact Game.ini shortcut token is not publicly
# documented for every display name, so the editor deliberately keeps UI
# names separate from verified shortcut IDs.
EMOTE_DISPLAY_NAMES = {
    "Dances": [
        "Chill Dance",
        "The Wave",
        "Squat Kick",
        "Spooky Dance",
        "Dab Loop",
        "Frog",
        "Lighter Sway",
        "Rough Convict",
        "Vibin'",
    ],
    "General": [
        "Cheer",
        "Disappointed",
        "Pointing",
        "Shrug",
        "Waiting",
        "Agree",
        "Disagree",
        "Dab",
        "Facepalm",
        "Worship",
        "Wave (far)",
        "Wave (near)",
        "Peace",
        "Clap",
    ],
    "Special": [
        "Fireball",
        "Golf Drive",
        "Anonymous",
        "T Pose",
        "Face Splat",
    ],
    "Poses": [
        "Sleep",
        "Sit",
        "Lay Back",
        "Thinker",
    ],
}

# These exact tokens are verified from the user's Game.ini.
VERIFIED_EMOTE_SHORTCUT_IDS = ["layback", "Sit", "sleep", "anonymous"]

COLOR_KEYS = {
    "Inventory color": "Inventory.Color",
    "Key prompt color": "HUD.KeyPrompt.Color",
    "Friend name color": "HUD.PlayerNames.FriendColor",
    "Name outline color": "HUD.PlayerNames.OutlineColor",
}

FLOAT_KEYS = {
    "Graphics.UIScale",
    "Graphics.FOV",
    "Graphics.Gamma",
    "Camera.ViewBob",
    "Graphics.MirrorResolution",
    "Lobby.PlayerFadeAmount",
    "Nightclub.Brightness",
    "Gameplay.MouseSensitivity",
    "Gamepad.Sensitivity",
}

INT_KEYS = {
    "Graphics.ResolutionScale",
    "Chat.Width",
    "Graphics.MediaResolution",
    "Graphics.HighQualityShaders",
    "Graphics.HighQualityShaders2",
    "Graphics.OceanQuality",
    "Settings.AAMode",
    "Graphics.IconScale",
    "Graphics.WaterSimulation",
    "Workshop.CacheLimit",
    "Canvas.DiskCacheLimit",
    "Canvas.SafetyLevel",
    "Condo.MaxBackups",
    "Libretro.ResolutionScale",
}

VOLUME_KEYS = [
    ("Master volume", "Volume.MasterVolume"),
    ("Music volume", "Volume.MusicVolume"),
    ("Effects volume", "Volume.EffectVolume"),
    ("Instrument volume", "Volume.InstrumentVolume"),
    ("Voice volume", "Volume.VoiceVolume"),
    ("Media volume", "Volume.MediaVolume"),
    ("Noise Maker volume", "Volume.NoiseMakerVolume"),
    ("Plaza music volume", "Volume.PlazaMusicVolume"),
    ("Sound Emitter volume", "Volume.SoundEmitterVolume"),
    ("Workshop sound volume", "Volume.WorkshopSoundVolume"),
    ("Musical items volume", "Volume.MusicalItemsVolume"),
    ("Achievement unlock volume", "Volume.AchievementUnlockVolume"),
    ("Weapon volume", "Volume.WeaponVolume"),
    ("Voice-over volume", "Volume.VOVolume"),
    ("Tower Media volume", "MediaVolume"),
]

ITEM_COLOR_KEYS = {
    "Text Hat color": "Item.TextHatColor",
    "Vehicle color": "Item.VehicleColor",
    "RC vehicle color": "Item.RCColor",
    "Generic item color": "Item.Generic",
    "Libretro portable color 1": "Item.LibretroPortableColor",
    "Libretro portable color 2": "Item.LibretroPortableColor2",
    "Libretro portable color 3": "Item.LibretroPortableColor3",
    "Libretro portable color 4": "Item.LibretroPortableColor4",
    "Libretro portable color 5": "Item.LibretroPortableColor5",
}


TEXT_HAT_SYMBOLS = [
    ("♡  Heart outline", "♡"),
    ("♥  Heart", "♥"),
    ("❤  Heavy heart", "❤"),
    ("❥  Rotated heart", "❥"),
    ("ღ  Curly heart", "ღ"),
    ("★  Star", "★"),
    ("☆  Star outline", "☆"),
    ("✦  Sparkle", "✦"),
    ("✧  Sparkle outline", "✧"),
    ("♪  Music note", "♪"),
    ("♫  Music notes", "♫"),
    ("☾  Moon", "☾"),
    ("☀  Sun", "☀"),
    ("✿  Flower", "✿"),
    ("❀  Flower outline", "❀"),
    (":3  Cat face", ":3"),
    (";3  Wink cat face", ";3"),
    ("^_^  Happy face", "^_^"),
    (">_<  Scrunched face", ">_<"),
    ("UwU", "UwU"),
    ("OwO", "OwO"),
    ("(｡♥‿♥｡)", "(｡♥‿♥｡)"),
    ("(づ｡◕‿‿◕｡)づ", "(づ｡◕‿‿◕｡)づ"),
]
TEXT_HAT_SYMBOL_MAP = dict(TEXT_HAT_SYMBOLS)

# Game.ini retains the Holiday2023 namespace in the 2026 event.
# Each entry is (exact saved name, display label, confirmed 2026 target).
CHRISTMAS_QUESTS = (
    ("Holiday2023.SnowHat", "Snow pal hats", 25),
    ("Holiday2023.Presents", "Presents", 32),
    ("Holiday2023.Reindeer", "Reindeer", 9),
)
CHRISTMAS_TARGET = sum(target for _, _, target in CHRISTMAS_QUESTS)

HALLOWEEN_CHARACTER_TOTAL = 10
HALLOWEEN_BONES_TOTAL = 10
HALLOWEEN_PUPPY_TOTAL = 1
HALLOWEEN_LANTERN_TOTAL = 131
HALLOWEEN_LANTERN_KEY = "Halloween2020.JackOLantern"

HALLOWEEN_CHARACTER_NAMES = [
    "Reggie",
    "Charles",
    "Rachael",
    "Spooksby",
    "Barney",
    "King Arthritis",
    "Cerebrum Gigantus",
    "Luceyefer",
    "Gabreyeal",
    "Dire Chad",
]

HALLOWEEN_PROGRESS_ID_TO_NAME = {
    "FlamingCow": "Reggie",
    "Pumpkin": "Charles",
    "Skull": "Rachael",
    "Ghost": "Spooksby",
    "ScaryBanana": "Barney",
    "Skeleton": "King Arthritis",
    "EyeBat": "Luceyefer",
    "AngelEye": "Gabreyeal",
    "Spider": "Dire Chad",
    "Brain": "Cerebrum Gigantus",
}

BACKUP_FOLDER_NAME = "AngelTune_Backups"
PRESET_FOLDER_NAME = "AngelTune_Presets"

# Older releases used these names. AngelTune keeps reading them so existing
# backups and presets are not lost when upgrading.
LEGACY_BACKUP_FOLDER_NAME = "TowerUniteConfigTool_Backups"
LEGACY_PRESET_FOLDER_NAME = "TowerUniteConfigTool_Presets"

PRESET_SCHEMA_VERSION = 1


HUD_PREVIEW_FILES = {
    "Default": "hud_default.png",
    "TU Alpha": "hud_tu_alpha.png",
    "Minimalistic": "hud_minimalistic.png",
    "Cute": "hud_cute.png",
    "Cursive": "hud_cursive.png",
}


def resource_path(*parts):
    """Resolve bundled assets both from source and from a PyInstaller EXE."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base.joinpath(*parts)


def is_tower_running():
    if os.name != "nt":
        return False
    try:
        p = subprocess.run(
            ["tasklist"],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=3,
        )
        text = p.stdout.lower()
        return ("tower-win64-shipping.exe" in text) or ("\ntower.exe" in text)
    except Exception:
        return False


def read_text_preserving(path: Path):
    """Read an Unreal config without losing its original text encoding.

    Tower Unite/Unreal can write an INI as UTF-16 when Unicode characters are
    present (for example in a Text Hat). Older AngelTune builds treated such
    files as cp1252, which made every key look different because of embedded
    NUL bytes. The UI then appeared to contain only defaults.
    """
    data = path.read_bytes()

    if data.startswith(b"\xff\xfe"):
        encoding = "utf-16-le-bom"
        text = data[2:].decode("utf-16-le")
    elif data.startswith(b"\xfe\xff"):
        encoding = "utf-16-be-bom"
        text = data[2:].decode("utf-16-be")
    elif data.startswith(b"\xef\xbb\xbf"):
        encoding = "utf-8-sig"
        text = data.decode("utf-8-sig")
    else:
        nul_ratio = (data.count(b"\x00") / len(data)) if data else 0.0
        if nul_ratio > 0.20:
            even_nuls = data[0::2].count(0)
            odd_nuls = data[1::2].count(0)
            if odd_nuls >= even_nuls:
                encoding = "utf-16-le"
                text = data.decode("utf-16-le")
            else:
                encoding = "utf-16-be"
                text = data.decode("utf-16-be")
        else:
            try:
                text = data.decode("utf-8")
                encoding = "utf-8"
            except UnicodeDecodeError:
                text = data.decode("cp1252")
                encoding = "cp1252"

    newline = "\r\n" if "\r\n" in text else "\n"
    return text, encoding, newline


def config_bytes(text, encoding):
    # Reconstruct the exact input including its BOM and any mixed line endings.
    if encoding == "utf-16-le-bom":
        return b"\xff\xfe" + text.encode("utf-16-le")
    if encoding == "utf-16-be-bom":
        return b"\xfe\xff" + text.encode("utf-16-be")
    return text.encode(encoding)


def require_unchanged(path, expected):
    try:
        actual = path.read_bytes()
    except FileNotFoundError:
        actual = None
    if actual != expected:
        raise OSError(
            f"{path.name} changed on disk or was moved. This file was not overwritten. "
            "Review your edits, then reload the current file before saving again."
        )


def atomic_config_write(path, data, *, expected):
    # Keep the temporary file on the same filesystem and close it before Windows replaces it.
    target = path.resolve()
    require_unchanged(target, expected)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=target.parent, prefix=f".{target.name}.", suffix=".tmp", delete=False
        ) as handle:
            temp = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if expected is not None:
            shutil.copymode(target, temp)
        require_unchanged(target, expected)
        os.replace(temp, target)
        temp = None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def write_text_preserving(path, text, encoding, newline, *, original):
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if newline == "\r\n":
        normalized = normalized.replace("\n", "\r\n")
    atomic_config_write(path, config_bytes(normalized, encoding),
                        expected=config_bytes(original, encoding))
    return normalized


def parse_key_values(text):
    values = {}
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    for raw in normalized.split("\n"):
        raw = raw.replace("\x00", "").lstrip("\ufeff")
        if not raw or raw.lstrip().startswith(("#", ";", "[")) or "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        key = key.strip().lstrip("\ufeff")
        values[key] = value.strip()
    return values


def replace_key(text, key, value):
    # Only replace an existing exact key. Never invent unknown config keys.
    pattern = re.compile(rf"(?m)^({re.escape(key)}\s*=).*$")
    if not pattern.search(text):
        return text, False
    return pattern.sub(lambda m: f"{m.group(1)}{value}", text, count=1), True


def delete_key(text, key):
    """Remove one exact config override so the game can fall back to its built-in default."""
    pattern = re.compile(rf"(?m)^{re.escape(key)}\s*=.*(?:\r?\n|$)")
    if not pattern.search(text):
        return text, False
    return pattern.sub("", text, count=1), True


RGBA_RE = re.compile(
    r"\(\s*R=([0-9.+-]+)\s*,\s*G=([0-9.+-]+)\s*,\s*B=([0-9.+-]+)\s*,\s*A=([0-9.+-]+)\s*\)"
)


def parse_rgba(value):
    m = RGBA_RE.fullmatch(value.strip())
    if not m:
        return (1.0, 1.0, 1.0, 1.0)
    vals = tuple(max(0.0, min(1.0, float(x))) for x in m.groups())
    return vals


def rgba_to_hex(rgba):
    r, g, b, _ = rgba
    return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))


def hex_to_rgb01(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def normalize_hex_color(value):
    """Accept RGB/RRGGBB with or without # and return canonical #RRGGBB."""
    h = str(value).strip().lstrip("#")

    if re.fullmatch(r"[0-9A-Fa-f]{3}", h):
        h = "".join(ch * 2 for ch in h)

    if not re.fullmatch(r"[0-9A-Fa-f]{6}", h):
        raise ValueError("HEX color must be #RRGGBB (or #RGB).")

    return "#" + h.upper()


def rgba_string(rgb, alpha):
    r, g, b = rgb
    return f"(R={r:.6f},G={g:.6f},B={b:.6f},A={alpha:.6f})"


def parse_region_filters(value):
    result = {
        "REGION_US": False,
        "REGION_EU": False,
        "REGION_APAC": False,
        "REGION_AU": False,
    }
    if not value:
        return result
    for key in result:
        m = re.search(rf"{re.escape(key)}\s*=\s*(True|False)", value, re.IGNORECASE)
        if m:
            result[key] = m.group(1).lower() == "true"
    return result


def format_region_filters(region_values):
    order = ["REGION_US", "REGION_EU", "REGION_APAC", "REGION_AU"]
    body = ",".join(
        f"{key}={'True' if region_values.get(key, False) else 'False'}"
        for key in order
    )
    return f"({body})"


def parse_allowed_image_hosts(value):
    if not value:
        return []
    return re.findall(r'"(https?://[^"]+)"', value)


def parse_quest_progress(value):
    """Read quest records without changing the saved value or counting duplicate IDs."""
    quests = []
    pattern = re.compile(
        r'\(\s*Name\s*=\s*"([^"]+)"\s*,\s*State\s*=\s*([A-Z_0-9]+)'
        r'(?:\s*,\s*ProgressIDs\s*=\s*\(([^)]*)\))?\s*\)', re.I
    )
    for name, state, blob in pattern.findall(value or ""):
        ids = list(dict.fromkeys(re.findall(r'"([^"]+)"', blob)))
        quests.append({"name": name, "state": state.upper(), "progress_ids": ids})
    return quests


def christmas_progress(quests):
    """Track item counts and the saved quest status separately."""
    by_name = {q["name"]: q for q in quests}
    rows = []
    for key, label, target in CHRISTMAS_QUESTS:
        quest = by_name.get(key)
        state = quest["state"] if quest else None
        count = len(quest["progress_ids"]) if quest else 0
        # The game may omit the ID list after turn-in.
        credit = target if state == "COMPLETED" else count
        rows.append((label, target, state, count, credit))
    completed = sum(state == "COMPLETED" for _, _, state, _, _ in rows)
    found = sum(row[4] for row in rows)
    known = any(row[2] is not None for row in rows)
    comparable = known and all(count <= target for _, target, _, count, _ in rows)
    percent = round(100 * found / CHRISTMAS_TARGET) if comparable else None
    if not known:
        summary = "No Holiday2023 quest data in this Game.ini."
    elif percent is None:
        summary = f"{completed} / {len(rows)} quests completed   ·   More IDs than expected. Check the Event Browser."
    else:
        summary = (f"{completed} / {len(rows)} quests completed   ·   "
                   f"{found} / {CHRISTMAS_TARGET} items  ({percent}%)   ·   {CHRISTMAS_TARGET - found} left")
    return rows, summary, percent


class HoverTooltip:
    """Small delayed hover help window for selected controls."""

    def __init__(self, widget, text, delay=650, palette_getter=None):
        self.widget = widget
        self.text = str(text or "").strip()
        self.delay = max(100, int(delay))
        self.palette_getter = palette_getter
        self._after_id = None
        self._window = None

        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        if not self.text:
            return
        try:
            self._after_id = self.widget.after(self.delay, self._show)
        except Exception:
            self._after_id = None

    def _cancel(self):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        self._after_id = None
        if self._window is not None or not self.text:
            return

        try:
            if not self.widget.winfo_exists():
                return
        except Exception:
            return

        try:
            palette = (
                self.palette_getter()
                if callable(self.palette_getter)
                else {}
            )
        except Exception:
            palette = {}

        bg = palette.get("panel2", "#FFF7FB")
        fg = palette.get("fg", "#2B1A22")
        border = palette.get("border", "#B95D82")

        win = tk.Toplevel(self.widget)
        win.wm_overrideredirect(True)
        try:
            win.wm_attributes("-topmost", True)
        except Exception:
            pass

        label = tk.Label(
            win,
            text=self.text,
            justify="left",
            wraplength=360,
            background=bg,
            foreground=fg,
            relief="solid",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground=border,
            padx=9,
            pady=7,
        )
        label.pack()

        try:
            win.update_idletasks()
            x = self.widget.winfo_pointerx() + 14
            y = self.widget.winfo_pointery() + 18
            width = win.winfo_reqwidth()
            height = win.winfo_reqheight()
            screen_w = win.winfo_screenwidth()
            screen_h = win.winfo_screenheight()

            if x + width + 12 > screen_w:
                x = max(8, screen_w - width - 12)
            if y + height + 12 > screen_h:
                y = max(8, self.widget.winfo_pointery() - height - 14)

            win.wm_geometry(f"+{x}+{y}")
        except Exception:
            pass

        self._window = win

    def _hide(self, _event=None):
        self._cancel()
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:
                pass
            self._window = None


class ColorRow:
    def __init__(self, parent, label, key):
        self.key = key
        self.label = label
        self.rgb = (1.0, 1.0, 1.0)
        self.alpha = tk.DoubleVar(value=1.0)
        self.hex_var = tk.StringVar(value="#FFFFFF")
        self.use_game_default = False
        self.state_text = tk.StringVar(value="")
        self.on_change = None
        self.dirty_callback = None
        self._suspend_change = False

        self.frame = ttk.Frame(parent)
        self.frame.columnconfigure(9, weight=1)

        ttk.Label(self.frame, text=label).grid(
            row=0, column=0, sticky="w", padx=(0, 10)
        )

        self.swatch = tk.Canvas(
            self.frame,
            width=54,
            height=24,
            highlightthickness=1,
            highlightbackground="#777",
        )
        self.swatch.grid(row=0, column=1, sticky="w")
        self.swatch.bind("<Button-1>", lambda _e: self.choose())

        ttk.Button(
            self.frame, text="Choose…", command=self.choose
        ).grid(row=0, column=2, padx=(8, 10))

        ttk.Label(self.frame, text="HEX").grid(
            row=0, column=3, padx=(0, 4)
        )
        self.hex_entry = ttk.Entry(
            self.frame,
            textvariable=self.hex_var,
            width=10,
        )
        self.hex_entry.grid(row=0, column=4, sticky="w")
        self.hex_entry.bind("<Return>", self.apply_hex)
        self.hex_entry.bind("<FocusOut>", self.apply_hex)

        ttk.Label(self.frame, text="Alpha").grid(
            row=0, column=5, padx=(10, 4)
        )
        self.alpha_spin = ttk.Spinbox(
            self.frame,
            from_=0.0,
            to=1.0,
            increment=0.05,
            width=6,
            textvariable=self.alpha,
        )
        self.alpha_spin.grid(row=0, column=6)
        self.alpha.trace_add("write", self._alpha_changed)

        ttk.Button(
            self.frame,
            text="Game default",
            command=self.set_game_default,
        ).grid(row=0, column=7, padx=(10, 8))

        ttk.Label(
            self.frame,
            textvariable=self.state_text,
            foreground="#666",
        ).grid(row=0, column=8, padx=(4, 0), sticky="w")

    def grid(self, **kwargs):
        self.frame.grid(**kwargs)

    def set_on_change(self, callback):
        self.on_change = callback

    def set_dirty_callback(self, callback):
        self.dirty_callback = callback

    def _notify_change(self):
        if self._suspend_change:
            return
        if callable(self.on_change):
            self.on_change(self)
        if callable(self.dirty_callback):
            self.dirty_callback()

    def _alpha_changed(self, *_args):
        if self._suspend_change or self.use_game_default:
            return
        try:
            float(self.alpha.get())
        except Exception:
            return
        self.refresh()
        self._notify_change()

    def copy_state_from(self, other):
        self._suspend_change = True
        try:
            self.use_game_default = other.use_game_default
            self.rgb = tuple(other.rgb)
            try:
                self.alpha.set(float(other.alpha.get()))
            except Exception:
                self.alpha.set(1.0)

            if self.use_game_default:
                self.state_text.set("linked default")
                self.alpha_spin.configure(state="disabled")
                self.hex_entry.configure(state="disabled")
            else:
                self.state_text.set("linked")
                self.alpha_spin.configure(state="normal")
                self.hex_entry.configure(state="normal")

            self.refresh()
        finally:
            self._suspend_change = False

    def choose(self):
        try:
            initial = normalize_hex_color(self.hex_var.get())
        except ValueError:
            initial = rgba_to_hex((*self.rgb, self.alpha.get()))

        result = colorchooser.askcolor(
            color=initial, title=f"Choose {self.key}"
        )
        if result and result[1]:
            self.rgb = hex_to_rgb01(result[1])
            self.use_game_default = False
            self.state_text.set("")
            self.alpha_spin.configure(state="normal")
            self.hex_entry.configure(state="normal")
            self.refresh()
            self._notify_change()

    def apply_hex(self, _event=None):
        if self.use_game_default:
            return None

        try:
            normalized = normalize_hex_color(self.hex_var.get())
        except ValueError:
            self.hex_var.set(
                rgba_to_hex((*self.rgb, self.alpha.get()))
            )
            self.state_text.set("invalid HEX")
            return "break" if _event is not None else None

        self.rgb = hex_to_rgb01(normalized)
        self.hex_var.set(normalized)
        self.state_text.set("")
        self.refresh()
        self._notify_change()
        if _event is not None and getattr(_event, "keysym", "") == "Return":
            return "break"
        return None

    def set_game_default(self):
        self.use_game_default = True
        self.state_text.set("default on save")
        self.alpha_spin.configure(state="disabled")
        self.hex_entry.configure(state="disabled")
        self.refresh()
        self._notify_change()

    def refresh(self):
        self.swatch.delete("all")

        if self.use_game_default:
            self.swatch.create_rectangle(
                0, 0, 54, 24, fill="#F0F0F0", outline=""
            )
            self.swatch.create_text(
                27,
                12,
                text="AUTO",
                fill="#555555",
                font=("TkDefaultFont", 7, "bold"),
            )
        else:
            current_hex = rgba_to_hex((*self.rgb, self.alpha.get()))
            self.hex_var.set(current_hex)
            self.swatch.create_rectangle(
                0, 0, 54, 24, fill=current_hex, outline=""
            )

    def load(self, value):
        self._suspend_change = True
        try:
            rgba = parse_rgba(value)
            self.rgb = rgba[:3]
            self.alpha.set(rgba[3])
            self.hex_var.set(rgba_to_hex(rgba))
            self.use_game_default = False
            self.state_text.set("")
            self.alpha_spin.configure(state="normal")
            self.hex_entry.configure(state="normal")
            self.refresh()
        finally:
            self._suspend_change = False

    def load_as_game_default(self):
        self._suspend_change = True
        try:
            self.use_game_default = True
            self.state_text.set("game default")
            self.alpha_spin.configure(state="disabled")
            self.hex_entry.configure(state="disabled")
            self.refresh()
        finally:
            self._suspend_change = False

    def value(self):
        if self.use_game_default:
            return None

        try:
            normalized = normalize_hex_color(self.hex_var.get())
            self.rgb = hex_to_rgb01(normalized)
            self.hex_var.set(normalized)
        except ValueError:
            self.hex_var.set(
                rgba_to_hex((*self.rgb, self.alpha.get()))
            )

        try:
            a = max(0.0, min(1.0, float(self.alpha.get())))
        except Exception:
            a = 1.0

        return rgba_string(self.rgb, a)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} v{APP_VERSION} - Tower Unite Config Editor")
        self._set_window_icon()
        self.minsize(1100, 700)
        self.geometry("1260x820")

        self._base_tk_scaling = float(self.tk.call("tk", "scaling"))
        self._base_named_font_specs = {}
        for font_name in (
            "TkDefaultFont",
            "TkTextFont",
            "TkFixedFont",
            "TkMenuFont",
            "TkHeadingFont",
            "TkCaptionFont",
            "TkSmallCaptionFont",
            "TkIconFont",
            "TkTooltipFont",
        ):
            try:
                font_obj = tkfont.nametofont(font_name, root=self)
                actual = font_obj.actual()
                self._base_named_font_specs[font_name] = {
                    "size": int(actual.get("size", 9)),
                    "family": str(actual.get("family", "Segoe UI")),
                    "weight": str(actual.get("weight", "normal")),
                    "slant": str(actual.get("slant", "roman")),
                    "underline": int(actual.get("underline", 0)),
                    "overstrike": int(actual.get("overstrike", 0)),
                }
            except Exception:
                pass

        self.app_settings = load_app_settings()
        self.session_id = datetime.now().strftime("%Y%m%dT%H%M%S")
        self._startup_phase = True
        self._recovery_path = APP_SETTINGS_DIR / "recovery.json"
        self._pending_recovery = self._load_recovery_state()
        self._recovery_job = None

        saved_game = self.app_settings.get("game_ini_path", "")
        saved_gus = self.app_settings.get("game_user_settings_ini_path", "")
        saved_game_path = Path(saved_game).expanduser() if saved_game else None
        saved_gus_path = Path(saved_gus).expanduser() if saved_gus else None

        if (
            saved_game_path
            and saved_gus_path
            and saved_game_path.exists()
            and saved_gus_path.exists()
        ):
            startup_game_path = saved_game_path
            startup_gus_path = saved_gus_path
        else:
            startup_game_path, startup_gus_path = detect_tower_config_paths()

        self.path = tk.StringVar(value=str(startup_game_path))
        self.user_settings_path = tk.StringVar(value=str(startup_gus_path))

        self.loaded_path = None
        self.original_text = ""
        self.encoding = "utf-8"
        self.newline = "\r\n"
        self.values = {}

        self.loaded_user_settings_path = None
        self.user_settings_original_text = ""
        self.user_settings_encoding = "utf-8"
        self.user_settings_newline = "\r\n"
        self.user_settings_values = {}

        self.status = tk.StringVar(value="Choose a Game.ini file.")
        self.dirty_status = tk.StringVar(value="Saved / loaded state")
        self.is_dirty = False
        self._suppress_dirty = True
        self._loaded_snapshot = None

        self.favorite_ids = set(self.app_settings.get("favorites", []))
        raw_favorite_folders = self.app_settings.get("favorite_folders", {})
        self.favorite_folders = (
            dict(raw_favorite_folders) if isinstance(raw_favorite_folders, dict) else {}
        )
        for favorite_id in self.favorite_ids:
            self.favorite_folders.setdefault(favorite_id, "General")
        stored_folder_names = self.app_settings.get("favorite_folder_names", ["General"])
        self.favorite_folder_names = {
            str(name).strip() for name in stored_folder_names
            if str(name).strip()
        }
        self.favorite_folder_names.add("General")
        self.favorite_folder_filter_var = tk.StringVar(value="All folders")
        self.favorite_add_folder_var = tk.StringVar(value="General")
        self._favorite_visible = []
        self.custom_color_presets = dict(self.app_settings.get("color_presets", {}))

        self.vars = {}
        self.volume_vars = {}
        self.volume_value_labels = {}
        self.color_rows = {}
        self.link_hud_main_colors = tk.BooleanVar(value=False)
        self._syncing_hud_main_colors = False
        self.region_vars = {
            "REGION_US": tk.BooleanVar(value=True),
            "REGION_EU": tk.BooleanVar(value=True),
            "REGION_APAC": tk.BooleanVar(value=True),
            "REGION_AU": tk.BooleanVar(value=True),
        }

        self.gus_vars = {}
        self.resolution_preset = tk.StringVar(value="2560 x 1440")
        self.display_mode = tk.StringVar(value="Fullscreen")

        self.known_emote_ids = set(VERIFIED_EMOTE_SHORTCUT_IDS)
        self.emote_id_choice = tk.StringVar()
        self.emote_observed_text = tk.StringVar(
            value="Verified shortcut IDs: " + ", ".join(VERIFIED_EMOTE_SHORTCUT_IDS)
        )

        # Scroll/search bookkeeping.
        self._tooltips = []
        self._auto_tooltip_widget_ids = set()
        self.tab_infos = {}
        self._current_tab_name = None
        self.search_records = []
        self.search_var = tk.StringVar()
        self.search_tab_filter = tk.StringVar(value="All tabs")
        self.config_value_source_var = tk.StringVar(
            value="Value source: search for a setting to inspect it."
        )
        self.favorite_option_var = tk.StringVar()
        self.preset_var = tk.StringVar()
        self.preset_paths = {}

        self.text_hat_preset_var = tk.StringVar()
        self.text_hat_preset_paths = {}

        # Random Text Hat monitoring is opt-in and runtime-only.
        # When disabled, AngelTune schedules no process polling at all.
        self.random_text_hat_enabled = tk.BooleanVar(value=False)
        self.random_text_hat_status = tk.StringVar(
            value="Off - no background monitoring"
        )
        self._random_text_hat_monitor_job = None
        self._random_text_hat_saw_game = False
        self._random_text_hat_last_path = None
        self.text_hat_random_pool = set(
            self.app_settings.get("text_hat_random_pool", [])
        )
        self.text_hat_pool_status = tk.StringVar(value="Pool: all saved presets")

        self.color_preset_var = tk.StringVar(value="Angel Pink")

        self.config_source_status = tk.StringVar(value="Config source: not loaded")
        self.dashboard_config = tk.StringVar(value="Config files not loaded yet")
        self.dashboard_hud = tk.StringVar(value="HUD: -")
        self.dashboard_resolution = tk.StringVar(value="Resolution: -")
        self.dashboard_text_hat = tk.StringVar(value="Text Hat: -")
        self.dashboard_backup = tk.StringVar(value="Latest backup: -")
        self.dashboard_health = tk.StringVar(value="Health: not checked")

        self.home_configs_value = tk.StringVar(value="Not loaded")
        self.home_hud_value = tk.StringVar(value="-")
        self.home_resolution_value = tk.StringVar(value="-")
        self.home_text_hat_value = tk.StringVar(value="-")
        self.home_backup_value = tk.StringVar(value="No backups yet")
        self.home_health_value = tk.StringVar(value="Not checked")

        # Personality messages are enabled by default on a fresh install.
        # If the user disables them, functionality stays identical while
        # playful personality helper copy switches to neutral wording.
        self.personality_enabled = tk.BooleanVar(
            value=bool(self.app_settings.get("personality_enabled", True))
        )
        self.show_startup_warning = tk.BooleanVar(
            value=bool(self.app_settings.get("show_startup_warning", True))
        )
        self.gremlin_status = tk.StringVar(
            value=(
                random.choice(GREMLIN_MESSAGES)
                if self.personality_enabled.get()
                else "Personality messages disabled."
            )
        )
        self.home_personality_tagline = tk.StringVar()
        self.home_personality_subtagline = tk.StringVar()
        self.home_safe_scope_text = tk.StringVar()

        self.compact_mode = tk.BooleanVar(
            value=bool(self.app_settings.get("compact_mode", False))
        )
        try:
            stored_scale = int(self.app_settings.get("ui_scale_percent", 100))
        except Exception:
            stored_scale = 100
        if stored_scale not in {90, 100, 110, 125, 150}:
            stored_scale = 100
        self.ui_scale_var = tk.StringVar(value=f"{stored_scale}%")
        self.portable_mode_var = tk.BooleanVar(value=PORTABLE_FLAG_PATH.exists())
        self.developer_mode = tk.BooleanVar(
            value=bool(self.app_settings.get("developer_mode", False))
        )
        try:
            keep_backups = int(self.app_settings.get("backup_keep_auto", 20))
        except Exception:
            keep_backups = 20
        self.backup_keep_auto = tk.IntVar(value=max(1, min(500, keep_backups)))
        self.auto_cleanup_backups = tk.BooleanVar(
            value=bool(self.app_settings.get("auto_cleanup_backups", False))
        )

        self.external_watch_status = tk.StringVar(value="External change watch: waiting for config load")
        self._known_file_mtimes = {}
        self._external_change_detected = False
        self._external_alert_state = {}
        self._external_watch_job = None
        self._closing = False

        self.compatibility_status_var = tk.StringVar(value="Compatibility check: not run")
        self.discovery_summary_var = tk.StringVar(value="Discovery mode is off.")
        self.compatibility_report_text = ""
        self._unknown_key_rows = []

        # Apply UI scaling before most widgets are created.
        self._apply_ui_scale_runtime()

        raw_pins = self.app_settings.get("pinned_quick_actions", DEFAULT_PINNED_ACTIONS)
        self.pinned_quick_actions = [
            str(item) for item in raw_pins if isinstance(item, str)
        ][:6] or list(DEFAULT_PINNED_ACTIONS)

        raw_activity = self.app_settings.get("recent_activity", [])
        self.recent_activity = [
            item for item in raw_activity
            if isinstance(item, dict) and "message" in item
        ][:25]

        self.custom_profile_presets = dict(
            self.app_settings.get("profile_presets", {})
        )
        self.profile_preset_var = tk.StringVar(value="Angel")
        self.profile_preset_description = tk.StringVar(
            value=BUILTIN_PROFILE_PRESETS["Angel"]["description"]
        )

        self.event_browser_choice = tk.StringVar(value="Christmas")
        self.event_browser_summary = tk.StringVar(
            value="Load Game.ini to browse seasonal events."
        )
        self.event_groups = {}
        self.halloween_completion_var = tk.StringVar(
            value="Halloween completion: 0%"
        )

        # GitHub update checker. It performs one short request on startup when
        # enabled; there is no continuous background polling.
        # Automatic update checks are opt-in. Older AngelTune versions may
        # have stored this as True while the feature defaulted to ON, so do not
        # inherit that old value unless the user has explicitly opted in under
        # the new OFF-by-default behavior.
        update_check_opted_in = bool(
            self.app_settings.get("update_check_explicit_opt_in", False)
        )
        update_check_enabled = (
            bool(self.app_settings.get("check_updates_on_startup", False))
            if update_check_opted_in
            else False
        )
        self.check_updates_on_startup = tk.BooleanVar(
            value=update_check_enabled
        )
        self.update_status = tk.StringVar(value="Update check not run yet")
        self.latest_release_version = ""
        self.latest_release_url = GITHUB_LATEST_RELEASE_URL
        self.latest_release_notes = ""
        self.latest_release_asset_url = ""
        self.latest_release_asset_name = ""
        self._update_check_running = False

        # Migrate old ON-by-default preferences to the new explicit opt-in model.
        if not update_check_opted_in and self.app_settings.get(
            "check_updates_on_startup", False
        ):
            migrated = dict(self.app_settings)
            migrated["check_updates_on_startup"] = False
            self.app_settings = migrated
            save_app_settings(migrated)

        stored_theme = str(
            self.app_settings.get("ui_theme", "angel")
        ).strip().lower()
        if stored_theme not in THEME_LABELS:
            stored_theme = "angel"
        self.ui_theme = stored_theme
        self.default_ttk_theme = ttk.Style().theme_use()

        self._build_ui()
        self._install_keyboard_shortcuts()
        self._install_change_tracking()
        self._suppress_dirty = False
        self._set_clean_baseline()
        self.apply_ui_theme()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if CHECK_UI:
            return

        # Load the actual files first so the UI never sits on placeholder/default
        # values while the startup dialogs are being shown.
        if Path(self.path.get()).exists() or Path(self.user_settings_path.get()).exists():
            self.after(60, self.load_files)
        self.after(350, self._startup_dialog_flow)

        # One GitHub request after startup, only when the user allows it.
        if self.check_updates_on_startup.get():
            self.after(1400, lambda: self.check_for_updates(silent=True))

        # Local file stat polling only; no network or process monitor is involved.
        self.after(1800, self._start_external_change_watch)

    def add_tooltip(self, widget, text, delay=650):
        """Attach delayed hover help without replacing existing widget bindings."""
        if widget is None or not text:
            return widget
        tip = HoverTooltip(
            widget,
            text,
            delay=delay,
            palette_getter=self._current_theme_palette,
        )
        self._tooltips.append(tip)
        return widget

    def _ui_scale_percent(self):
        try:
            pct = int(str(self.ui_scale_var.get()).replace("%", "").strip())
        except Exception:
            pct = 100
        return max(75, min(200, pct))

    def _ui_scale_factor(self):
        return self._ui_scale_percent() / 100.0

    def _scaled_metric(self, value, minimum=1):
        return max(minimum, int(round(float(value) * self._ui_scale_factor())))

    def _ui_font(self, size, weight="normal", family=None):
        base = self._base_named_font_specs.get("TkDefaultFont", {})
        font_family = family or base.get("family", "Segoe UI")
        scaled_size = self._scaled_metric(size, minimum=1)
        parts = [font_family, scaled_size]
        if weight and weight != "normal":
            parts.append(weight)
        return tuple(parts)

    def _apply_ui_scale_runtime(self):
        """Apply AngelTune's user scale explicitly instead of relying on Tk scaling alone."""
        pct = self._ui_scale_percent()
        factor = pct / 100.0

        # Keep Windows/Tk native DPI scaling as the baseline. Changing tk scaling
        # at runtime is inconsistent for already-created ttk widgets.
        try:
            self.tk.call("tk", "scaling", self._base_tk_scaling)
        except Exception:
            pass

        for font_name, spec in self._base_named_font_specs.items():
            try:
                font_obj = tkfont.nametofont(font_name, root=self)
                base_size = int(spec.get("size", 9))
                if base_size < 0:
                    scaled_size = -max(1, int(round(abs(base_size) * factor)))
                else:
                    scaled_size = max(1, int(round(base_size * factor)))
                font_obj.configure(
                    family=spec.get("family", "Segoe UI"),
                    size=scaled_size,
                    weight=spec.get("weight", "normal"),
                    slant=spec.get("slant", "roman"),
                    underline=spec.get("underline", 0),
                    overstrike=spec.get("overstrike", 0),
                )
            except Exception:
                pass

    def _apply_ui_scale_style_overrides(self, style):
        """Force existing ttk controls and AngelTune custom styles to follow UI scale."""
        default_spec = self._base_named_font_specs.get("TkDefaultFont", {})
        default_size = abs(int(default_spec.get("size", 9))) or 9
        default_weight = default_spec.get("weight", "normal")

        style_fonts = {
            ".": (default_size, default_weight),
            "TLabel": (default_size, default_weight),
            "TButton": (default_size, default_weight),
            "TCheckbutton": (default_size, default_weight),
            "TRadiobutton": (default_size, default_weight),
            "TEntry": (default_size, default_weight),
            "TCombobox": (default_size, default_weight),
            "TSpinbox": (default_size, default_weight),
            "TLabelframe.Label": (default_size, "normal"),
            "TNotebook.Tab": (default_size, default_weight),
            "Treeview": (default_size, default_weight),
            "Treeview.Heading": (default_size, "bold"),
            "Hero.TLabel": (20, "bold"),
            "HeroSub.TLabel": (10, "normal"),
            "HomeHeroTitle.TLabel": (22, "bold"),
            "HomeHeroSub.TLabel": (11, "bold"),
            "HomeHeroMeta.TLabel": (8, "bold"),
            "HomeTiny.TLabel": (9, "normal"),
            "HomeStatus.TLabel": (10, "bold"),
            "HomeCardTitle.TLabel": (8, "bold"),
            "HomeCardValue.TLabel": (11, "bold"),
            "HomeCardHint.TLabel": (8, "normal"),
            "HomeFooterTitle.TLabel": (10, "bold"),
            "Experimental.TLabel": (8, "bold"),
            "SearchHighlight.TLabelframe.Label": (9, "bold"),
        }

        for style_name, (size, weight) in style_fonts.items():
            try:
                style.configure(style_name, font=self._ui_font(size, weight))
            except Exception:
                pass

    def _refresh_scaled_layout(self):
        try:
            self.update_idletasks()
        except Exception:
            return

        for info in self.tab_infos.values():
            try:
                canvas = info.get("canvas")
                if canvas is not None:
                    canvas.configure(scrollregion=canvas.bbox("all"))
            except Exception:
                pass

    def _apply_ui_scale_setting(self):
        self._apply_ui_scale_runtime()
        self._save_tool_settings()
        self.apply_ui_theme()
        self.after(20, self._refresh_scaled_layout)
        self.status.set(f"UI scale set to {self.ui_scale_var.get()} and applied.")
        self._log_activity(f"UI scale changed to {self.ui_scale_var.get()}.")

    def _toggle_compact_mode(self):
        self._save_tool_settings()
        self.apply_ui_theme()
        self.after(20, self._refresh_scaled_layout)
        self.status.set(
            "Compact mode enabled." if self.compact_mode.get() else "Compact mode disabled."
        )

    def _apply_compact_styles(self, style):
        compact = bool(self.compact_mode.get())

        def pair(x, y):
            return (self._scaled_metric(x, 0), self._scaled_metric(y, 0))

        try:
            style.configure(
                "TButton",
                padding=pair(5, 2) if compact else pair(7, 4),
            )
            style.configure(
                "Accent.TButton",
                padding=pair(6, 3) if compact else pair(9, 5),
            )
            style.configure(
                "TNotebook.Tab",
                padding=pair(5, 3) if compact else pair(6, 5),
            )
            style.configure(
                "TCheckbutton",
                padding=pair(0, 1) if compact else pair(0, 3),
            )
            style.configure(
                "Treeview",
                rowheight=self._scaled_metric(21 if compact else 25),
            )
            style.configure("Experimental.TLabel", padding=pair(6, 2))
            style.configure("SearchHighlight.TCheckbutton", padding=pair(6, 4))
            style.configure("SearchHighlight.TButton", padding=pair(7, 4))
            style.configure("SearchHighlight.TLabel", padding=pair(5, 3))
        except Exception:
            pass

    def _toggle_portable_mode(self):
        enable = bool(self.portable_mode_var.get())
        self._save_tool_settings()
        try:
            if enable:
                PORTABLE_FLAG_PATH.write_text(
                    "AngelTune portable mode enabled. Remove this file to use AppData again.\n",
                    encoding="utf-8",
                )
                PORTABLE_DATA_DIR.mkdir(parents=True, exist_ok=True)
                target = PORTABLE_DATA_DIR / "settings.json"
                target.write_text(
                    json.dumps(self.app_settings, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                messagebox.showinfo(
                    APP_NAME,
                    "Portable mode will be used after AngelTune restarts.\n\n"
                    "Settings and crash recovery will then use the AngelTune_Data folder beside the EXE.",
                )
            else:
                DEFAULT_APP_SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
                target = DEFAULT_APP_SETTINGS_DIR / "settings.json"
                target.write_text(
                    json.dumps(self.app_settings, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                if PORTABLE_FLAG_PATH.exists():
                    PORTABLE_FLAG_PATH.unlink()
                messagebox.showinfo(
                    APP_NAME,
                    "Portable mode will be disabled after AngelTune restarts.\n\n"
                    "Settings will use the normal AppData location again.",
                )
            self._log_activity(
                "Portable mode requested for next restart: " + ("on" if enable else "off")
            )
        except Exception as exc:
            self.portable_mode_var.set(PORTABLE_FLAG_PATH.exists())
            messagebox.showerror(APP_NAME, f"Could not change portable mode:\n{exc}")

    def _install_keyboard_shortcuts(self):
        self.bind_all("<Control-s>", lambda _e: self._shortcut_call(self.save_changes), add="+")
        self.bind_all("<Control-r>", lambda _e: self._shortcut_call(self.load_files), add="+")
        self.bind_all("<Control-f>", self._shortcut_find, add="+")
        self.bind_all("<Control-b>", lambda _e: self._shortcut_call(self.create_manual_backup), add="+")
        self.bind_all("<Control-p>", lambda _e: self._shortcut_call(self.show_config_diff_viewer), add="+")
        self.bind_all("<Control-z>", self._shortcut_undo, add="+")

    def _shortcut_call(self, callback):
        try:
            callback()
        except Exception:
            pass
        return "break"

    def _shortcut_find(self, _event=None):
        try:
            self.search_box.focus_set()
            self.search_box.selection_range(0, tk.END)
        except Exception:
            pass
        return "break"

    def _shortcut_undo(self, event=None):
        try:
            cls = event.widget.winfo_class() if event is not None else ""
        except Exception:
            cls = ""
        if cls in {"Entry", "TEntry", "Text", "Spinbox", "TSpinbox", "Combobox", "TCombobox"}:
            return None
        self.undo_since_load()
        return "break"

    def _bind_setting_context(self, widget, rec):
        def bind_one(target):
            try:
                target.bind(
                    "<Button-3>",
                    lambda event, record=rec: self._show_setting_context_menu(event, record),
                    add="+",
                )
                for child in target.winfo_children():
                    bind_one(child)
            except Exception:
                pass
        bind_one(widget)

    def _normalized_record_key(self, rec):
        key = str(rec.get("key", "") or "")
        if key.startswith("GameUserSettings:"):
            return "GameUserSettings.ini", key.split(":", 1)[1]
        return "Game.ini", key

    def _value_source_for_record(self, rec):
        source_file, key = self._normalized_record_key(rec)
        if not key:
            return "Value source: section / navigation item"
        if "/" in key:
            return f"Value source: {source_file} helper group"

        changed_game, changed_gus = self._changed_editor_keys()
        if source_file == "GameUserSettings.ini":
            if key in changed_gus:
                return f"Value source: unsaved editor change - originally {source_file}"
            if key in self.user_settings_values:
                return f"Value source: loaded from {source_file}"
            return f"Value source: game/default state - {key} is not present in {source_file}"

        if key in changed_game:
            return f"Value source: unsaved editor change - originally {source_file}"
        if key in self.values:
            return f"Value source: loaded from {source_file}"
        return f"Value source: game/default state - {key} is not present in {source_file}"

    def _current_value_for_record(self, rec):
        source_file, key = self._normalized_record_key(rec)
        try:
            if source_file == "GameUserSettings.ini":
                var = self.gus_vars.get(key)
                return var.get() if var is not None else self.user_settings_values.get(key, "<not present>")
            if key == "HUD.Mode":
                return self.hud_style.get()
            if key in self.vars:
                return self.vars[key].get()
            if key in self.volume_vars:
                return self.volume_vars[key].get()
            if key in self.color_rows:
                return self.color_rows[key].value()
            return self.values.get(key, "<not present>")
        except Exception:
            return "<unavailable>"

    def copy_config_key(self, rec):
        _source, key = self._normalized_record_key(rec)
        if not key:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(key)
            self.status.set(f"Copied config key: {key}")
        except Exception:
            pass

    def _show_setting_context_menu(self, event, rec):
        _source, key = self._normalized_record_key(rec)
        if not key:
            return
        self.config_value_source_var.set(self._value_source_for_record(rec))
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Copy config key", command=lambda: self.copy_config_key(rec))
        menu.add_command(
            label="Copy current value",
            command=lambda: self._copy_text_value(self._current_value_for_record(rec)),
        )
        menu.add_separator()
        menu.add_command(
            label="Add to Favorites",
            command=lambda: self._add_record_to_favorites(rec),
        )
        menu.add_command(
            label=self._value_source_for_record(rec),
            state="disabled",
        )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                menu.grab_release()
            except Exception:
                pass

    def _copy_text_value(self, value):
        try:
            self.clipboard_clear()
            self.clipboard_append(str(value))
            self.status.set("Copied value to clipboard.")
        except Exception:
            pass

    def _add_record_to_favorites(self, rec):
        display = rec.get("display", "")
        if not display:
            return
        folder = self._favorite_target_folder()
        self.favorite_ids.add(display)
        self.favorite_folders[display] = folder
        self._save_tool_settings()
        self._refresh_favorites_ui()
        self.status.set(f'Added favorite to {folder}: {rec.get("label", display)}')

    def _load_recovery_state(self):
        try:
            if self._recovery_path.exists():
                data = json.loads(self._recovery_path.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else None
        except Exception:
            pass
        return None

    def _schedule_recovery_write(self):
        if self._suppress_dirty or not self.is_dirty:
            return
        if self._recovery_job is not None:
            try:
                self.after_cancel(self._recovery_job)
            except Exception:
                pass
        self._recovery_job = self.after(500, self._write_recovery_state)

    def _write_recovery_state(self):
        self._recovery_job = None
        if not self.is_dirty:
            return
        try:
            self._recovery_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "app_version": APP_VERSION,
                "game_ini_path": str(self.loaded_path or self.path.get()),
                "game_user_settings_ini_path": str(self.loaded_user_settings_path or self.user_settings_path.get()),
                "snapshot": self._capture_editor_snapshot(),
            }
            self._recovery_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _clear_recovery_state(self):
        if self._recovery_job is not None:
            try:
                self.after_cancel(self._recovery_job)
            except Exception:
                pass
            self._recovery_job = None
        try:
            if self._recovery_path.exists():
                self._recovery_path.unlink()
        except Exception:
            pass

    def _offer_crash_recovery(self):
        recovery = self._pending_recovery
        self._pending_recovery = None
        if not isinstance(recovery, dict):
            return
        snapshot = recovery.get("snapshot")
        if not isinstance(snapshot, dict):
            self._clear_recovery_state()
            return

        saved_at = str(recovery.get("saved_at", "unknown time"))
        restore = messagebox.askyesno(
            "AngelTune - Crash recovery",
            "AngelTune found an unsaved editor recovery snapshot from a previous session.\n\n"
            f"Saved: {saved_at}\n\nRestore those unsaved editor changes?",
            parent=self,
        )
        if restore:
            self._restore_editor_snapshot(snapshot)
            self.is_dirty = True
            self._update_window_title()
            self.status.set("Crash recovery restored unsaved editor changes.")
            self._log_activity("Crash recovery restored unsaved editor changes.")
            self._schedule_recovery_write()
        else:
            self._clear_recovery_state()

    def _remember_loaded_mtimes(self):
        mtimes = {}
        for path in [self.loaded_path, self.loaded_user_settings_path]:
            if path and Path(path).exists():
                try:
                    mtimes[str(Path(path).resolve())] = Path(path).stat().st_mtime_ns
                except Exception:
                    pass
        self._known_file_mtimes = mtimes
        self._external_change_detected = False
        self._external_alert_state = {}
        if mtimes:
            self.external_watch_status.set("External change watch: active")
        else:
            self.external_watch_status.set("External change watch: waiting for config load")

    def _start_external_change_watch(self):
        if self._closing:
            return
        self._check_external_changes()

    def _check_external_changes(self):
        if self._closing:
            return
        changed = []
        for path in [self.loaded_path, self.loaded_user_settings_path]:
            if not path or not Path(path).exists():
                continue
            p = Path(path)
            try:
                resolved = str(p.resolve())
                current = p.stat().st_mtime_ns
            except Exception:
                continue
            previous = self._known_file_mtimes.get(resolved)
            if previous is None:
                self._known_file_mtimes[resolved] = current
                continue
            if current != previous:
                last_alerted = self._external_alert_state.get(resolved)
                self._known_file_mtimes[resolved] = current
                if last_alerted != current:
                    self._external_alert_state[resolved] = current
                    changed.append(p)

        if changed:
            self._external_change_detected = True
            names = ", ".join(p.name for p in changed)
            self.external_watch_status.set(f"External change detected: {names}")
            self.status.set(f"Config changed on disk outside AngelTune: {names}")
            self._log_activity(f"External config change detected: {names}.")
            reload_now = messagebox.askyesno(
                "AngelTune - Config changed on disk",
                f"{names} changed outside AngelTune.\n\n"
                + ("You currently have unsaved editor changes. Reloading will discard them.\n\n" if self.is_dirty else "")
                + "Reload the config files now?",
                parent=self,
            )
            if reload_now:
                self.load_files(confirmed=True)

        if not self._closing:
            self._external_watch_job = self.after(3000, self._check_external_changes)

    def _known_config_key_sets(self):
        game = set(self.vars) | set(self.volume_vars) | set(self.color_rows) | {"HUD.Mode", "Chat.RegionFilters"}
        gus = set(self.gus_vars)
        for rec in self.search_records:
            raw = str(rec.get("key", "") or "")
            if not raw:
                continue
            if raw.startswith("GameUserSettings:"):
                key = raw.split(":", 1)[1]
                if "/" not in key:
                    gus.add(key)
            elif "/" not in raw:
                game.add(raw)
        return game, gus

    def _compatibility_report(self):
        known_game, known_gus = self._known_config_key_sets()
        present_game = set(self.values)
        present_gus = set(self.user_settings_values)
        matched_game = present_game & known_game
        matched_gus = present_gus & known_gus
        unknown_game = sorted(present_game - known_game, key=str.lower)
        unknown_gus = sorted(present_gus - known_gus, key=str.lower)
        tower_version = self.user_settings_values.get("TowerVersion", "not present")
        lines = [
            "AngelTune Config Compatibility Check",
            "====================================",
            f"TowerVersion: {tower_version}",
            f"Game.ini known keys matched: {len(matched_game)}",
            f"GameUserSettings.ini known keys matched: {len(matched_gus)}",
            f"Unknown-to-AngelTune Game.ini keys: {len(unknown_game)}",
            f"Unknown-to-AngelTune GameUserSettings.ini keys: {len(unknown_gus)}",
            "",
            "Unknown keys are informational and do not mean the config is broken.",
            "They can appear when Tower Unite adds settings AngelTune does not expose yet.",
        ]
        if not matched_game and not matched_gus:
            summary = "Compatibility: no known AngelTune keys matched - check the selected files."
        else:
            summary = (
                f"Compatibility: {len(matched_game) + len(matched_gus)} known keys matched, "
                f"{len(unknown_game) + len(unknown_gus)} unknown key(s)."
            )
        return summary, "\n".join(lines), unknown_game, unknown_gus

    def run_compatibility_check(self, show_dialog=True):
        if not self.loaded_path and not self.loaded_user_settings_path:
            if show_dialog:
                messagebox.showinfo(APP_NAME, "Load the config files first.")
            return
        summary, report, _ug, _uu = self._compatibility_report()
        self.compatibility_status_var.set(summary)
        self.compatibility_report_text = report
        self._refresh_unknown_keys_explorer()
        if show_dialog:
            self._show_text_window("AngelTune - Config compatibility", report, width=88, height=24)
            self._log_activity("Config compatibility check run.")

    def _refresh_unknown_keys_explorer(self):
        if not hasattr(self, "unknown_keys_tree"):
            return
        for item in self.unknown_keys_tree.get_children():
            self.unknown_keys_tree.delete(item)
        self._unknown_key_rows = []

        if not self.developer_mode.get():
            self.discovery_summary_var.set("Discovery mode is off. Enable it to inspect unknown keys.")
            return

        _summary, _report, unknown_game, unknown_gus = self._compatibility_report()
        seen = set(self.app_settings.get("discovery_seen_unknown_keys", []))
        for source, keys in [("Game.ini", unknown_game), ("GameUserSettings.ini", unknown_gus)]:
            for key in keys:
                token = f"{source}:{key}"
                status = "NEW" if token not in seen else "seen"
                iid = self.unknown_keys_tree.insert("", "end", values=(source, key, status))
                self._unknown_key_rows.append((iid, source, key, token))
        new_count = sum(1 for _iid, _source, _key, token in self._unknown_key_rows if token not in seen)
        self.discovery_summary_var.set(
            f"Unknown keys: {len(self._unknown_key_rows)} total, {new_count} new since marked seen."
        )

    def _toggle_developer_mode(self):
        self._save_tool_settings()
        self._refresh_unknown_keys_explorer()
        self.status.set(
            "Developer / discovery mode enabled." if self.developer_mode.get()
            else "Developer / discovery mode disabled."
        )

    def copy_selected_unknown_key(self):
        selection = getattr(self, "unknown_keys_tree", None)
        if selection is None:
            return
        picked = self.unknown_keys_tree.selection()
        if not picked:
            return
        values = self.unknown_keys_tree.item(picked[0], "values")
        if len(values) >= 2:
            self._copy_text_value(values[1])

    def mark_unknown_keys_seen(self):
        tokens = [token for _iid, _source, _key, token in self._unknown_key_rows]
        data = dict(self.app_settings)
        data["discovery_seen_unknown_keys"] = sorted(set(tokens))
        self.app_settings = data
        save_app_settings(data)
        self._refresh_unknown_keys_explorer()
        self.status.set("Current unknown-key set marked as seen.")

    def _snapshot_change_rows_between(self, before, after):
        rows = []
        def add(source, key, old, new):
            if old != new:
                rows.append((source, key, old, new))

        add("Game.ini", "HUD.Mode", before.get("hud_style"), after.get("hud_style"))
        add("GameUserSettings.ini", "Display mode", before.get("display_mode"), after.get("display_mode"))
        add("GameUserSettings.ini", "Resolution preset", before.get("resolution_preset"), after.get("resolution_preset"))

        for section, source in [
            ("game_vars", "Game.ini"),
            ("colors", "Game.ini"),
            ("volumes_percent", "Game.ini"),
            ("game_user_settings_vars", "GameUserSettings.ini"),
            ("region_filters", "Game.ini"),
        ]:
            old_values = before.get(section, {}) or {}
            new_values = after.get(section, {}) or {}
            for key in sorted(set(old_values) | set(new_values), key=str.lower):
                add(source, key, old_values.get(key, "<missing>"), new_values.get(key, "<missing>"))
        return rows

    def _confirm_preset_preview(self, preset_name, rows):
        if not rows:
            messagebox.showinfo(APP_NAME, f'Preset "{preset_name}" would not change any current editor values.')
            return False

        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} - Preset Preview")
        win.geometry("1050x620")
        win.transient(self)
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=f'Preset "{preset_name}" will change {len(rows)} setting(s).',
            style="HeroSub.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        tree = ttk.Treeview(frame, columns=("source", "key", "old", "new"), show="headings")
        for column, heading, width in [
            ("source", "File", 150),
            ("key", "Setting / key", 290),
            ("old", "Current", 280),
            ("new", "Preset", 280),
        ]:
            tree.heading(column, text=heading)
            tree.column(column, width=width, anchor="w")
        tree.grid(row=1, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.grid(row=1, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)
        for row in rows:
            tree.insert("", "end", values=row)

        result = {"apply": False}
        buttons = ttk.Frame(frame)
        buttons.grid(row=2, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="left")
        def accept():
            result["apply"] = True
            win.destroy()
        ttk.Button(buttons, text="Apply to editor", command=accept, style="Accent.TButton").pack(side="left", padx=(8, 0))
        win.grab_set()
        self.wait_window(win)
        return bool(result["apply"])

    def _apply_full_preset_payload(self, data, mark_dirty=True):
        style = data.get("hud_style")
        if style in HUD_STYLES:
            self.hud_style.set(style)
            self._update_hud_preview()
        display_mode = data.get("display_mode")
        if isinstance(display_mode, str) and display_mode:
            self.display_mode.set(display_mode)
        resolution_preset = data.get("resolution_preset")
        if isinstance(resolution_preset, str) and resolution_preset:
            self.resolution_preset.set(resolution_preset)
        for key, value in data.get("game_vars", {}).items():
            var = self.vars.get(key)
            if var is not None:
                self._set_tk_var_from_preset(var, value)
        for key, value in data.get("game_user_settings_vars", {}).items():
            var = self.gus_vars.get(key)
            if var is not None:
                self._set_tk_var_from_preset(var, value)
        for key, value in data.get("volumes_percent", {}).items():
            var = self.volume_vars.get(key)
            if var is None:
                continue
            try:
                pct = max(0.0, min(100.0, float(value)))
                var.set(pct)
                if key in self.volume_value_labels:
                    shown = f"{int(round(pct))}%" if abs(pct - round(pct)) < 0.0001 else f"{pct:.1f}%"
                    self.volume_value_labels[key].set(shown)
            except Exception:
                pass
        for key, value in data.get("region_filters", {}).items():
            var = self.region_vars.get(key)
            if var is not None:
                var.set(bool(value))
        for key, value in data.get("colors", {}).items():
            row = self.color_rows.get(key)
            if row is None:
                continue
            if value is None:
                row.load_as_game_default()
            elif isinstance(value, str):
                row.load(value)
        try:
            x = str(self.gus_vars["ResolutionSizeX"].get()).strip()
            y = str(self.gus_vars["ResolutionSizeY"].get()).strip()
            if x and y:
                self.resolution_preset.set(f"{x} x {y}")
        except Exception:
            pass
        if mark_dirty:
            self._mark_dirty()

    # ------------------------------------------------------------------ UI --
    def _build_ui(self):
        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(4, weight=1)

        filebar = ttk.Frame(root)
        filebar.grid(row=0, column=0, sticky="ew")
        filebar.columnconfigure(1, weight=1)

        ttk.Label(filebar, text="Game.ini").grid(row=0, column=0, padx=(0, 8), pady=2)
        ttk.Entry(filebar, textvariable=self.path).grid(row=0, column=1, sticky="ew", pady=2)
        ttk.Button(filebar, text="Browse…", command=self.browse).grid(row=0, column=2, padx=(8, 0), pady=2)

        ttk.Label(filebar, text="GameUserSettings.ini").grid(row=1, column=0, padx=(0, 8), pady=2)
        ttk.Entry(filebar, textvariable=self.user_settings_path).grid(row=1, column=1, sticky="ew", pady=2)
        ttk.Button(filebar, text="Browse…", command=self.browse_user_settings).grid(row=1, column=2, padx=(8, 0), pady=2)

        ttk.Button(filebar, text="Reload from disk", command=self.load_files).grid(
            row=0, column=3, rowspan=2, padx=(8, 0), sticky="ns"
        )
        ttk.Button(filebar, text="Open folder", command=self.open_folder).grid(
            row=0, column=4, rowspan=2, padx=(8, 0), sticky="ns"
        )

        self.theme_button = ttk.Button(
            filebar,
            text="🎨 Theme",
            width=14,
            command=self.choose_ui_theme,
        )
        self.theme_button.grid(
            row=0, column=5, rowspan=2, padx=(8, 0), sticky="ns"
        )
        self.add_tooltip(
            self.theme_button,
            "Choose AngelTune's interface theme. The selected theme is remembered "
            "for future launches.",
        )

        ttk.Button(
            filebar,
            text="Detect configs",
            command=self.auto_detect_configs,
        ).grid(row=0, column=6, rowspan=2, padx=(8, 0), sticky="ns")

        ttk.Label(
            filebar,
            textvariable=self.config_source_status,
            foreground="#666",
            wraplength=1000,
            justify="left",
        ).grid(row=2, column=0, columnspan=7, sticky="w", pady=(5, 0))

        note = ttk.Label(
            root,
            text=(
                "Safe scope: edits known values in Game.ini and GameUserSettings.ini only. "
                "Automatic backups are created before every successful save."
            ),
            foreground="#555",
        )
        note.grid(row=1, column=0, sticky="w", pady=(8, 8))

        searchbar = ttk.Frame(root)
        searchbar.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        searchbar.columnconfigure(1, weight=1)
        ttk.Label(searchbar, text="Find option").grid(
            row=0, column=0, padx=(0, 8)
        )
        self.search_box = ttk.Entry(
            searchbar,
            textvariable=self.search_var,
        )
        self.search_box.grid(row=0, column=1, sticky="ew")
        self.search_box.bind("<KeyRelease>", self._on_search_keyrelease)
        self.search_box.bind("<Return>", self.jump_to_search)
        self.search_box.bind("<Escape>", self._hide_search_suggestions)
        self.search_box.bind("<Tab>", self._accept_first_suggestion)
        self.search_box.bind("<Right>", self._accept_first_suggestion)
        self.add_tooltip(
            self.search_box,
            "Search by option name or config key. Press Enter or use Go to jump "
            "to the first match; AngelTune scrolls to it and highlights it briefly.",
        )

        self.search_filter_combo = ttk.Combobox(
            searchbar,
            textvariable=self.search_tab_filter,
            state="readonly",
            width=20,
            values=["All tabs"],
        )
        self.search_filter_combo.grid(row=0, column=2, padx=(8, 0))
        self.search_filter_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._on_search_keyrelease(None),
        )

        ttk.Button(searchbar, text="Go", command=self.jump_to_search).grid(
            row=0, column=3, padx=(8, 0)
        )
        ttk.Button(
            searchbar,
            text="★ Favorite",
            command=self.favorite_current_search,
        ).grid(row=0, column=4, padx=(8, 0))
        ttk.Button(
            searchbar,
            text="Clear",
            command=self.clear_search,
        ).grid(row=0, column=5, padx=(8, 0))

        # Custom autocomplete list: unlike a native Combobox dropdown, this does
        # not steal keyboard focus while the user is still typing.
        self.search_suggestion_frame = ttk.Frame(searchbar)
        self.search_suggestion_frame.grid(
            row=1, column=1, sticky="ew", pady=(3, 0)
        )
        self.search_suggestion_frame.columnconfigure(0, weight=1)

        self.search_suggestions = tk.Listbox(
            self.search_suggestion_frame,
            height=5,
            exportselection=False,
            activestyle="dotbox",
        )
        self.search_suggestions.grid(row=0, column=0, sticky="ew")
        self.search_suggestions.bind(
            "<ButtonRelease-1>", self._on_suggestion_click
        )
        self.search_suggestions.bind(
            "<Double-Button-1>", self._on_suggestion_click
        )
        self.search_suggestions.bind(
            "<Return>", self._on_suggestion_activate
        )

        suggestion_scroll = ttk.Scrollbar(
            self.search_suggestion_frame,
            orient="vertical",
            command=self.search_suggestions.yview,
        )
        suggestion_scroll.grid(row=0, column=1, sticky="ns")
        self.search_suggestions.configure(
            yscrollcommand=suggestion_scroll.set
        )
        self.search_suggestion_frame.grid_remove()

        ttk.Label(
            searchbar,
            text=(
                "Search by option name, key, tab, aliases, or multiple words. Use the tab filter "
                "to narrow results. Tab/Right Arrow accepts the first suggestion."
            ),
            foreground="#666",
            wraplength=760,
            justify="left",
        ).grid(row=2, column=1, sticky="w", pady=(3, 0))

        ttk.Label(
            searchbar,
            textvariable=self.config_value_source_var,
            style="Muted.TLabel",
            wraplength=950,
            justify="left",
        ).grid(row=3, column=1, columnspan=5, sticky="w", pady=(2, 0))

        presetbar = ttk.LabelFrame(root, text="Presets", padding=(8, 6))
        presetbar.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        presetbar.columnconfigure(1, weight=1)

        ttk.Label(presetbar, text="Preset").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.preset_combo = ttk.Combobox(
            presetbar,
            textvariable=self.preset_var,
            state="readonly",
        )
        self.preset_combo.grid(row=0, column=1, sticky="ew")
        self.preset_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self.apply_selected_preset(),
        )

        ttk.Button(
            presetbar,
            text="Save current as…",
            command=self.save_current_preset,
        ).grid(row=0, column=2, padx=(8, 0))

        ttk.Button(
            presetbar,
            text="Apply",
            command=self.apply_selected_preset,
        ).grid(row=0, column=3, padx=(8, 0))

        ttk.Button(
            presetbar,
            text="Delete",
            command=self.delete_selected_preset,
        ).grid(row=0, column=4, padx=(8, 0))

        ttk.Button(
            presetbar,
            text="Import…",
            command=self.import_preset_file,
        ).grid(row=0, column=5, padx=(8, 0))

        ttk.Button(
            presetbar,
            text="Export / Share…",
            command=self.export_selected_preset,
        ).grid(row=0, column=6, padx=(8, 0))

        ttk.Button(
            presetbar,
            text="Open presets",
            command=self.open_preset_folder,
        ).grid(row=0, column=7, padx=(8, 0))

        ttk.Label(
            presetbar,
            text=(
                "Apply now opens a preview first. Nothing is written to the INI files until Save changes."
            ),
            foreground="#666",
            wraplength=900,
            justify="left",
        ).grid(row=1, column=1, columnspan=7, sticky="w", pady=(4, 0))
        self.add_tooltip(
            self.preset_combo,
            "Choose a saved full preset. Applying it shows a change preview before modifying the editor.",
        )

        self.tabs = ttk.Notebook(root)
        self.tabs.grid(row=4, column=0, sticky="nsew")

        self._build_home_tab()
        self._build_favorites_tab()
        self._build_hud_tab()
        self._build_display_tab()
        self._build_general_tab()
        self._build_graphics_tab()
        self._build_sound_tab()
        self._build_items_tab()
        self._build_gameplay_tab()
        self._build_workshop_canvas_tab()
        self._build_condo_tab()
        self._build_privacy_content_tab()
        self._build_events_tab()
        self._build_profile_tab()
        self._build_backup_tools_tab()
        self._build_advanced_tab()
        self._build_discovery_tab()

        self._refresh_search_choices()
        self._refresh_search_filter_values()
        self.refresh_preset_list()
        self.refresh_text_hat_preset_list()
        self._refresh_favorites_ui()
        self._refresh_color_preset_choices()
        self.refresh_backup_history()
        self.update_dashboard()

        bottom = ttk.Frame(root)
        bottom.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        bottom.columnconfigure(0, weight=1)
        status_wrap = ttk.Frame(bottom)
        status_wrap.grid(row=0, column=0, sticky="ew")
        status_wrap.columnconfigure(0, weight=1)
        ttk.Label(status_wrap, textvariable=self.status).grid(
            row=0, column=0, sticky="w"
        )
        self.dirty_status_label = ttk.Label(
            status_wrap,
            textvariable=self.dirty_status,
            style="Muted.TLabel",
            cursor="hand2",
        )
        self.dirty_status_label.grid(row=1, column=0, sticky="w")
        self.dirty_status_label.bind(
            "<Button-1>", lambda _e: self.show_config_diff_viewer()
        )
        self.add_tooltip(
            self.dirty_status_label,
            "Click to open the Unsaved Changes / Config Diff overview.",
        )

        ttk.Button(
            bottom, text="Undo", command=self.undo_since_load
        ).grid(row=0, column=1, padx=(8, 0))
        ttk.Button(
            bottom, text="Reset tab", command=self.reset_current_tab
        ).grid(row=0, column=2, padx=(8, 0))
        ttk.Button(
            bottom, text="Preview changes", command=self.show_changes_preview
        ).grid(row=0, column=3, padx=(8, 0))
        ttk.Button(
            bottom, text="Create backup", command=self.create_manual_backup
        ).grid(row=0, column=4, padx=(8, 0))
        ttk.Button(
            bottom, text="Save changes", command=self.save_changes,
            style="Accent.TButton",
        ).grid(row=0, column=5, padx=(8, 0))

        # Scroll selected category with the mouse wheel, except inside controls
        # that have their own scrolling behavior.
        self.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        self.bind_all("<Button-4>", self._on_linux_wheel, add="+")
        self.bind_all("<Button-5>", self._on_linux_wheel, add="+")

    def create_scrollable_tab(self, title):
        outer = ttk.Frame(self.tabs)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)
        self.tabs.add(outer, text=title)

        canvas_bg = ttk.Style().lookup("TFrame", "background") or self.cget("background")
        canvas = tk.Canvas(
            outer,
            highlightthickness=0,
            borderwidth=0,
            background=canvas_bg,
        )
        scrollbar = ttk.Scrollbar(
            outer, orient="vertical", command=canvas.yview
        )
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        body = ttk.Frame(canvas)
        body.columnconfigure(0, weight=1)
        window_id = canvas.create_window((0, 0), window=body, anchor="nw")

        def update_scrollregion(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def fit_width(event):
            canvas.itemconfigure(window_id, width=max(1, event.width))

        body.bind("<Configure>", update_scrollregion)
        canvas.bind("<Configure>", fit_width)

        info = {
            "name": title,
            "outer": outer,
            "canvas": canvas,
            "body": body,
        }
        self.tab_infos[title] = info
        self._current_tab_name = title
        return body

    def section(self, parent, title, row):
        box = ttk.LabelFrame(parent, text=title, padding=10)
        box.grid(row=row, column=0, sticky="ew", padx=10, pady=(10, 0))
        box.columnconfigure(1, weight=1)
        self.register_search(title, "", box)
        return box

    def register_search(self, label, key, widget):
        if not self._current_tab_name:
            return
        display = f"{label}  [{self._current_tab_name}]"
        if key:
            display = f"{label} - {key}  [{self._current_tab_name}]"
        rec = {
            "display": display,
            "label": label,
            "key": key,
            "tab": self._current_tab_name,
            "widget": widget,
        }
        self.search_records.append(rec)

        if key:
            try:
                wid = str(widget)
                if wid not in self._auto_tooltip_widget_ids:
                    shown_key = key.split(":", 1)[-1] if key.startswith("GameUserSettings:") else key
                    self.add_tooltip(
                        widget,
                        f"{label}\nConfig key: {shown_key}\nRight-click for Copy config key and source info.",
                    )
                    self._auto_tooltip_widget_ids.add(wid)
                self._bind_setting_context(widget, rec)
            except Exception:
                pass

    def _refresh_search_choices(self, records=None):
        records = self.search_records if records is None else records

        unique_records = []
        seen = set()
        for rec in records:
            if rec["display"] in seen:
                continue
            seen.add(rec["display"])
            unique_records.append(rec)

        self.filtered_search_records = unique_records

        if not hasattr(self, "search_suggestions"):
            return

        self.search_suggestions.delete(0, tk.END)
        for rec in unique_records:
            self.search_suggestions.insert(tk.END, rec["display"])

        query = self.search_var.get().strip() if hasattr(self, "search_var") else ""
        if query and unique_records:
            visible_rows = min(6, len(unique_records))
            self.search_suggestions.configure(height=max(1, visible_rows))
            self.search_suggestion_frame.grid()
        else:
            self.search_suggestion_frame.grid_remove()

    def _search_prefix_match(self, rec, query):
        """Flexible search with common human-friendly aliases."""
        q = query.strip().lower()
        if not q:
            return True
        haystack = " ".join([
            rec.get("label", ""),
            rec.get("key", ""),
            rec.get("tab", ""),
            rec.get("display", ""),
        ]).lower()

        alias_tokens = []
        for canonical, aliases in SEARCH_ALIAS_GROUPS.items():
            group = [canonical] + list(aliases)
            if any(term in haystack for term in group):
                alias_tokens.extend(group)
        expanded = haystack + " " + " ".join(alias_tokens)

        terms = [t for t in re.split(r"\s+", q) if t]
        return all(term in expanded for term in terms)

    def _on_search_keyrelease(self, event):
        # Navigation/accept keys are handled by their own bindings.
        if event is not None and event.keysym in {
            "Up", "Down", "Return", "Escape", "Tab",
            "Right", "Left", "Home", "End"
        }:
            return

        query = self.search_var.get().strip().lower()

        if not query:
            self.filtered_search_records = []
            self.search_suggestions.delete(0, tk.END)
            self.search_suggestion_frame.grid_remove()
            return

        tab_filter = self.search_tab_filter.get().strip()
        matches = [
            rec for rec in self.search_records
            if self._search_prefix_match(rec, query)
            and (tab_filter == "All tabs" or rec.get("tab") == tab_filter)
        ]
        self._refresh_search_choices(matches)

        # Keep the caret/focus in the text field. The suggestion list is only
        # visual until the user clicks it or accepts a suggestion.
        self.search_box.focus_set()
        self.search_box.icursor(tk.END)

    def _hide_search_suggestions(self, _event=None):
        if hasattr(self, "search_suggestion_frame"):
            self.search_suggestion_frame.grid_remove()
        return "break" if _event is not None else None

    def _accept_first_suggestion(self, event=None):
        records = getattr(self, "filtered_search_records", [])
        if not records:
            return None

        # Do not hijack Right Arrow when the caret is in the middle of the text.
        if event is not None and getattr(event, "keysym", "") == "Right":
            try:
                if self.search_box.index(tk.INSERT) < len(self.search_var.get()):
                    return None
            except Exception:
                pass

        self.search_var.set(records[0]["display"])
        self.search_box.icursor(tk.END)
        self.search_box.focus_set()
        return "break"

    def _on_suggestion_click(self, _event=None):
        selection = self.search_suggestions.curselection()
        if not selection:
            return
        index = selection[0]
        records = getattr(self, "filtered_search_records", [])
        if index >= len(records):
            return
        self.search_var.set(records[index]["display"])
        self.config_value_source_var.set(self._value_source_for_record(records[index]))
        self.search_box.focus_set()
        self.search_box.icursor(tk.END)

    def _on_suggestion_activate(self, _event=None):
        self._on_suggestion_click()
        self.jump_to_search()
        return "break"

    def jump_to_search(self, _event=None):
        query = self.search_var.get().strip()
        if not query:
            self.status.set("Type an option name or Game.ini key first.")
            return

        q = query.lower()
        exact = [
            rec for rec in self.search_records
            if q == rec["display"].lower()
            or q == rec["label"].lower()
            or q == rec["key"].lower()
        ]
        candidates = exact or [
            rec for rec in self.search_records
            if self._search_prefix_match(rec, q)
        ]
        if not candidates:
            self.status.set(f'No option found for "{query}".')
            return

        rec = candidates[0]
        self.config_value_source_var.set(self._value_source_for_record(rec))
        self.search_suggestion_frame.grid_remove()
        info = self.tab_infos[rec["tab"]]
        self.tabs.select(info["outer"])
        if rec["tab"] == "Events":
            self._reveal_event_target(rec["widget"])
        self.update_idletasks()

        body = info["body"]
        canvas = info["canvas"]
        widget = rec["widget"]

        try:
            # Position once immediately and once again after the newly selected
            # tab has fully settled. Canvas.yview_moveto() expects a fraction
            # of the TOTAL scroll region, not a fraction of only the scrollable
            # remainder. The older calculation used (content - viewport) as the
            # denominator, which could scroll too far down and leave the found
            # option just above the visible area.
            self._scroll_search_target_into_view(body, canvas, widget)
            self.after(
                90,
                lambda b=body, c=canvas, w=widget:
                    self._scroll_search_target_into_view(b, c, w),
            )
            self.after(120, lambda: self._focus_search_target(widget))
            self.after(150, lambda: self._highlight_search_target(widget))
        except Exception:
            pass

        self.status.set(
            f'Jumped to "{rec["label"]}" in {rec["tab"]} - highlighted.'
        )

    def _scroll_search_target_into_view(self, body, canvas, widget):
        """Scroll the selected tab so a Find-option result is clearly visible."""
        try:
            self.update_idletasks()

            # Coordinates relative to the scrollable body stay valid even when
            # the canvas was already scrolled before the search.
            target_y = widget.winfo_rooty() - body.winfo_rooty()
            target_h = max(widget.winfo_height(), widget.winfo_reqheight(), 1)
            viewport_h = max(canvas.winfo_height(), 1)

            bbox = canvas.bbox("all")
            if bbox:
                region_top = float(bbox[1])
                region_bottom = float(bbox[3])
                content_h = max(region_bottom - region_top, 1.0)
            else:
                region_top = 0.0
                content_h = float(max(body.winfo_reqheight(), 1))

            # Aim around 38% down from the top. This leaves useful context above
            # the result while making sure the control itself is fully visible.
            desired_screen_y = min(
                max(70.0, viewport_h * 0.38),
                max(70.0, viewport_h - target_h - 45.0),
            )
            desired_top = float(target_y) - desired_screen_y
            max_top = max(content_h - viewport_h, 0.0)
            desired_top = max(0.0, min(desired_top, max_top))

            # yview_moveto uses a fraction of the full scroll region.
            fraction = desired_top / content_h if content_h > 0 else 0.0
            canvas.yview_moveto(max(0.0, min(fraction, 1.0)))
            self.update_idletasks()

            # Small correction based on the actual on-screen result. This also
            # handles widgets nested inside frames with their own padding.
            canvas_top = canvas.winfo_rooty()
            actual_y = widget.winfo_rooty() - canvas_top
            if actual_y < 45:
                correction = actual_y - 75
            elif actual_y + target_h > viewport_h - 35:
                correction = (actual_y + target_h) - (viewport_h - 70)
            else:
                correction = 0

            if correction:
                current = canvas.yview()
                current_top = current[0] * content_h
                corrected_top = max(
                    0.0,
                    min(current_top + correction, max_top),
                )
                corrected_fraction = (
                    corrected_top / content_h if content_h > 0 else 0.0
                )
                canvas.yview_moveto(
                    max(0.0, min(corrected_fraction, 1.0))
                )
        except Exception:
            pass

    def _focus_search_target(self, widget):
        try:
            widget.focus_set()
        except Exception:
            pass

    def _clear_search_highlight(self):
        job = getattr(self, "_search_highlight_job", None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
            self._search_highlight_job = None

        state = getattr(self, "_search_highlight_state", None)
        if not state:
            return

        widget, kind, old = state
        try:
            if kind == "ttk":
                widget.configure(style=old)
            elif kind == "tk":
                widget.configure(**old)
        except Exception:
            pass
        self._search_highlight_state = None

    def _highlight_search_target(self, widget):
        """Temporarily highlight the option reached through Find option."""
        self._clear_search_highlight()

        try:
            if not widget.winfo_exists():
                return
        except Exception:
            return

        style_map = {
            "TFrame": "SearchHighlight.TFrame",
            "TLabelframe": "SearchHighlight.TLabelframe",
            "TCheckbutton": "SearchHighlight.TCheckbutton",
            "TEntry": "SearchHighlight.TEntry",
            "TCombobox": "SearchHighlight.TCombobox",
            "TButton": "SearchHighlight.TButton",
            "TSpinbox": "SearchHighlight.TSpinbox",
            "TScale": "SearchHighlight.Horizontal.TScale",
            "TLabel": "SearchHighlight.TLabel",
            "Treeview": "SearchHighlight.Treeview",
        }

        target = widget
        while target is not None:
            try:
                cls = target.winfo_class()
            except Exception:
                break

            if cls in style_map:
                try:
                    old_style = target.cget("style")
                except Exception:
                    old_style = ""
                try:
                    target.configure(style=style_map[cls])
                    self._search_highlight_state = (
                        target,
                        "ttk",
                        old_style,
                    )
                    break
                except Exception:
                    pass

            if isinstance(target, (tk.Text, tk.Listbox)):
                try:
                    old = {
                        "highlightthickness": target.cget("highlightthickness"),
                        "highlightbackground": target.cget("highlightbackground"),
                        "highlightcolor": target.cget("highlightcolor"),
                    }
                    palette = self._current_theme_palette()
                    target.configure(
                        highlightthickness=3,
                        highlightbackground=palette["accent_hover"],
                        highlightcolor=palette["accent_hover"],
                    )
                    self._search_highlight_state = (
                        target,
                        "tk",
                        old,
                    )
                    break
                except Exception:
                    pass

            target = getattr(target, "master", None)

        if self._search_highlight_state:
            self._search_highlight_job = self.after(
                2200,
                self._clear_search_highlight,
            )

    def _selected_scroll_canvas(self):
        selected = self.tabs.select()
        for info in self.tab_infos.values():
            if str(info["outer"]) == selected:
                return info["canvas"]
        return None

    def _wheel_target_is_local_control(self, event):
        """
        Return True when the wheel is over a control that should handle its
        own scrolling instead of moving the surrounding AngelTune page.

        ttk Combobox popdowns can report a different event widget on Windows,
        so we also inspect the widget physically under the mouse pointer.
        """
        candidates = []

        event_widget = getattr(event, "widget", None)
        if event_widget is not None:
            candidates.append(event_widget)

        try:
            pointer_widget = self.winfo_containing(
                self.winfo_pointerx(),
                self.winfo_pointery(),
            )
            if pointer_widget is not None and pointer_widget not in candidates:
                candidates.append(pointer_widget)
        except Exception:
            pass

        own_scroll_classes = {
            "text",
            "listbox",
            "spinbox",
            "tspinbox",
            "combobox",
            "tcombobox",
            "treeview",
        }

        for widget in candidates:
            current = widget
            for _depth in range(8):
                if current is None:
                    break

                try:
                    cls = str(current.winfo_class()).lower()
                except Exception:
                    cls = ""

                try:
                    path = str(current).lower()
                except Exception:
                    path = ""

                if cls in own_scroll_classes:
                    return True

                # ttk::combobox::PopdownWindow creates a separate popdown
                # hierarchy. Depending on Tk/Windows version the list may not
                # arrive here with TCombobox as event.widget, but its widget
                # path still contains "popdown".
                if "popdown" in path or "combobox" in path:
                    return True

                try:
                    parent = current.master
                except Exception:
                    parent = None

                if parent is current:
                    break
                current = parent

        return False

    def _on_mousewheel(self, event):
        # bind_all runs after normal widget/class bindings. Returning "break"
        # here keeps the wheel event from falling through to AngelTune's page
        # scroller while still allowing the dropdown/list control to handle it.
        if self._wheel_target_is_local_control(event):
            return "break"

        canvas = self._selected_scroll_canvas()
        if canvas is None:
            return

        delta = getattr(event, "delta", 0)
        if delta:
            steps = -1 if delta > 0 else 1
            canvas.yview_scroll(steps * 3, "units")
            return "break"

    def _on_linux_wheel(self, event):
        if self._wheel_target_is_local_control(event):
            return "break"

        canvas = self._selected_scroll_canvas()
        if canvas is None:
            return

        canvas.yview_scroll(-3 if event.num == 4 else 3, "units")
        return "break"

    def bool_control(self, parent, row, label, key):
        var = tk.BooleanVar(value=False)
        self.vars[key] = var
        control = ttk.Checkbutton(parent, text=label, variable=var)
        control.grid(
            row=row, column=0, columnspan=2, sticky="w", pady=3
        )
        self.register_search(label, key, control)
        return control

    def spin_control(
        self, parent, row, label, key, from_, to, inc=1.0, width=10
    ):
        var = tk.StringVar()
        self.vars[key] = var
        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", pady=4
        )
        control = ttk.Spinbox(
            parent,
            from_=from_,
            to=to,
            increment=inc,
            textvariable=var,
            width=width,
        )
        control.grid(row=row, column=1, sticky="w", pady=4)
        self.register_search(label, key, control)
        return control

    def text_control(self, parent, row, label, key, width=48):
        var = tk.StringVar()
        self.vars[key] = var
        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", pady=4, padx=(0, 10)
        )
        control = ttk.Entry(parent, textvariable=var, width=width)
        control.grid(row=row, column=1, sticky="ew", pady=4)
        self.register_search(label, key, control)
        return control

    def volume_control(self, parent, row, label, key):
        var = tk.DoubleVar(value=100.0)
        value_label = tk.StringVar(value="100%")
        self.volume_vars[key] = var
        self.volume_value_labels[key] = value_label

        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", pady=3, padx=(0, 10)
        )
        control = ttk.Scale(
            parent,
            from_=0,
            to=100,
            orient="horizontal",
            variable=var,
        )
        control.grid(row=row, column=1, sticky="ew", pady=3)

        value_entry = ttk.Entry(
            parent,
            textvariable=value_label,
            width=7,
            justify="right",
        )
        value_entry.grid(
            row=row, column=2, sticky="e", padx=(8, 0), pady=3
        )

        def format_pct(value):
            try:
                pct = max(0.0, min(100.0, float(value)))
            except Exception:
                pct = 0.0

            if abs(pct - round(pct)) < 0.0001:
                return f"{int(round(pct))}%"
            return f"{pct:.1f}%"

        def update_entry(_value=None):
            value_label.set(format_pct(var.get()))

        def apply_entry(_event=None):
            raw = value_label.get().strip().replace(",", ".")
            if raw.endswith("%"):
                raw = raw[:-1].strip()

            try:
                pct = float(raw)
            except ValueError:
                value_label.set(format_pct(var.get()))
                self.status.set(
                    f'{label}: enter a percentage from 0 to 100.'
                )
                return "break" if _event is not None else None

            pct = max(0.0, min(100.0, pct))
            var.set(pct)
            value_label.set(format_pct(pct))
            self.status.set(f"{label}: {format_pct(pct)}")
            return "break" if _event is not None and getattr(_event, "keysym", "") == "Return" else None

        # Save the callback so typed values can also be committed if the user
        # clicks Save changes while the cursor is still inside the field.
        if not hasattr(self, "volume_entry_apply"):
            self.volume_entry_apply = {}
        self.volume_entry_apply[key] = apply_entry

        control.configure(command=update_entry)
        value_entry.bind("<Return>", apply_entry)
        value_entry.bind("<FocusOut>", apply_entry)

        update_entry()
        self.register_search(label, key, control)
        self.register_search(label + " percentage", key, value_entry)
        return control


    def gus_bool_control(self, parent, row, label, key):
        var = tk.BooleanVar(value=False)
        self.gus_vars[key] = var
        control = ttk.Checkbutton(parent, text=label, variable=var)
        control.grid(row=row, column=0, columnspan=2, sticky="w", pady=3)
        self.register_search(label, f"GameUserSettings:{key}", control)
        return control

    def gus_spin_control(self, parent, row, label, key, from_, to, inc=1.0, width=10):
        var = tk.StringVar()
        self.gus_vars[key] = var
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=4)
        control = ttk.Spinbox(
            parent, from_=from_, to=to, increment=inc, textvariable=var, width=width
        )
        control.grid(row=row, column=1, sticky="w", pady=4)
        self.register_search(label, f"GameUserSettings:{key}", control)
        return control

    def _apply_resolution_preset(self, _event=None):
        raw = self.resolution_preset.get().lower().replace("×", "x")
        m = re.match(r"\\s*(\\d+)\\s*x\\s*(\\d+)\\s*$", raw)
        if not m:
            self.status.set("Resolution preset must look like 2560 x 1440.")
            return
        self.gus_vars["ResolutionSizeX"].set(m.group(1))
        self.gus_vars["ResolutionSizeY"].set(m.group(2))
        self.status.set(f"Resolution set to {m.group(1)} x {m.group(2)}. Save to apply.")

    # ------------------------------------------------------- color presets --
    def _all_color_presets(self):
        result = dict(BUILTIN_COLOR_PRESETS)
        for name, value in self.custom_color_presets.items():
            try:
                result[str(name)] = normalize_hex_color(value)
            except Exception:
                pass
        return result

    def _refresh_color_preset_choices(self):
        if not hasattr(self, "color_preset_combo"):
            return
        presets = self._all_color_presets()
        names = list(presets.keys())
        self.color_preset_combo["values"] = names
        if self.color_preset_var.get() not in presets:
            self.color_preset_var.set(names[0] if names else "")

    def apply_color_preset(self, target="hud_pair"):
        name = self.color_preset_var.get().strip()
        value = self._all_color_presets().get(name)
        if not value:
            self.status.set("Choose a color preset first.")
            return
        rgba = rgba_string(hex_to_rgb01(value), 1.0)
        if target == "hud_pair":
            keys = ["Inventory.Color", "HUD.KeyPrompt.Color"]
        else:
            keys = list(self.color_rows.keys())
        for key in keys:
            row = self.color_rows.get(key)
            if row is not None:
                row.load(rgba)
        self._mark_dirty()
        self.status.set(f'Applied color preset "{name}" to {len(keys)} color setting(s).')

    def save_custom_color_preset(self):
        row = self.color_rows.get("Inventory.Color")
        if row is None or row.use_game_default:
            messagebox.showinfo(APP_NAME, "Choose a custom Inventory Color first.")
            return
        name = simpledialog.askstring(
            APP_NAME,
            "Name for this color preset:",
            parent=self,
        )
        if name is None:
            return
        name = name.strip()
        if not name:
            return
        try:
            value = normalize_hex_color(row.hex_var.get())
        except ValueError as e:
            messagebox.showerror(APP_NAME, str(e))
            return
        self.custom_color_presets[name] = value
        self.color_preset_var.set(name)
        self._save_tool_settings()
        self._refresh_color_preset_choices()
        self.status.set(f'Saved color preset "{name}" ({value}).')

    # --------------------------------------------------------- sound groups --
    def _set_volume_value(self, key, value):
        var = self.volume_vars.get(key)
        if var is None:
            return
        pct = max(0.0, min(100.0, float(value)))
        var.set(pct)
        label = self.volume_value_labels.get(key)
        if label is not None:
            shown = f"{int(pct)}%" if abs(pct - round(pct)) < 0.0001 else f"{pct:.1f}%"
            label.set(shown)

    def apply_sound_group(self, mode):
        if mode == "restore":
            snap = self._loaded_snapshot or {}
            for key, value in snap.get("volumes_percent", {}).items():
                self._set_volume_value(key, value)
            self._refresh_dirty_from_snapshot()
            self.status.set("Sound sliders restored to their loaded values.")
            return

        if mode == "all100":
            updates = {key: 100 for key in self.volume_vars}
        elif mode == "all50":
            updates = {key: 50 for key in self.volume_vars}
        elif mode == "mute":
            updates = {key: 0 for key in self.volume_vars}
        elif mode == "media_off":
            updates = {
                "Volume.MusicVolume": 0,
                "Volume.MediaVolume": 0,
                "Volume.PlazaMusicVolume": 0,
                "Volume.SoundEmitterVolume": 0,
                "Volume.WorkshopSoundVolume": 0,
                "MediaVolume": 0,
            }
        elif mode == "voice_off":
            updates = {
                "Volume.VoiceVolume": 0,
                "Volume.VOVolume": 0,
            }
        else:
            return

        for key, value in updates.items():
            self._set_volume_value(key, value)
        self._mark_dirty()
        self.status.set("Sound group applied. Save changes to write it to Game.ini.")

    # ----------------------------------------------- dirty / undo / preview --
    def _install_change_tracking(self):
        tracked = []
        tracked.extend(self.vars.values())
        tracked.extend(self.gus_vars.values())
        tracked.extend(self.volume_vars.values())
        tracked.extend(self.region_vars.values())
        tracked.extend([
            self.hud_style,
            self.display_mode,
            self.resolution_preset,
        ])
        seen = set()
        for var in tracked:
            if id(var) in seen:
                continue
            seen.add(id(var))
            try:
                var.trace_add("write", lambda *_args: self._mark_dirty())
            except Exception:
                pass
        for row in self.color_rows.values():
            row.set_dirty_callback(self._mark_dirty)

    def _capture_editor_snapshot(self):
        data = self._capture_preset_state()
        data["link_hud_main_colors"] = bool(self.link_hud_main_colors.get())
        return data

    def _snapshot_signature(self, snapshot):
        try:
            return json.dumps(snapshot, sort_keys=True, ensure_ascii=False, default=str)
        except Exception:
            return repr(snapshot)

    def _update_window_title(self):
        star = " *" if self.is_dirty else ""
        self.title(f"{APP_NAME} v{APP_VERSION}{star} - Tower Unite Config Editor")

        if self.is_dirty:
            try:
                game_keys, gus_keys = self._changed_editor_keys()
                count = len(game_keys) + len(gus_keys)
            except Exception:
                count = 0

            if count == 1:
                self.dirty_status.set("1 unsaved config change")
            elif count > 1:
                self.dirty_status.set(f"{count} unsaved config changes")
            else:
                self.dirty_status.set("Unsaved changes")
        else:
            self.dirty_status.set("Saved / loaded state")

    def _mark_dirty(self):
        if self._suppress_dirty:
            return
        self.is_dirty = True
        self._update_window_title()
        self.update_dashboard()
        self._schedule_recovery_write()
        query = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        if query:
            for rec in self.search_records:
                if query in {rec["display"].lower(), rec["label"].lower(), rec["key"].lower()}:
                    self.config_value_source_var.set(self._value_source_for_record(rec))
                    break

    def _refresh_dirty_from_snapshot(self):
        if self._loaded_snapshot is None:
            return
        try:
            current = self._capture_editor_snapshot()
            self.is_dirty = (
                self._snapshot_signature(current)
                != self._snapshot_signature(self._loaded_snapshot)
            )
        except Exception:
            self.is_dirty = True
        self._update_window_title()

    def _set_clean_baseline(self):
        try:
            self._loaded_snapshot = self._capture_editor_snapshot()
        except Exception:
            self._loaded_snapshot = None
        self.is_dirty = False
        self._update_window_title()
        self.update_dashboard()

    def _restore_editor_snapshot(self, snapshot):
        if not snapshot:
            return
        old_suppress = self._suppress_dirty
        self._suppress_dirty = True
        try:
            style = snapshot.get("hud_style")
            if style in HUD_STYLES:
                self.hud_style.set(style)
            if snapshot.get("display_mode"):
                self.display_mode.set(snapshot["display_mode"])
            if snapshot.get("resolution_preset"):
                self.resolution_preset.set(snapshot["resolution_preset"])

            for key, value in snapshot.get("game_vars", {}).items():
                var = self.vars.get(key)
                if var is not None:
                    self._set_tk_var_from_preset(var, value)
            for key, value in snapshot.get("game_user_settings_vars", {}).items():
                var = self.gus_vars.get(key)
                if var is not None:
                    self._set_tk_var_from_preset(var, value)
            for key, value in snapshot.get("volumes_percent", {}).items():
                self._set_volume_value(key, value)
            for key, value in snapshot.get("region_filters", {}).items():
                var = self.region_vars.get(key)
                if var is not None:
                    var.set(bool(value))
            for key, value in snapshot.get("colors", {}).items():
                row = self.color_rows.get(key)
                if row is None:
                    continue
                if value is None:
                    row.load_as_game_default()
                else:
                    row.load(value)
            self.link_hud_main_colors.set(bool(snapshot.get("link_hud_main_colors", False)))
            self._update_hud_preview()
        finally:
            self._suppress_dirty = old_suppress
        self.update_dashboard()

    def undo_since_load(self):
        if not self._loaded_snapshot:
            self.status.set("Nothing has been loaded yet.")
            return

        pending_rows, _error = self._collect_change_rows()
        count = len(pending_rows)

        self._restore_editor_snapshot(self._loaded_snapshot)
        self.is_dirty = False
        self._update_window_title()
        self.status.set("Unsaved editor changes were reverted to the last loaded/saved state.")

        if count:
            details = self._format_change_details(
                pending_rows,
                f"Reverted {count} unsaved config change(s)",
                reverse=True,
            )
            self._log_activity(
                f"Reverted {count} unsaved config change(s).",
                details=details,
            )
        self._clear_recovery_state()

    def _selected_tab_name(self):
        selected = self.tabs.select()
        for name, info in self.tab_infos.items():
            if str(info["outer"]) == str(selected):
                return name
        return ""

    def reset_current_tab(self):
        tab_name = self._selected_tab_name()
        if not self._loaded_snapshot:
            self.status.set("Load the config files first.")
            return
        if tab_name in {"Home", "Favorites", "Backups & Health", "Info & Profile", "Events"}:
            self.status.set(f"{tab_name} has no editable config section to reset.")
            return

        before_rows, _before_error = self._collect_change_rows()

        snapshot = self._loaded_snapshot
        records = [r for r in self.search_records if r.get("tab") == tab_name and r.get("key")]
        keys = {r["key"] for r in records}
        old_suppress = self._suppress_dirty
        self._suppress_dirty = True
        try:
            if "HUD.Mode" in keys:
                style = snapshot.get("hud_style")
                if style in HUD_STYLES:
                    self.hud_style.set(style)

            for raw_key in keys:
                key = raw_key
                if key.startswith("GameUserSettings:"):
                    key = key.split(":", 1)[1]
                    if "/" in key:
                        continue
                    value = snapshot.get("game_user_settings_vars", {}).get(key, None)
                    var = self.gus_vars.get(key)
                    if var is not None and value is not None:
                        self._set_tk_var_from_preset(var, value)
                    continue

                if key == "Chat.RegionFilters":
                    for region, value in snapshot.get("region_filters", {}).items():
                        if region in self.region_vars:
                            self.region_vars[region].set(bool(value))
                    continue

                if key in snapshot.get("colors", {}):
                    row = self.color_rows.get(key)
                    if row is not None:
                        value = snapshot["colors"][key]
                        if value is None:
                            row.load_as_game_default()
                        else:
                            row.load(value)
                    continue

                if key in snapshot.get("volumes_percent", {}):
                    self._set_volume_value(key, snapshot["volumes_percent"][key])
                    continue

                if key in snapshot.get("game_vars", {}):
                    var = self.vars.get(key)
                    if var is not None:
                        self._set_tk_var_from_preset(var, snapshot["game_vars"][key])

            if tab_name == "Display / Resolution":
                self.display_mode.set(snapshot.get("display_mode", self.display_mode.get()))
                self.resolution_preset.set(snapshot.get("resolution_preset", self.resolution_preset.get()))
        finally:
            self._suppress_dirty = old_suppress

        self._refresh_dirty_from_snapshot()
        self._update_hud_preview()
        self.update_dashboard()
        self.status.set(f'Reset "{tab_name}" to the last loaded/saved values.')

        after_rows, _after_error = self._collect_change_rows()
        after_ids = {(row[0], row[1]) for row in after_rows}
        reverted_rows = [
            row for row in before_rows
            if (row[0], row[1]) not in after_ids
        ]
        if reverted_rows:
            count = len(reverted_rows)
            details = self._format_change_details(
                reverted_rows,
                f'Reset "{tab_name}" - reverted {count} unsaved config change(s)',
                reverse=True,
            )
            self._log_activity(
                f'Reset "{tab_name}" - reverted {count} unsaved config change(s).',
                details=details,
            )
        if self.is_dirty:
            self._schedule_recovery_write()
        else:
            self._clear_recovery_state()

    def _changed_editor_keys(self):
        """Return only config keys that differ from the last loaded/saved editor state."""
        if not self._loaded_snapshot:
            return set(), set()
        current = self._capture_editor_snapshot()
        base = self._loaded_snapshot
        game_keys = set()
        gus_keys = set()

        if current.get("hud_style") != base.get("hud_style"):
            game_keys.add("HUD.Mode")

        for section in ["game_vars", "colors", "volumes_percent"]:
            cur = current.get(section, {})
            old = base.get(section, {})
            for key in set(cur) | set(old):
                if cur.get(key) != old.get(key):
                    game_keys.add(key)

        if current.get("region_filters", {}) != base.get("region_filters", {}):
            game_keys.add("Chat.RegionFilters")

        cur_gus = current.get("game_user_settings_vars", {})
        old_gus = base.get("game_user_settings_vars", {})
        for key in set(cur_gus) | set(old_gus):
            if cur_gus.get(key) != old_gus.get(key):
                gus_keys.add(key)

        if current.get("display_mode") != base.get("display_mode"):
            gus_keys.add("FullscreenMode")

        return game_keys, gus_keys

    def _collect_change_rows(self):
        rows = []
        old_suppress = self._suppress_dirty
        self._suppress_dirty = True
        try:
            game_changes = self.collect_changes() if self.loaded_path else {}
            gus_changes = self.collect_user_settings_changes() if self.loaded_user_settings_path else {}
        except ValueError as e:
            self._suppress_dirty = old_suppress
            return [], str(e)
        finally:
            self._suppress_dirty = old_suppress

        changed_game_keys, changed_gus_keys = self._changed_editor_keys()

        for key, new_value in game_changes.items():
            if key not in changed_game_keys:
                continue
            old_present = key in self.values
            old_value = self.values.get(key)
            if new_value is None:
                if not old_present:
                    continue
                shown_new = "<Game default / override removed>"
            else:
                shown_new = str(new_value)
                if old_present and old_value == shown_new:
                    continue
                if not old_present:
                    continue
            rows.append(("Game.ini", key, old_value if old_present else "<missing>", shown_new))

        for key, new_value in gus_changes.items():
            if key not in changed_gus_keys:
                continue
            if key not in self.user_settings_values:
                continue
            old_value = self.user_settings_values.get(key)
            if str(old_value) == str(new_value):
                continue
            rows.append(("GameUserSettings.ini", key, old_value, new_value))
        return rows, None

    def show_changes_preview(self):
        self.show_config_diff_viewer()

    def show_config_diff_viewer(self):
        rows, error = self._collect_change_rows()
        if error:
            messagebox.showerror(APP_NAME, error)
            return
        if not rows:
            self.is_dirty = False
            self._update_window_title()
            messagebox.showinfo(APP_NAME, "No config changes are currently pending.")
            return

        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} - Config Diff Viewer")
        win.geometry("1150x670")
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(2, weight=1)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=f"Pending config changes: {len(rows)}",
            style="HeroSub.TLabel",
        ).grid(row=0, column=0, sticky="w")

        source_filter = tk.StringVar(value="All files")
        filter_bar = ttk.Frame(frame)
        filter_bar.grid(row=1, column=0, sticky="ew", pady=(6, 8))
        ttk.Label(filter_bar, text="Show").pack(side="left")
        filter_combo = ttk.Combobox(
            filter_bar,
            textvariable=source_filter,
            state="readonly",
            width=26,
            values=["All files", "Game.ini", "GameUserSettings.ini"],
        )
        filter_combo.pack(side="left", padx=(8, 0))

        tree = ttk.Treeview(
            frame,
            columns=("source", "key", "old", "new"),
            show="headings",
        )
        tree.heading("source", text="File")
        tree.heading("key", text="Key")
        tree.heading("old", text="Current value")
        tree.heading("new", text="New value")
        tree.column("source", width=150, anchor="w")
        tree.column("key", width=300, anchor="w")
        tree.column("old", width=310, anchor="w")
        tree.column("new", width=310, anchor="w")
        tree.grid(row=2, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.grid(row=2, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)

        def refill(*_args):
            for item in tree.get_children():
                tree.delete(item)
            wanted = source_filter.get()
            for source, key, old, new_value in rows:
                if wanted != "All files" and source != wanted:
                    continue
                tree.insert("", "end", values=(source, key, old, new_value))

        filter_combo.bind("<<ComboboxSelected>>", refill)
        refill()

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=2, sticky="e", pady=(10, 0))

        def export_diff():
            filename = filedialog.asksaveasfilename(
                parent=win,
                title="Export config diff",
                defaultextension=".txt",
                initialfile=f"AngelTune_v{APP_VERSION}_pending_diff.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if not filename:
                return
            lines = [
                f"AngelTune v{APP_VERSION} - Pending Config Diff",
                f"Changes: {len(rows)}",
                "",
            ]
            for source, key, old, new_value in rows:
                lines.extend(
                    [
                        f"[{source}] {key}",
                        f"  {old} -> {new_value}",
                        "",
                    ]
                )
            Path(filename).write_text("\n".join(lines), encoding="utf-8")
            self._log_activity("Pending config diff exported.")

        ttk.Button(buttons, text="Export diff...", command=export_diff).pack(side="left")
        ttk.Button(buttons, text="Close", command=win.destroy).pack(
            side="left", padx=(8, 0)
        )

        self._log_activity(f"Config Diff Viewer opened ({len(rows)} pending changes).")

    def _show_text_window(self, title, text, width=90, height=26):
        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} - {title}")
        win.transient(self)
        win.geometry("900x620")
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        box = tk.Text(frame, wrap="word", width=width, height=height)
        box.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=box.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        box.configure(yscrollcommand=scroll.set)
        box.insert("1.0", text)
        box.configure(state="disabled")
        ttk.Button(frame, text="Close", command=win.destroy).grid(
            row=1, column=0, columnspan=2, pady=(10, 0)
        )
        self._apply_tk_widget_theme(
            win,
            self._current_theme_palette(),
            self.ui_theme != "default",
        )

    # ------------------------------------------------------ health / about --
    def run_config_health_check(self):
        issues = []
        checked = []

        def duplicate_keys(text, label):
            seen = {}
            for line_no, raw in enumerate(text.replace("\r\n", "\n").split("\n"), start=1):
                stripped = raw.strip()
                if not stripped or stripped.startswith(("#", ";", "[")) or "=" not in raw:
                    continue
                key = raw.split("=", 1)[0].strip()
                seen.setdefault(key, []).append(line_no)
            for key, lines in seen.items():
                if len(lines) > 1:
                    issues.append(f"{label}: duplicate key {key} on lines {', '.join(map(str, lines))}")

        if self.loaded_path:
            checked.append("Game.ini")
            duplicate_keys(self.original_text, "Game.ini")
            for key in self.color_rows:
                raw = self.values.get(key)
                if raw is not None and not RGBA_RE.fullmatch(raw.strip()):
                    issues.append(f"Game.ini: {key} is not a valid RGBA value")
            for key in self.volume_vars:
                raw = self.values.get(key)
                if raw is None:
                    continue
                try:
                    n = float(raw)
                    if not 0.0 <= n <= 1.0:
                        issues.append(f"Game.ini: {key} is outside 0.0 - 1.0 ({raw})")
                except Exception:
                    issues.append(f"Game.ini: {key} is not numeric ({raw})")
            for key, var in self.vars.items():
                raw = self.values.get(key)
                if raw is None:
                    continue
                if isinstance(var, tk.BooleanVar) and raw.lower() not in {"true", "false"}:
                    issues.append(f"Game.ini: {key} should be True or False ({raw})")
                if key in FLOAT_KEYS:
                    try:
                        float(raw)
                    except Exception:
                        issues.append(f"Game.ini: {key} is not numeric ({raw})")
                if key in INT_KEYS:
                    try:
                        int(float(raw))
                    except Exception:
                        issues.append(f"Game.ini: {key} is not a whole-number setting ({raw})")

        if self.loaded_user_settings_path:
            checked.append("GameUserSettings.ini")
            duplicate_keys(self.user_settings_original_text, "GameUserSettings.ini")
            for key, var in self.gus_vars.items():
                raw = self.user_settings_values.get(key)
                if raw is None:
                    continue
                if isinstance(var, tk.BooleanVar) and raw.lower() not in {"true", "false"}:
                    issues.append(f"GameUserSettings.ini: {key} should be True or False ({raw})")
            for key in ["ResolutionSizeX", "ResolutionSizeY"]:
                raw = self.user_settings_values.get(key)
                if raw is not None:
                    try:
                        if int(float(raw)) <= 0:
                            issues.append(f"GameUserSettings.ini: {key} must be positive ({raw})")
                    except Exception:
                        issues.append(f"GameUserSettings.ini: {key} is not numeric ({raw})")

        if not checked:
            messagebox.showinfo(APP_NAME, "Load the config files before running the health check.")
            return

        if issues:
            summary = f"{len(issues)} potential issue(s) found."
            body = summary + "\n\n" + "\n".join(f"- {x}" for x in issues)
        else:
            summary = "No obvious config problems found."
            body = (
                summary
                + "\n\nChecked for duplicate keys, invalid known RGBA values, "
                  "invalid booleans, volume ranges, and basic numeric formatting.\n\n"
                  "This is a consistency check, not a guarantee that every Tower Unite setting is valid."
            )
        self.health_summary_var.set(summary)
        self.dashboard_health.set("Health: " + summary)
        short_health = summary
        if len(short_health) > 42:
            short_health = short_health[:39] + "..."
        self.home_health_value.set(short_health)
        self._log_activity("Config Health Check: " + summary)
        self._gremlin_say(
            "No obvious issues found. Suspiciously healthy. :3"
            if not issues
            else f"Health Check found {len(issues)} thing(s) to inspect."
        )
        self._show_text_window("Config Health Check", body)

    def show_about(self):
        if self.personality_enabled.get():
            text = (
                f"AngelTune v{APP_VERSION} ♡\n\n"
                "The original AngelTune - made by Angel.\n"
                "Cute on the outside, suspiciously organized on the inside. :3\n\n"
                "AngelTune is my unofficial little Tower Unite config gremlin - built "
                "to make tweaking Game.ini and GameUserSettings.ini easier, prettier, "
                "and a lot less annoying.\n\n"
                "It focuses on readable, reversible changes to known config values. "
                "No injection, no executable patching, no game-package modifications - "
                "just configs, backups, and a tiny bit of pink chaos. ♡\n\n"
                "Stuff packed inside:\n"
                "- presets and Share Packs\n"
                "- automatic + manual backups\n"
                "- Text Hat tools and randomizer\n"
                "- colors, sound helpers, and quick actions\n"
                "- favorites and improved search\n"
                "- seasonal event browser + quest completion tracking\n"
                "- config diff viewer + backup compare\n"
                "- pinned quick actions + profile presets\n"
                "- diagnostics + GitHub issue helper\n"
                "- version history + recent activity\n"
                "- undo and config health checks\n\n"
                "Made with love, pink pixels, and probably too many little buttons.\n"
                "If something looks extra cute, that was absolutely intentional. ♡\n\n"
                "Want to say hi or stalk the original little menace behind this thing?\n"
                "Steam custom URL: AngelNeedsSupervision\n"
                "Come say hi if you want - I do not bite... probably. ♡\n\n"
                f"Theme: {THEME_LABELS.get(self.ui_theme, 'Angel')}\n"
                "Creator: Angel\n"
                "Status: officially unofficial\n"
                "Original: yep, this is the one ♡\n\n"
                "AngelTune is not affiliated with PixelTail Games, Valve, or Steam."
            )
        else:
            text = (
                f"AngelTune v{APP_VERSION}\n\n"
                "The original AngelTune - made by Angel.\n\n"
                "AngelTune is an unofficial Tower Unite configuration editor designed "
                "to make supported Game.ini and GameUserSettings.ini settings easier "
                "to view, change, back up, and restore.\n\n"
                "It focuses on readable, reversible changes to known config values. "
                "It does not inject code, patch executables, modify game packages, or "
                "edit game memory.\n\n"
                "Included tools:\n"
                "- presets and Share Packs\n"
                "- automatic and manual backups\n"
                "- Text Hat tools and randomizer\n"
                "- colors, sound helpers, and quick actions\n"
                "- favorites and improved search\n"
                "- seasonal event browser and quest completion tracking\n"
                "- config diff viewer and backup compare\n"
                "- pinned quick actions and profile presets\n"
                "- diagnostics and GitHub issue helper\n"
                "- version history and recent activity\n"
                "- undo and config health checks\n\n"
                "Steam custom URL: AngelNeedsSupervision\n\n"
                f"Theme: {THEME_LABELS.get(self.ui_theme, 'Angel')}\n"
                "Creator: Angel\n"
                "Status: unofficial community tool\n\n"
                "AngelTune is not affiliated with PixelTail Games, Valve, or Steam."
            )

        self._show_text_window("About AngelTune ♡", text, width=82, height=27)

    def _build_display_tab(self):
        tab = self.create_scrollable_tab("Display")

        res = self.section(tab, "Resolution", 0)
        ttk.Label(res, text="Preset").grid(row=0, column=0, sticky="w", pady=4)
        preset = ttk.Combobox(
            res,
            textvariable=self.resolution_preset,
            values=COMMON_RESOLUTIONS,
            state="normal",
            width=24,
        )
        preset.grid(row=0, column=1, sticky="w", pady=4)
        preset.bind("<<ComboboxSelected>>", self._apply_resolution_preset)
        preset.bind("<Return>", self._apply_resolution_preset)
        ttk.Button(res, text="Apply preset", command=self._apply_resolution_preset).grid(
            row=0, column=2, padx=(8, 0)
        )
        self.register_search("Resolution preset", "GameUserSettings:ResolutionSizeX/Y", preset)

        self.gus_spin_control(res, 1, "Resolution width", "ResolutionSizeX", 640, 7680, 1)
        self.gus_spin_control(res, 2, "Resolution height", "ResolutionSizeY", 480, 4320, 1)
        self.gus_spin_control(res, 3, "Monitor index", "MonitorIndex", 0, 15, 1)

        ttk.Label(res, text="Display mode").grid(row=4, column=0, sticky="w", pady=4)
        mode_combo = ttk.Combobox(
            res,
            textvariable=self.display_mode,
            values=list(DISPLAY_MODE_LABELS),
            state="readonly",
            width=24,
        )
        mode_combo.grid(row=4, column=1, sticky="w", pady=4)
        self.register_search("Display mode", "GameUserSettings:FullscreenMode", mode_combo)

        display = self.section(tab, "Display options", 1)
        self.gus_bool_control(display, 0, "VSync", "bUseVSync")
        self.gus_bool_control(display, 1, "Dynamic resolution", "bUseDynamicResolution")
        self.gus_bool_control(display, 2, "HDR output", "bUseHDRDisplayOutput")
        self.gus_spin_control(display, 3, "HDR output nits", "HDRDisplayOutputNits", 100, 4000, 50)

        quality = self.section(tab, "Scalability", 2)
        self.gus_spin_control(quality, 0, "Resolution quality (%)", "sg.ResolutionQuality", 25, 200, 1)
        self.gus_spin_control(quality, 1, "View distance quality", "sg.ViewDistanceQuality", 0, 4, 1)
        self.gus_spin_control(quality, 2, "Anti-aliasing quality", "sg.AntiAliasingQuality", 0, 4, 1)
        self.gus_spin_control(quality, 3, "Shadow quality", "sg.ShadowQuality", 0, 4, 1)
        self.gus_spin_control(quality, 4, "Post-process quality", "sg.PostProcessQuality", 0, 4, 1)
        self.gus_spin_control(quality, 5, "Texture quality", "sg.TextureQuality", 0, 4, 1)
        self.gus_spin_control(quality, 6, "Effects quality", "sg.EffectsQuality", 0, 4, 1)
        self.gus_spin_control(quality, 7, "Foliage quality", "sg.FoliageQuality", 0, 4, 1)

        info = self.section(tab, "Current saved confirmation values (read-only)", 3)
        self.gus_info_labels = {}
        for i, key in enumerate([
            "LastUserConfirmedResolutionSizeX",
            "LastUserConfirmedResolutionSizeY",
            "LastConfirmedFullscreenMode",
            "PreferredFullscreenMode",
            "DesiredScreenWidth",
            "DesiredScreenHeight",
        ]):
            ttk.Label(info, text=key).grid(row=i, column=0, sticky="w", padx=(0, 10), pady=3)
            var = tk.StringVar(value="-")
            self.gus_info_labels[key] = var
            ent = ttk.Entry(info, textvariable=var, state="readonly")
            ent.grid(row=i, column=1, sticky="ew", pady=3)
            self.register_search(key, f"GameUserSettings:{key}", ent)
        info.columnconfigure(1, weight=1)

    # --------------------------------------------------------------- tabs --
    def _select_tab_by_name(self, name):
        info = self.tab_infos.get(name)
        if not info:
            return
        try:
            self.tabs.select(info["outer"])
            info["canvas"].yview_moveto(0)
        except Exception:
            pass

    def _build_home_tab(self):
        tab = self.create_scrollable_tab("Home")

        hero = ttk.Frame(tab, padding=(20, 18), style="HomeHero.TFrame")
        hero.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        hero.columnconfigure(1, weight=1)

        try:
            icon_path = resource_path("assets", "angeltune_icon.png")
            if icon_path.exists():
                self.home_logo_image = tk.PhotoImage(file=str(icon_path)).subsample(3, 3)
                ttk.Label(
                    hero,
                    image=self.home_logo_image,
                    style="HomeHero.TLabel",
                ).grid(row=0, column=0, rowspan=4, padx=(0, 16), sticky="w")
        except Exception:
            pass

        ttk.Label(
            hero,
            text=f"AngelTune v{APP_VERSION} ♡",
            style="HomeHeroTitle.TLabel",
        ).grid(row=0, column=1, sticky="sw")

        ttk.Label(
            hero,
            textvariable=self.home_personality_tagline,
            style="HomeHeroSub.TLabel",
        ).grid(row=1, column=1, sticky="nw", pady=(2, 0))

        ttk.Label(
            hero,
            textvariable=self.home_personality_subtagline,
            style="HomeTiny.TLabel",
        ).grid(row=2, column=1, sticky="nw", pady=(6, 0))

        ttk.Label(
            hero,
            textvariable=self.gremlin_status,
            style="HomeTiny.TLabel",
            wraplength=650,
            justify="left",
        ).grid(row=3, column=1, sticky="nw", pady=(7, 0))

        hero_status = ttk.Frame(hero, style="HomeHero.TFrame")
        hero_status.grid(row=0, column=2, rowspan=4, sticky="e", padx=(18, 0))
        ttk.Label(
            hero_status,
            text="EDITOR STATUS",
            style="HomeHeroMeta.TLabel",
        ).pack(anchor="e")
        self.home_dirty_status_label = ttk.Label(
            hero_status,
            textvariable=self.dirty_status,
            style="HomeStatus.TLabel",
            cursor="hand2",
        )
        self.home_dirty_status_label.pack(anchor="e", pady=(4, 0))
        self.home_dirty_status_label.bind(
            "<Button-1>", lambda _e: self.show_config_diff_viewer()
        )
        self.add_tooltip(
            self.home_dirty_status_label,
            "Click to open the Unsaved Changes overview.",
        )

        overview = self.section(tab, "At a glance", 1)
        for col in range(3):
            overview.columnconfigure(col, weight=1)

        cards = [
            ("CONFIGS", self.home_configs_value, "Current Tower Unite files"),
            ("HUD", self.home_hud_value, "Selected HUD style"),
            ("DISPLAY", self.home_resolution_value, "Saved resolution"),
            ("TEXT HAT", self.home_text_hat_value, "Current saved text"),
            ("BACKUPS", self.home_backup_value, "Latest safety copy"),
            ("HEALTH", self.home_health_value, "Last config check"),
        ]

        for i, (title, value_var, hint) in enumerate(cards):
            card = ttk.Frame(overview, padding=(12, 11), style="HomeCard.TFrame")
            card.grid(
                row=i // 3,
                column=i % 3,
                sticky="nsew",
                padx=(0 if i % 3 == 0 else 7, 0),
                pady=(0 if i < 3 else 7, 0),
            )
            card.columnconfigure(0, weight=1)
            ttk.Label(card, text=title, style="HomeCardTitle.TLabel").grid(
                row=0, column=0, sticky="w"
            )
            ttk.Label(
                card,
                textvariable=value_var,
                style="HomeCardValue.TLabel",
                wraplength=270,
                justify="left",
            ).grid(row=1, column=0, sticky="w", pady=(5, 2))
            ttk.Label(card, text=hint, style="HomeCardHint.TLabel").grid(
                row=2, column=0, sticky="w"
            )

        pinned = self.section(tab, "Pinned quick actions", 2)
        pinned.columnconfigure(0, weight=1)
        self.pinned_actions_frame = ttk.Frame(pinned)
        self.pinned_actions_frame.grid(row=0, column=0, sticky="ew")
        customize_pins_button = ttk.Button(
            pinned,
            text="Customize pins...",
            command=self.customize_pinned_actions,
        )
        customize_pins_button.grid(row=0, column=1, sticky="e", padx=(10, 0))
        self.add_tooltip(
            customize_pins_button,
            "Choose up to six actions to keep in the Pinned quick actions row.",
        )

        quick = self.section(tab, "Quick actions", 3)
        for col in range(3):
            quick.columnconfigure(col, weight=1)

        groups = [
            (
                "CONFIG",
                [
                    ("Save changes", self.save_changes, "Accent.TButton"),
                    ("Reload from disk", self.load_files, "TButton"),
                    ("Config diff viewer", self.show_config_diff_viewer, "TButton"),
                ],
            ),
            (
                "SAFETY & RECOVERY",
                [
                    ("Create backup", self.create_manual_backup, "TButton"),
                    ("Undo since load", self.undo_since_load, "TButton"),
                    ("Reset current tab", self.reset_current_tab, "TButton"),
                    ("Config health check", self.run_config_health_check, "TButton"),
                ],
            ),
            (
                "TOOLS",
                [
                    ("Export diagnostics", self.export_diagnostics, "TButton"),
                    ("Report a bug", self.report_bug, "TButton"),
                    ("About AngelTune", self.show_about, "TButton"),
                ],
            ),
        ]

        for col, (heading, actions) in enumerate(groups):
            group = ttk.Frame(quick, padding=(10, 8), style="HomeAction.TFrame")
            group.grid(
                row=0,
                column=col,
                sticky="nsew",
                padx=(0 if col == 0 else 7, 0),
            )
            group.columnconfigure(0, weight=1)
            ttk.Label(
                group,
                text=heading,
                style="HomeCardTitle.TLabel",
            ).grid(row=0, column=0, sticky="w", pady=(0, 7))

            for row, (label, command, style_name) in enumerate(actions, start=1):
                action_button = ttk.Button(
                    group,
                    text=label,
                    command=command,
                    style=style_name,
                )
                action_button.grid(row=row, column=0, sticky="ew", pady=(0, 6))
                self.add_tooltip(
                    action_button,
                    HOME_ACTION_TOOLTIPS.get(label, ""),
                )

        shortcuts = self.section(tab, "Jump to", 4)
        for col in range(4):
            shortcuts.columnconfigure(col, weight=1)

        jump_actions = [
            ("HUD & colors", lambda: self._select_tab_by_name("HUD")),
            ("Text Hats & items", lambda: self._select_tab_by_name("Items")),
            ("Events", lambda: self._select_tab_by_name("Events")),
            ("Backups", lambda: self._select_tab_by_name("Backups")),
        ]
        for col, (label, command) in enumerate(jump_actions):
            ttk.Button(shortcuts, text=label, command=command).grid(
                row=0,
                column=col,
                sticky="ew",
                padx=(0 if col == 0 else 7, 0),
            )

        self.event_overview = tk.StringVar(value="Load Game.ini to see seasonal progress.")
        ttk.Label(shortcuts, textvariable=self.event_overview, style="Muted.TLabel",
                  wraplength=900).grid(row=1, column=0, columnspan=4, sticky="w", pady=(6, 0))

        profiles = self.section(tab, "Profile presets", 5)
        profiles.columnconfigure(1, weight=1)
        ttk.Label(profiles, text="Profile").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.profile_preset_combo = ttk.Combobox(
            profiles,
            textvariable=self.profile_preset_var,
            state="readonly",
        )
        self.profile_preset_combo.grid(row=0, column=1, sticky="ew")
        self.profile_preset_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._refresh_profile_preset_description(),
        )
        self.add_tooltip(
            self.profile_preset_combo,
            "Choose a built-in or custom profile. Applying a profile changes the "
            "editor first; use Save changes to write it to the config files.",
        )
        apply_profile_button = ttk.Button(
            profiles,
            text="Apply",
            command=self.apply_profile_preset,
        )
        apply_profile_button.grid(row=0, column=2, padx=(8, 0))
        self.add_tooltip(
            apply_profile_button,
            "Loads the selected profile into the editor. It is not written to disk "
            "until you click Save changes.",
        )
        ttk.Button(
            profiles,
            text="Save current...",
            command=self.save_current_as_profile,
        ).grid(row=0, column=3, padx=(8, 0))
        ttk.Button(
            profiles,
            text="Delete custom",
            command=self.delete_custom_profile,
        ).grid(row=0, column=4, padx=(8, 0))
        ttk.Label(
            profiles,
            textvariable=self.profile_preset_description,
            style="Muted.TLabel",
            wraplength=900,
            justify="left",
        ).grid(row=1, column=0, columnspan=5, sticky="w", pady=(6, 0))

        activity = self.section(tab, "Recent changes / activity", 6)
        activity.columnconfigure(0, weight=1)
        self.activity_list = tk.Listbox(
            activity,
            height=6,
            exportselection=False,
        )
        self.activity_list.grid(row=0, column=0, sticky="ew")
        self.activity_list.bind(
            "<Double-Button-1>",
            self._open_selected_activity,
        )
        self.add_tooltip(
            self.activity_list,
            "Recent Activity records meaningful AngelTune actions. Double-click a "
            "saved-config entry to view its changed values, or a diagnostic export "
            "to reveal that file in Explorer.",
        )

        activity_hint = ttk.Label(
            activity,
            text=(
                "Activity is grouped by session. Double-click saved config changes for details. "
                "Double-click a diagnostic export/download to reveal it in Explorer."
            ),
            style="Muted.TLabel",
            wraplength=720,
            justify="left",
        )
        activity_hint.grid(row=1, column=0, sticky="w", pady=(6, 0))

        activity_buttons = ttk.Frame(activity)
        activity_buttons.grid(row=0, column=1, rowspan=2, sticky="ns", padx=(8, 0))
        ttk.Button(
            activity_buttons,
            text="Clear",
            command=self.clear_recent_activity,
        ).pack(fill="x")
        gremlin_toggle = ttk.Checkbutton(
            activity_buttons,
            text="Gremlin messages",
            variable=self.personality_enabled,
            command=self._toggle_personality,
        )
        gremlin_toggle.pack(anchor="w", pady=(8, 0))
        self.add_tooltip(
            gremlin_toggle,
            "Controls AngelTune's playful personality messages and helper text. "
            "Turning it off switches those texts to neutral wording without "
            "disabling features or Recent Activity logging.",
        )

        startup_warning_toggle = ttk.Checkbutton(
            activity_buttons,
            text="Show startup warning",
            variable=self.show_startup_warning,
            command=self._toggle_startup_warning,
        )
        startup_warning_toggle.pack(anchor="w", pady=(5, 0))
        self.add_tooltip(
            startup_warning_toggle,
            "Controls the warning dialog shown when AngelTune starts. "
            "It does not disable the first-run welcome, What's New, or other features.",
        )

        updates = self.section(tab, "AngelTune updates", 7)
        updates.columnconfigure(0, weight=1)

        update_left = ttk.Frame(updates)
        update_left.grid(row=0, column=0, sticky="ew")
        update_left.columnconfigure(0, weight=1)

        ttk.Label(
            update_left,
            textvariable=self.update_status,
            style="HomeCardValue.TLabel",
            wraplength=650,
            justify="left",
        ).grid(row=0, column=0, sticky="w")

        update_startup_toggle = ttk.Checkbutton(
            update_left,
            text="Check GitHub for updates when AngelTune starts",
            variable=self.check_updates_on_startup,
            command=self._update_startup_check_setting,
        )
        update_startup_toggle.grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.add_tooltip(
            update_startup_toggle,
            "When enabled, AngelTune contacts GitHub once after startup to compare "
            "the latest release version. It does not keep polling in the background.",
        )

        update_buttons = ttk.Frame(updates)
        update_buttons.grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 0))

        check_now_button = ttk.Button(
            update_buttons,
            text="Check now",
            command=lambda: self.check_for_updates(silent=False),
        )
        check_now_button.pack(side="left")
        self.add_tooltip(
            check_now_button,
            "Performs one manual GitHub release check right now.",
        )

        latest_release_button = ttk.Button(
            update_buttons,
            text="Latest release",
            command=self.open_latest_release,
        )
        latest_release_button.pack(side="left", padx=(7, 0))
        self.add_tooltip(
            latest_release_button,
            "Opens the latest AngelTune GitHub release page in your browser.",
        )

        release_notes_button = ttk.Button(
            update_buttons,
            text="Release notes",
            command=self.show_latest_release_notes,
        )
        release_notes_button.pack(side="left", padx=(7, 0))
        self.add_tooltip(
            release_notes_button,
            "Shows the release notes returned by GitHub after an update check.",
        )

        download_update_button = ttk.Button(
            update_buttons,
            text="Download ZIP",
            command=self.download_latest_release_zip,
        )
        download_update_button.pack(side="left", padx=(7, 0))
        self.add_tooltip(
            download_update_button,
            "Downloads the ZIP asset from the latest GitHub release after Check now has loaded its asset list.",
        )

        version_history_button = ttk.Button(
            update_buttons,
            text="Version history",
            command=self.show_version_history,
        )
        version_history_button.pack(side="left", padx=(7, 0))
        self.add_tooltip(
            version_history_button,
            "Shows AngelTune's built-in release history and notable changes.",
        )

        ttk.Label(
            updates,
            text=(
                "The startup check contacts GitHub once only when you opt in. "
                "It does not keep polling in the background."
            ),
            style="Muted.TLabel",
            wraplength=900,
            justify="left",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(7, 0))

        appearance = self.section(tab, "Interface & app behavior", 8)
        appearance.columnconfigure(5, weight=1)

        compact_toggle = ttk.Checkbutton(
            appearance,
            text="Compact mode",
            variable=self.compact_mode,
            command=self._toggle_compact_mode,
        )
        compact_toggle.grid(row=0, column=0, sticky="w")
        self.add_tooltip(
            compact_toggle,
            "Reduces common button/tab spacing so more controls fit on screen.",
        )

        ttk.Label(appearance, text="UI scale").grid(row=0, column=1, sticky="e", padx=(14, 5))
        ui_scale_combo = ttk.Combobox(
            appearance,
            textvariable=self.ui_scale_var,
            values=["90%", "100%", "110%", "125%", "150%"],
            state="readonly",
            width=8,
        )
        ui_scale_combo.grid(row=0, column=2, sticky="w")
        ui_scale_combo.bind("<<ComboboxSelected>>", lambda _e: self._apply_ui_scale_setting())
        self.add_tooltip(
            ui_scale_combo,
            "Resizes AngelTune text, controls, tabs, spacing, and lists immediately. The selected scale is also saved for the next launch.",
        )

        portable_toggle = ttk.Checkbutton(
            appearance,
            text="Portable mode",
            variable=self.portable_mode_var,
            command=self._toggle_portable_mode,
        )
        portable_toggle.grid(row=0, column=3, sticky="w", padx=(14, 0))
        self.add_tooltip(
            portable_toggle,
            "Uses portable.flag beside AngelTune so app settings/recovery live in AngelTune_Data next to the EXE after restart.",
        )

        ttk.Button(
            appearance,
            text="Unsaved changes...",
            command=self.show_config_diff_viewer,
        ).grid(row=0, column=4, sticky="w", padx=(14, 0))

        ttk.Label(
            appearance,
            textvariable=self.external_watch_status,
            style="Muted.TLabel",
            wraplength=900,
            justify="left",
        ).grid(row=1, column=0, columnspan=6, sticky="w", pady=(7, 0))

        ttk.Label(
            appearance,
            text="Shortcuts: Ctrl+S Save  |  Ctrl+R Reload  |  Ctrl+F Find  |  Ctrl+B Backup  |  Ctrl+P Preview  |  Ctrl+Z Undo outside text fields",
            style="Muted.TLabel",
            wraplength=980,
            justify="left",
        ).grid(row=2, column=0, columnspan=6, sticky="w", pady=(5, 0))

        changelog = self.section(tab, f"What's new in v{APP_VERSION}", 9)
        changelog.columnconfigure(0, weight=1)
        latest_items = VERSION_HISTORY[0][1] if VERSION_HISTORY else []
        ttk.Label(
            changelog,
            text="\n".join(f"• {item}" for item in latest_items[:4]),
            wraplength=900,
            justify="left",
        ).grid(row=0, column=0, sticky="w")
        ttk.Button(
            changelog,
            text="Full version history",
            command=self.show_version_history,
        ).grid(row=0, column=1, sticky="e", padx=(12, 0))

        safety = ttk.Frame(tab, padding=(14, 12), style="HomeFooter.TFrame")
        safety.grid(row=10, column=0, sticky="ew", padx=10, pady=(10, 12))
        safety.columnconfigure(0, weight=1)

        ttk.Label(
            safety,
            text="♡ Safe scope",
            style="HomeFooterTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            safety,
            textvariable=self.home_safe_scope_text,
            style="HomeFooterText.TLabel",
            wraplength=980,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        ttk.Label(
            safety,
            text="Made by Angel ♡  Steam: AngelNeedsSupervision",
            style="HomeFooterText.TLabel",
        ).grid(row=2, column=0, sticky="e", pady=(8, 0))

        self._refresh_personality_copy()
        self._refresh_pinned_actions()
        self._refresh_activity_list()
        self._refresh_profile_preset_choices()

    def _quick_action_catalog(self):
        return {
            "save": ("Save changes", self.save_changes),
            "reload": ("Reload from disk", self.load_files),
            "diff": ("Config diff viewer", self.show_config_diff_viewer),
            "backup": ("Create backup", self.create_manual_backup),
            "undo": ("Undo since load", self.undo_since_load),
            "reset_tab": ("Reset current tab", self.reset_current_tab),
            "health": ("Config health check", self.run_config_health_check),
            "random_text_hat": ("Randomize Text Hat", self.randomize_text_hat_now),
            "open_folder": ("Open config folder", self.open_folder),
            "diagnostics": ("Export diagnostics", self.export_diagnostics),
            "report_bug": ("Report a bug", self.report_bug),
            "about": ("About AngelTune", self.show_about),
        }

    def _refresh_pinned_actions(self):
        if not hasattr(self, "pinned_actions_frame"):
            return
        for child in self.pinned_actions_frame.winfo_children():
            child.destroy()

        catalog = self._quick_action_catalog()
        valid = [item for item in self.pinned_quick_actions if item in catalog]
        if not valid:
            valid = list(DEFAULT_PINNED_ACTIONS)
            self.pinned_quick_actions = valid

        visible = valid[:6]
        for col in range(len(visible)):
            self.pinned_actions_frame.columnconfigure(col, weight=1, uniform="pinned")

        for i, action_id in enumerate(visible):
            label, command = catalog[action_id]
            pinned_button = ttk.Button(
                self.pinned_actions_frame,
                text=label,
                command=command,
                style="Accent.TButton" if action_id == "save" else "TButton",
            )
            pinned_button.grid(
                row=0,
                column=i,
                sticky="ew",
                padx=(0 if i == 0 else 7, 0),
                pady=0,
            )
            self.add_tooltip(
                pinned_button,
                HOME_ACTION_TOOLTIPS.get(label, ""),
            )

    def customize_pinned_actions(self):
        catalog = self._quick_action_catalog()
        ids = list(catalog.keys())

        win = tk.Toplevel(self)
        win.title("AngelTune - Pinned Quick Actions")
        win.transient(self)
        win.geometry("520x500")
        frame = ttk.Frame(win, padding=14)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text="Choose up to 6 actions to pin on Home.",
            wraplength=470,
            justify="left",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        box = tk.Listbox(
            frame,
            selectmode="multiple",
            exportselection=False,
            height=14,
        )
        box.grid(row=1, column=0, sticky="nsew")
        for i, action_id in enumerate(ids):
            box.insert(tk.END, catalog[action_id][0])
            if action_id in self.pinned_quick_actions:
                box.selection_set(i)

        buttons = ttk.Frame(frame)
        buttons.grid(row=2, column=0, sticky="e", pady=(10, 0))

        def save_pins():
            selected = list(box.curselection())
            if len(selected) > 6:
                messagebox.showwarning(
                    APP_NAME,
                    "Choose at most 6 pinned actions.",
                    parent=win,
                )
                return
            self.pinned_quick_actions = [ids[i] for i in selected]
            if not self.pinned_quick_actions:
                self.pinned_quick_actions = list(DEFAULT_PINNED_ACTIONS)
            self._save_tool_settings()
            self._refresh_pinned_actions()
            self._log_activity("Pinned Quick Actions updated.")
            win.destroy()

        ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="left")
        ttk.Button(
            buttons,
            text="Save pins",
            command=save_pins,
            style="Accent.TButton",
        ).pack(side="left", padx=(8, 0))

    def _personality_text(self, playful, neutral):
        return playful if self.personality_enabled.get() else neutral

    def _refresh_personality_copy(self):
        enabled = self.personality_enabled.get()

        self.home_personality_tagline.set(
            "Your cute little Tower Unite config gremlin."
            if enabled
            else "Tower Unite configuration editor."
        )
        self.home_personality_subtagline.set(
            "Everything important, without digging through INI files by hand. :3"
            if enabled
            else "Edit supported settings without manually digging through INI files."
        )
        self.home_safe_scope_text.set(
            (
                "AngelTune edits known values in Game.ini and GameUserSettings.ini only. "
                "No injection, no executable patching, no game-package edits. "
                "Experimental options are labeled and backups help keep the config gremlin supervised."
            )
            if enabled
            else (
                "AngelTune edits known values in Game.ini and GameUserSettings.ini only. "
                "No injection, no executable patching, no game-package edits. "
                "Experimental options are labeled and automatic backups help protect your configuration."
            )
        )

        if not enabled:
            self.gremlin_status.set("Personality messages disabled.")

        self._refresh_activity_list()

    def _gremlin_say(self, message=None):
        if not self.personality_enabled.get():
            self.gremlin_status.set("Personality messages disabled.")
            return
        self.gremlin_status.set(message or random.choice(GREMLIN_MESSAGES))

    def _toggle_personality(self):
        self._save_tool_settings()
        if self.personality_enabled.get():
            self._gremlin_say(
                "Gremlin messages enabled. Poor decision. Excellent taste. ♡"
            )
        else:
            self.gremlin_status.set("Personality messages disabled.")

        self._refresh_personality_copy()
        self._log_activity(
            "Gremlin messages enabled."
            if self.personality_enabled.get()
            else "Gremlin messages disabled."
        )

    def _toggle_startup_warning(self):
        self._save_tool_settings()
        enabled = self.show_startup_warning.get()

        if self.personality_enabled.get():
            self._gremlin_say(
                "Startup warning enabled. Responsible gremlin behavior detected. ♡"
                if enabled
                else "Startup warning disabled. You know the rules now... probably. :3"
            )
        else:
            self.gremlin_status.set(
                "Startup warning enabled."
                if enabled
                else "Startup warning disabled."
            )

        self._log_activity(
            "Startup warning enabled."
            if enabled
            else "Startup warning disabled."
        )

    def _log_activity(self, message, details=None, file_path=None):
        item = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "message": str(message),
            "session": self.session_id,
        }
        if details:
            item["details"] = str(details)
        if file_path:
            item["file_path"] = str(file_path)

        self.recent_activity.insert(0, item)
        self.recent_activity = self.recent_activity[:25]

        data = dict(self.app_settings)
        data["recent_activity"] = list(self.recent_activity)
        self.app_settings = data
        save_app_settings(data)
        self._refresh_activity_list()

    def _format_change_details(self, rows, heading, reverse=False):
        lines = [str(heading), ""]
        for source, key, old_value, new_value in rows:
            before = new_value if reverse else old_value
            after = old_value if reverse else new_value
            lines.extend(
                [
                    str(source),
                    str(key),
                    f"  {before} -> {after}",
                    "",
                ]
            )
        return "\n".join(lines).rstrip()

    def _open_selected_activity(self, _event=None):
        if not hasattr(self, "activity_list"):
            return
        selection = self.activity_list.curselection()
        if not selection:
            return
        index = int(selection[0])
        visible = getattr(self, "_activity_visible_items", [])
        if index < 0 or index >= len(visible):
            return
        item = visible[index]
        if not isinstance(item, dict):
            return

        file_path = str(item.get("file_path", "")).strip()
        if file_path:
            self._reveal_file_in_explorer(file_path)
            return

        details = str(item.get("details", "")).strip()
        if details:
            self._show_text_window(
                "AngelTune - Activity details",
                details,
                width=94,
                height=28,
            )

    def _reveal_file_in_explorer(self, file_path):
        path = Path(file_path)
        target = path if path.exists() else path.parent

        if not target.exists():
            messagebox.showerror(
                APP_NAME,
                "The exported file and its parent folder no longer exist:\n"
                + str(path),
            )
            return

        try:
            if os.name == "nt":
                if path.exists() and path.is_file():
                    subprocess.Popen(
                        ["explorer.exe", "/select,", str(path)]
                    )
                else:
                    os.startfile(str(target))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(path if path.exists() else target)])
            else:
                subprocess.Popen(["xdg-open", str(target if target.is_dir() else target.parent)])
        except Exception as exc:
            messagebox.showerror(
                APP_NAME,
                f"Could not open the file location:\n{exc}",
            )

    def _refresh_activity_list(self):
        if not hasattr(self, "activity_list"):
            return
        self.activity_list.delete(0, tk.END)
        self._activity_visible_items = []
        if not self.recent_activity:
            self.activity_list.insert(
                tk.END,
                (
                    "No activity yet. Suspiciously peaceful. :3"
                    if self.personality_enabled.get()
                    else "No activity recorded yet."
                ),
            )
            self._activity_visible_items.append(None)
            return

        current_items = [
            item for item in self.recent_activity[:25]
            if item.get("session") == self.session_id
        ]
        previous_items = [
            item for item in self.recent_activity[:25]
            if item.get("session") != self.session_id
        ]

        def add_group(title, items):
            if not items:
                return
            self.activity_list.insert(tk.END, f"--- {title} ---")
            self._activity_visible_items.append(None)
            for item in items:
                message = str(item.get("message", ""))
                file_path = str(item.get("file_path", "")).strip()
                if file_path and file_path not in message:
                    message = f"{message} - {file_path}"
                self.activity_list.insert(
                    tk.END,
                    f'{item.get("time", "?")}  -  {message}',
                )
                self._activity_visible_items.append(item)

        add_group("This session", current_items[:12])
        add_group("Previous sessions", previous_items[:12])

    def clear_recent_activity(self):
        self.recent_activity = []
        data = dict(self.app_settings)
        data["recent_activity"] = []
        self.app_settings = data
        save_app_settings(data)
        self._refresh_activity_list()
        self._gremlin_say("Activity log cleared. Evidence? What evidence? :3")

    def _all_profile_presets(self):
        names = list(BUILTIN_PROFILE_PRESETS.keys())
        for name in sorted(self.custom_profile_presets, key=str.lower):
            if name not in names:
                names.append(name)
        return names

    def _refresh_profile_preset_choices(self):
        if not hasattr(self, "profile_preset_combo"):
            return
        values = self._all_profile_presets()
        self.profile_preset_combo["values"] = values
        if self.profile_preset_var.get() not in values and values:
            self.profile_preset_var.set(values[0])
        self._refresh_profile_preset_description()

    def _refresh_profile_preset_description(self):
        name = self.profile_preset_var.get().strip()
        if name in BUILTIN_PROFILE_PRESETS:
            desc = BUILTIN_PROFILE_PRESETS[name].get("description", "")
            self.profile_preset_description.set(
                f"Built-in profile - {desc}"
            )
        elif name in self.custom_profile_presets:
            self.profile_preset_description.set(
                "Custom profile - full editable AngelTune state saved by you."
            )
        else:
            self.profile_preset_description.set("Choose a profile preset.")

    def _apply_profile_data(self, data):
        style = data.get("hud_style")
        if style in HUD_STYLES:
            self.hud_style.set(style)
            self._update_hud_preview()

        for key, value in data.get("game_vars", {}).items():
            var = self.vars.get(key)
            if var is not None:
                self._set_tk_var_from_preset(var, value)

        for key, value in data.get("game_user_settings_vars", {}).items():
            var = self.gus_vars.get(key)
            if var is not None:
                self._set_tk_var_from_preset(var, value)

        for key, value in data.get("volumes_percent", {}).items():
            var = self.volume_vars.get(key)
            if var is not None:
                try:
                    pct = max(0.0, min(100.0, float(value)))
                    var.set(pct)
                    if key in self.volume_value_labels:
                        self.volume_value_labels[key].set(
                            f"{int(round(pct))}%"
                            if abs(pct - round(pct)) < 0.0001
                            else f"{pct:.1f}%"
                        )
                except Exception:
                    pass

        for key, value in data.get("region_filters", {}).items():
            var = self.region_vars.get(key)
            if var is not None:
                var.set(bool(value))

        for key, value in data.get("colors", {}).items():
            row = self.color_rows.get(key)
            if row is None:
                continue
            if value is None:
                row.load_as_game_default()
            elif isinstance(value, str):
                try:
                    row.load(value)
                except Exception:
                    pass

        for key, hex_value in data.get("colors_hex", {}).items():
            row = self.color_rows.get(key)
            if row is None:
                continue
            try:
                rgb = hex_to_rgb01(normalize_hex_color(hex_value))
                row.load(rgba_string(rgb, 1.0))
            except Exception:
                pass

        display_mode = data.get("display_mode")
        if display_mode:
            self.display_mode.set(str(display_mode))

        resolution_preset = data.get("resolution_preset")
        if resolution_preset:
            self.resolution_preset.set(str(resolution_preset))

        self._mark_dirty()
        self.update_dashboard()

    def apply_profile_preset(self):
        name = self.profile_preset_var.get().strip()
        if name in BUILTIN_PROFILE_PRESETS:
            data = BUILTIN_PROFILE_PRESETS[name]
        else:
            data = self.custom_profile_presets.get(name)

        if not isinstance(data, dict):
            messagebox.showinfo(APP_NAME, "Choose a profile preset first.")
            return

        before = self._capture_editor_snapshot()
        old_suppress = self._suppress_dirty
        self._suppress_dirty = True
        try:
            self._apply_profile_data(data)
            after = self._capture_editor_snapshot()
            self._restore_editor_snapshot(before)
        finally:
            self._suppress_dirty = old_suppress

        rows = self._snapshot_change_rows_between(before, after)
        if not self._confirm_preset_preview(name, rows):
            self.status.set(f'Profile "{name}" preview cancelled.')
            return

        self._apply_profile_data(data)
        self.status.set(
            f'Profile "{name}" loaded into the editor. Click Save changes to write it.'
        )
        self._log_activity(f'Profile preset "{name}" applied to the editor ({len(rows)} change(s)).')
        self._gremlin_say(f'Profile "{name}" loaded. Tiny makeover complete. ♡')

    def save_current_as_profile(self):
        if not self.loaded_path and not self.loaded_user_settings_path:
            messagebox.showwarning(APP_NAME, "Load the config files first.")
            return
        name = simpledialog.askstring(
            APP_NAME,
            "Custom profile name:",
            parent=self,
        )
        if name is None:
            return
        name = name.strip()
        if not name:
            return
        if name in BUILTIN_PROFILE_PRESETS:
            messagebox.showwarning(
                APP_NAME,
                "That name belongs to a built-in profile. Pick another name.",
            )
            return
        self.custom_profile_presets[name] = self._capture_preset_state()
        self._save_tool_settings()
        self._refresh_profile_preset_choices()
        self.profile_preset_var.set(name)
        self._refresh_profile_preset_description()
        self._log_activity(f'Custom profile "{name}" saved.')
        self.status.set(f'Custom profile "{name}" saved.')

    def delete_custom_profile(self):
        name = self.profile_preset_var.get().strip()
        if name in BUILTIN_PROFILE_PRESETS:
            messagebox.showinfo(APP_NAME, "Built-in profiles cannot be deleted.")
            return
        if name not in self.custom_profile_presets:
            messagebox.showinfo(APP_NAME, "Choose a custom profile first.")
            return
        if not messagebox.askyesno(
            APP_NAME,
            f'Delete custom profile "{name}"?',
        ):
            return
        del self.custom_profile_presets[name]
        self._save_tool_settings()
        self.profile_preset_var.set("Angel")
        self._refresh_profile_preset_choices()
        self._log_activity(f'Custom profile "{name}" deleted.')

    def _privacy_path(self, value):
        if not value:
            return "not loaded"
        text = str(value)
        try:
            home = str(Path.home())
            if home and text.lower().startswith(home.lower()):
                text = "%USERPROFILE%" + text[len(home):]
        except Exception:
            pass
        return text

    def _diagnostic_report_text(self):
        game_known = (
            set(self.vars)
            | set(self.volume_vars)
            | set(self.color_rows)
            | {"HUD.Mode", "Chat.RegionFilters"}
        )
        game_matches = len(set(self.values) & game_known)
        gus_matches = len(set(self.user_settings_values) & set(self.gus_vars))

        lines = [
            "AngelTune Diagnostic Report",
            "==========================",
            f"Generated: {datetime.now().isoformat(timespec='seconds')}",
            f"AngelTune version: {APP_VERSION}",
            f"OS: {platform.system()} {platform.release()} ({platform.machine()})",
            f"Python runtime: {sys.version.split()[0]}",
            "",
            "Config loading",
            "--------------",
            f"Game.ini: {self._privacy_path(self.loaded_path or self.path.get())}",
            f"Game.ini encoding: {self.encoding}",
            f"Game.ini parsed keys: {len(self.values)}",
            f"Game.ini AngelTune key matches: {game_matches}",
            f"GameUserSettings.ini: {self._privacy_path(self.loaded_user_settings_path or self.user_settings_path.get())}",
            f"GameUserSettings.ini encoding: {self.user_settings_encoding}",
            f"GameUserSettings.ini parsed keys: {len(self.user_settings_values)}",
            f"GameUserSettings.ini AngelTune key matches: {gus_matches}",
            "",
            "AngelTune state",
            "---------------",
            f"Unsaved changes: {'yes' if self.is_dirty else 'no'}",
            f"Random Text Hat monitoring: {'on' if self.random_text_hat_enabled.get() else 'off'}",
            f"Startup update checks: {'on' if self.check_updates_on_startup.get() else 'off'}",
            f"Health summary: {self.health_summary_var.get() if hasattr(self, 'health_summary_var') else 'not checked'}",
            f"Recent activity entries: {len(self.recent_activity)}",
            "",
            "Privacy",
            "-------",
            "This report intentionally omits Text Hat text, Steam/profile IDs,",
            "config values, preset contents, and other personal content.",
        ]
        return "\n".join(lines)

    def export_diagnostics(self):
        filename = filedialog.asksaveasfilename(
            parent=self,
            title="Export AngelTune diagnostics",
            defaultextension=".txt",
            initialfile=f"AngelTune_v{APP_VERSION}_diagnostics.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not filename:
            return None
        try:
            Path(filename).write_text(
                self._diagnostic_report_text(),
                encoding="utf-8",
            )
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not export diagnostics:\n{exc}")
            return None
        exported_path = Path(filename).resolve()
        self.status.set(f"Diagnostic report exported: {exported_path}")
        self._log_activity(
            "Diagnostic report exported",
            file_path=str(exported_path),
        )
        self._gremlin_say("Diagnostics exported. No Text Hat secrets were snitched. ♡")
        return exported_path

    def report_bug(self):
        create_report = messagebox.askyesno(
            "Report an AngelTune bug ♡",
            "Open the AngelTune GitHub issue page?\n\n"
            "Would you like to export a privacy-friendly diagnostic report first?",
            parent=self,
        )
        if create_report:
            self.export_diagnostics()

        body = (
            f"AngelTune version: v{APP_VERSION}\n\n"
            "What happened?\n\n"
            "What did you expect to happen?\n\n"
            "Steps to reproduce:\n1. \n2. \n3. \n\n"
            "If useful, attach the diagnostic report generated by AngelTune."
        )
        query = urllib.parse.urlencode(
            {
                "title": f"[Bug] AngelTune v{APP_VERSION} - ",
                "body": body,
            }
        )
        try:
            webbrowser.open(GITHUB_NEW_ISSUE_URL + "?" + query)
            self._log_activity("GitHub issue helper opened.")
            self._gremlin_say("Bug report portal opened. The gremlin is under investigation.")
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not open GitHub:\n{exc}")

    def _build_favorites_tab(self):
        tab = self.create_scrollable_tab("Favs")

        box = self.section(tab, "Favorite settings", 0)
        box.columnconfigure(0, weight=1)
        ttk.Label(
            box,
            text=(
                "Keep shortcuts to settings you use often. Favorites are stored in "
                "AngelTune's own settings file and do not touch Tower Unite."
            ),
            foreground="#666",
            wraplength=850,
            justify="left",
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        self.favorite_option_combo = ttk.Combobox(
            box,
            textvariable=self.favorite_option_var,
            state="readonly",
        )
        self.favorite_option_combo.grid(row=1, column=0, columnspan=2, sticky="ew")

        self.favorite_add_folder_combo = ttk.Combobox(
            box,
            textvariable=self.favorite_add_folder_var,
            state="readonly",
            width=18,
        )
        self.favorite_add_folder_combo.grid(row=1, column=2, sticky="ew", padx=(8, 0))
        self.add_tooltip(
            self.favorite_add_folder_combo,
            "Choose which Favorites folder receives the new shortcut.",
        )

        ttk.Button(box, text="Add", command=self.add_favorite_from_combo).grid(
            row=1, column=3, padx=(8, 0)
        )

        ttk.Label(box, text="Show folder").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.favorite_folder_filter_combo = ttk.Combobox(
            box,
            textvariable=self.favorite_folder_filter_var,
            state="readonly",
            width=22,
        )
        self.favorite_folder_filter_combo.grid(row=2, column=1, sticky="ew", pady=(8, 0))
        self.favorite_folder_filter_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._refresh_favorites_ui()
        )
        ttk.Button(box, text="New folder...", command=self.create_favorite_folder).grid(
            row=2, column=2, sticky="w", padx=(8, 0), pady=(8, 0)
        )

        favorite_actions = ttk.Frame(box)
        favorite_actions.grid(row=2, column=3, sticky="e", pady=(8, 0))
        ttk.Button(favorite_actions, text="Remove", command=self.remove_selected_favorite).pack(side="left")
        ttk.Button(favorite_actions, text="Go", command=self.go_to_selected_favorite).pack(side="left", padx=(6, 0))

        self.favorites_list = tk.Listbox(
            box,
            height=14,
            exportselection=False,
        )
        self.favorites_list.grid(
            row=3, column=0, columnspan=4, sticky="ew", pady=(8, 0)
        )
        self.favorites_list.bind(
            "<Double-Button-1>", lambda _e: self.go_to_selected_favorite()
        )

    def _build_backup_tools_tab(self):
        tab = self.create_scrollable_tab("Backups")

        backup = self.section(tab, "Backup history", 0)
        backup.columnconfigure(0, weight=1)
        ttk.Label(
            backup,
            text=(
                "Select a backup to restore that exact file. AngelTune creates a "
                "before_restore backup first."
            ),
            foreground="#666",
            wraplength=860,
            justify="left",
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        columns = ("file", "kind", "time", "size")
        self.backup_tree = ttk.Treeview(
            backup,
            columns=columns,
            show="headings",
            height=12,
            selectmode="extended",
        )
        self.backup_tree.heading("file", text="Backup file")
        self.backup_tree.heading("kind", text="Type")
        self.backup_tree.heading("time", text="Modified")
        self.backup_tree.heading("size", text="Size")
        self.backup_tree.column("file", width=430, anchor="w")
        self.backup_tree.column("kind", width=110, anchor="w")
        self.backup_tree.column("time", width=150, anchor="w")
        self.backup_tree.column("size", width=90, anchor="e")
        self.backup_tree.grid(row=1, column=0, columnspan=4, sticky="ew")

        refresh_backups_button = ttk.Button(
            backup, text="Refresh", command=self.refresh_backup_history
        )
        refresh_backups_button.grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.add_tooltip(
            refresh_backups_button,
            "Refreshes the backup list from AngelTune's backup folders.",
        )

        restore_backup_button = ttk.Button(
            backup, text="Restore selected", command=self.restore_selected_backup
        )
        restore_backup_button.grid(
            row=2, column=1, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        self.add_tooltip(
            restore_backup_button,
            "Restores the selected backup over its matching config file. "
            "AngelTune creates a before_restore backup first.",
        )

        manual_backup_button = ttk.Button(
            backup, text="Create backup now", command=self.create_manual_backup
        )
        manual_backup_button.grid(
            row=2, column=2, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        self.add_tooltip(
            manual_backup_button,
            HOME_ACTION_TOOLTIPS["Create backup"],
        )

        open_backup_folder_button = ttk.Button(
            backup, text="Open backup folder", command=self.open_backup_folder
        )
        open_backup_folder_button.grid(
            row=2, column=3, sticky="w", padx=(8, 0), pady=(8, 0)
        )
        self.add_tooltip(
            open_backup_folder_button,
            "Opens AngelTune's backup folder in the system file manager.",
        )

        compare_backups_button = ttk.Button(
            backup,
            text="Compare 2 selected backups",
            command=self.compare_selected_backups,
        )
        compare_backups_button.grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )
        self.add_tooltip(
            compare_backups_button,
            "Ctrl-click exactly two backup rows, then compare their config keys "
            "without restoring either backup.",
        )

        ttk.Label(
            backup,
            text="Tip: Ctrl-click two backup rows, then compare them.",
            style="Muted.TLabel",
        ).grid(row=3, column=2, columnspan=2, sticky="e", pady=(8, 0))

        health = self.section(tab, "Config health check", 1)
        self.health_summary_var = tk.StringVar(value="Not checked yet.")
        ttk.Label(
            health,
            textvariable=self.health_summary_var,
            wraplength=820,
            justify="left",
        ).grid(row=0, column=0, sticky="w")
        health_check_button = ttk.Button(
            health,
            text="Run health check",
            command=self.run_config_health_check,
        )
        health_check_button.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.add_tooltip(
            health_check_button,
            HOME_ACTION_TOOLTIPS["Config health check"],
        )

        cleanup = self.section(tab, "Backup cleanup", 2)
        ttk.Label(cleanup, text="Keep newest automatic backups per config").grid(
            row=0, column=0, sticky="w"
        )
        keep_spin = ttk.Spinbox(
            cleanup,
            from_=1,
            to=500,
            textvariable=self.backup_keep_auto,
            width=8,
        )
        keep_spin.grid(row=0, column=1, sticky="w", padx=(8, 0))
        auto_cleanup_toggle = ttk.Checkbutton(
            cleanup,
            text="Clean old auto backups after Save",
            variable=self.auto_cleanup_backups,
            command=self._save_tool_settings,
        )
        auto_cleanup_toggle.grid(row=0, column=2, sticky="w", padx=(14, 0))
        cleanup_button = ttk.Button(
            cleanup,
            text="Clean old auto backups now",
            command=lambda: self._cleanup_old_auto_backups(silent=False),
        )
        cleanup_button.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.add_tooltip(
            cleanup_button,
            "Deletes only older .angeltune.auto. backups beyond the keep count. Manual, original, and before_restore backups are never removed.",
        )

        restore_one_button = ttk.Button(
            backup,
            text="Restore single setting...",
            command=self.restore_single_setting_from_backup,
        )
        restore_one_button.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.add_tooltip(
            restore_one_button,
            "Restore one key from the selected backup instead of replacing the whole config file.",
        )

    def _save_tool_settings(self):
        data = dict(self.app_settings)
        data["favorites"] = sorted(self.favorite_ids)
        data["favorite_folders"] = dict(self.favorite_folders)
        data["favorite_folder_names"] = sorted(self.favorite_folder_names)
        data["color_presets"] = dict(self.custom_color_presets)
        data["text_hat_random_pool"] = sorted(self.text_hat_random_pool)
        data["check_updates_on_startup"] = bool(self.check_updates_on_startup.get())
        data["pinned_quick_actions"] = list(self.pinned_quick_actions)
        data["personality_enabled"] = bool(self.personality_enabled.get())
        data["show_startup_warning"] = bool(self.show_startup_warning.get())
        data["recent_activity"] = list(self.recent_activity[:25])
        data["profile_presets"] = dict(self.custom_profile_presets)
        data["ui_theme"] = self.ui_theme
        data["compact_mode"] = bool(self.compact_mode.get())
        try:
            data["ui_scale_percent"] = int(self.ui_scale_var.get().replace("%", ""))
        except Exception:
            data["ui_scale_percent"] = 100
        data["developer_mode"] = bool(self.developer_mode.get())
        data["backup_keep_auto"] = int(self.backup_keep_auto.get())
        data["auto_cleanup_backups"] = bool(self.auto_cleanup_backups.get())
        self.app_settings = data
        save_app_settings(data)

    def _update_startup_check_setting(self):
        data = dict(self.app_settings)
        data["update_check_explicit_opt_in"] = True
        data["check_updates_on_startup"] = bool(
            self.check_updates_on_startup.get()
        )
        self.app_settings = data
        save_app_settings(data)

        if self.check_updates_on_startup.get():
            self.update_status.set("Automatic update check enabled")
        else:
            self.update_status.set("Automatic update check disabled")

    def open_latest_release(self):
        url = self.latest_release_url or GITHUB_LATEST_RELEASE_URL
        try:
            webbrowser.open(url)
        except Exception as exc:
            messagebox.showerror(
                APP_NAME,
                f"Could not open the GitHub release page:\n{exc}",
            )

    def check_for_updates(self, silent=False):
        if self._update_check_running:
            if not silent:
                self.status.set("An update check is already running.")
            return

        self._update_check_running = True
        self.update_status.set("Checking GitHub for updates...")
        if not silent:
            self.status.set("Checking GitHub for a newer AngelTune release...")

        thread = threading.Thread(
            target=self._update_check_worker,
            args=(silent,),
            daemon=True,
        )
        thread.start()

    def _update_check_worker(self, silent):
        result = {
            "ok": False,
            "version": "",
            "url": GITHUB_LATEST_RELEASE_URL,
            "notes": "",
            "asset_url": "",
            "asset_name": "",
            "error": "",
        }
        try:
            request = urllib.request.Request(
                GITHUB_LATEST_API,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"AngelTune/{APP_VERSION}",
                },
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                payload = json.loads(response.read().decode("utf-8"))

            tag = str(payload.get("tag_name", "")).strip()
            html_url = str(payload.get("html_url", "")).strip()
            if not version_tuple(tag):
                raise ValueError("GitHub returned a release without a readable version tag.")

            result["ok"] = True
            result["version"] = tag.lstrip("vV")
            result["notes"] = str(payload.get("body", "") or "").strip()
            if html_url.startswith("https://github.com/"):
                result["url"] = html_url

            assets = payload.get("assets", [])
            if isinstance(assets, list):
                zip_assets = []
                for asset in assets:
                    if not isinstance(asset, dict):
                        continue
                    name = str(asset.get("name", "") or "").strip()
                    url = str(asset.get("browser_download_url", "") or "").strip()
                    if name.lower().endswith(".zip") and url.startswith("https://github.com/"):
                        zip_assets.append((name, url))
                if zip_assets:
                    preferred = next(
                        (item for item in zip_assets if "windows" in item[0].lower()),
                        zip_assets[0],
                    )
                    result["asset_name"], result["asset_url"] = preferred
        except urllib.error.HTTPError as exc:
            result["error"] = f"GitHub returned HTTP {exc.code}."
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            result["error"] = f"Could not reach GitHub: {reason}"
        except Exception as exc:
            result["error"] = f"Update check failed: {exc}"

        try:
            self.after(0, lambda r=result, s=silent: self._finish_update_check(r, s))
        except Exception:
            pass

    def _finish_update_check(self, result, silent):
        self._update_check_running = False

        if not result.get("ok"):
            error = result.get("error") or "Could not check for updates."
            self.update_status.set(error)
            if not silent:
                self.status.set(error)
            return

        latest = result["version"]
        self.latest_release_version = latest
        self.latest_release_url = result.get("url") or GITHUB_LATEST_RELEASE_URL
        self.latest_release_notes = str(result.get("notes", "") or "")
        self.latest_release_asset_url = str(result.get("asset_url", "") or "")
        self.latest_release_asset_name = str(result.get("asset_name", "") or "")
        comparison = compare_versions(APP_VERSION, latest)

        if comparison < 0:
            self.update_status.set(
                f"New version available: AngelTune v{latest} ♡ "
                f"(you have v{APP_VERSION})"
            )
            self.status.set(f"AngelTune v{latest} is available on GitHub.")

            last_notified = str(
                self.app_settings.get("last_notified_update_version", "")
            )
            if not silent or last_notified != latest:
                data = dict(self.app_settings)
                data["last_notified_update_version"] = latest
                self.app_settings = data
                save_app_settings(data)

                open_now = messagebox.askyesno(
                    "AngelTune update available ♡",
                    f"AngelTune v{latest} is available on GitHub.\n\n"
                    f"You are currently using v{APP_VERSION}.\n\n"
                    "Open the latest release page?",
                    parent=self,
                )
                if open_now:
                    self.open_latest_release()

        elif comparison == 0:
            self.update_status.set(
                f"You're up to date - AngelTune v{APP_VERSION} ♡"
            )
            if not silent:
                self.status.set("AngelTune is up to date.")
        else:
            self.update_status.set(
                f"Local version v{APP_VERSION} is newer than the latest "
                f"GitHub release (v{latest})."
            )
            if not silent:
                self.status.set(
                    f"Latest GitHub release is v{latest}; local version is v{APP_VERSION}."
                )

    def show_latest_release_notes(self):
        if not self.latest_release_notes:
            messagebox.showinfo(
                APP_NAME,
                "No GitHub release notes are loaded yet.\n\nUse Check now first.",
            )
            return
        version = self.latest_release_version or "latest"
        self._show_text_window(
            f"AngelTune v{version} - GitHub release notes",
            self.latest_release_notes,
            width=92,
            height=30,
        )

    def download_latest_release_zip(self):
        if not self.latest_release_asset_url:
            messagebox.showinfo(
                APP_NAME,
                "No downloadable ZIP asset is loaded yet.\n\nUse Check now first. If the latest release has a ZIP asset, AngelTune will offer it here.",
            )
            return

        name = self.latest_release_asset_name or f"AngelTune_v{self.latest_release_version}.zip"
        filename = filedialog.asksaveasfilename(
            parent=self,
            title="Download latest AngelTune ZIP",
            defaultextension=".zip",
            initialfile=name,
            filetypes=[("ZIP files", "*.zip"), ("All files", "*.*")],
        )
        if not filename:
            return

        self.update_status.set(f"Downloading {name}...")
        self.status.set(f"Downloading {name} from GitHub...")
        thread = threading.Thread(
            target=self._download_release_asset_worker,
            args=(self.latest_release_asset_url, Path(filename)),
            daemon=True,
        )
        thread.start()

    def _download_release_asset_worker(self, url, destination):
        error = ""
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": f"AngelTune/{APP_VERSION}"},
            )
            with urllib.request.urlopen(request, timeout=15) as response, destination.open("wb") as out:
                shutil.copyfileobj(response, out)
        except Exception as exc:
            error = str(exc)
            try:
                if destination.exists():
                    destination.unlink()
            except Exception:
                pass

        try:
            self.after(
                0,
                lambda d=destination, e=error: self._finish_release_download(d, e),
            )
        except Exception:
            pass

    def _finish_release_download(self, destination, error):
        if error:
            self.update_status.set("Update ZIP download failed")
            messagebox.showerror(APP_NAME, f"Could not download the release ZIP:\n{error}")
            return
        path = Path(destination).resolve()
        self.update_status.set(f"Downloaded: {path.name}")
        self.status.set(f"Downloaded update ZIP: {path}")
        self._log_activity("Downloaded AngelTune release ZIP", file_path=str(path))
        if messagebox.askyesno(APP_NAME, "Download complete.\n\nReveal the ZIP in Explorer?"):
            self._reveal_file_in_explorer(path)

    def _favorite_id(self, rec):
        return rec.get("display", "")

    def _favorite_folder_values(self):
        return sorted(self.favorite_folder_names, key=str.lower)

    def create_favorite_folder(self):
        name = simpledialog.askstring(
            APP_NAME,
            "Favorites folder name:",
            parent=self,
        )
        if name is None:
            return
        name = name.strip()
        if not name:
            return
        self.favorite_folder_names.add(name)
        self.favorite_add_folder_var.set(name)
        self._save_tool_settings()
        self._refresh_favorites_ui()
        self.status.set(f'Favorites folder "{name}" created.')

    def _refresh_favorites_ui(self):
        records = getattr(self, "search_records", [])
        displays = [rec["display"] for rec in records]
        valid = set(displays)
        self.favorite_ids.intersection_update(valid)
        self.favorite_folders = {
            display: folder
            for display, folder in self.favorite_folders.items()
            if display in self.favorite_ids
        }
        for display in self.favorite_ids:
            self.favorite_folders.setdefault(display, "General")
            self.favorite_folder_names.add(self.favorite_folders[display])

        if hasattr(self, "favorite_option_combo"):
            self.favorite_option_combo["values"] = displays
            if self.favorite_option_var.get() not in displays:
                self.favorite_option_var.set(displays[0] if displays else "")

        folders = self._favorite_folder_values()
        if hasattr(self, "favorite_add_folder_combo"):
            self.favorite_add_folder_combo["values"] = folders
            if self.favorite_add_folder_var.get() not in folders:
                self.favorite_add_folder_var.set("General")
        if hasattr(self, "favorite_folder_filter_combo"):
            filter_values = ["All folders"] + folders
            self.favorite_folder_filter_combo["values"] = filter_values
            if self.favorite_folder_filter_var.get() not in filter_values:
                self.favorite_folder_filter_var.set("All folders")

        if hasattr(self, "favorites_list"):
            self.favorites_list.delete(0, tk.END)
            self._favorite_visible = []
            wanted_folder = self.favorite_folder_filter_var.get()
            for display in displays:
                if display not in self.favorite_ids:
                    continue
                folder = self.favorite_folders.get(display, "General")
                if wanted_folder != "All folders" and folder != wanted_folder:
                    continue
                self._favorite_visible.append(display)
                self.favorites_list.insert(tk.END, f"[{folder}]  {display}")

    def _favorite_target_folder(self):
        folder = self.favorite_add_folder_var.get().strip() or "General"
        self.favorite_folder_names.add(folder)
        return folder

    def add_favorite_from_combo(self):
        display = self.favorite_option_var.get().strip()
        if not display:
            return
        folder = self._favorite_target_folder()
        self.favorite_ids.add(display)
        self.favorite_folders[display] = folder
        self._save_tool_settings()
        self._refresh_favorites_ui()
        self.status.set(f'Added favorite to {folder}: {display}')

    def favorite_current_search(self):
        query = self.search_var.get().strip().lower()
        rec = None
        for item in self.search_records:
            if query and query in {
                item["display"].lower(),
                item["label"].lower(),
                item["key"].lower(),
            }:
                rec = item
                break
        if rec is None:
            matches = getattr(self, "filtered_search_records", [])
            if matches:
                rec = matches[0]
        if rec is None:
            self.status.set("Search for a setting first, then add it as a favorite.")
            return
        folder = self._favorite_target_folder()
        self.favorite_ids.add(rec["display"])
        self.favorite_folders[rec["display"]] = folder
        self._save_tool_settings()
        self._refresh_favorites_ui()
        self.status.set(f'Added favorite to {folder}: {rec["label"]}')

    def remove_selected_favorite(self):
        if not hasattr(self, "favorites_list"):
            return
        selection = self.favorites_list.curselection()
        if not selection:
            return
        index = int(selection[0])
        if index >= len(self._favorite_visible):
            return
        display = self._favorite_visible[index]
        self.favorite_ids.discard(display)
        self.favorite_folders.pop(display, None)
        self._save_tool_settings()
        self._refresh_favorites_ui()
        self.status.set(f'Removed favorite: {display}')

    def go_to_selected_favorite(self):
        display = ""
        if hasattr(self, "favorites_list"):
            selection = self.favorites_list.curselection()
            if selection:
                index = int(selection[0])
                if index < len(self._favorite_visible):
                    display = self._favorite_visible[index]
        if not display:
            display = self.favorite_option_var.get().strip()
        if not display:
            return
        self.search_var.set(display)
        self.jump_to_search()

    def clear_search(self):
        self.search_var.set("")
        self.filtered_search_records = []
        if hasattr(self, "search_suggestions"):
            self.search_suggestions.delete(0, tk.END)
        if hasattr(self, "search_suggestion_frame"):
            self.search_suggestion_frame.grid_remove()
        self.search_box.focus_set()

    def _refresh_search_filter_values(self):
        tabs = ["All tabs"] + list(self.tab_infos.keys())
        if hasattr(self, "search_filter_combo"):
            self.search_filter_combo["values"] = tabs
        if self.search_tab_filter.get() not in tabs:
            self.search_tab_filter.set("All tabs")

    def update_dashboard(self):
        loaded = []
        if self.loaded_path:
            loaded.append("Game.ini")
        if self.loaded_user_settings_path:
            loaded.append("GameUserSettings.ini")

        loaded_text = " + ".join(loaded) if loaded else "not loaded"
        self.dashboard_config.set("Configs: " + loaded_text)

        if len(loaded) == 2:
            self.home_configs_value.set("Both loaded")
        elif len(loaded) == 1:
            self.home_configs_value.set(loaded[0])
        else:
            self.home_configs_value.set("Not loaded")

        hud_value = self.hud_style.get() or "-"
        self.dashboard_hud.set(f"HUD: {hud_value}")
        self.home_hud_value.set(hud_value)

        try:
            x = str(self.gus_vars.get("ResolutionSizeX").get()).strip()
            y = str(self.gus_vars.get("ResolutionSizeY").get()).strip()
            resolution = f"{x} x {y}" if x and y else "-"
            self.dashboard_resolution.set(f"Resolution: {resolution}")
            self.home_resolution_value.set(resolution)
        except Exception:
            self.dashboard_resolution.set("Resolution: -")
            self.home_resolution_value.set("-")

        try:
            text = str(self.vars.get("Item.TextHatText").get())
            shown = text if len(text) <= 34 else text[:31] + "..."
            self.dashboard_text_hat.set(f'Text Hat: "{shown}"')
            self.home_text_hat_value.set(shown if shown else "(empty)")
        except Exception:
            self.dashboard_text_hat.set("Text Hat: -")
            self.home_text_hat_value.set("-")

        backups = self._all_backup_files()
        if backups:
            latest = max(backups, key=lambda x: x.stat().st_mtime)
            stamp = datetime.fromtimestamp(latest.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            self.dashboard_backup.set(f"Latest backup: {stamp}")
            self.home_backup_value.set(stamp)
        else:
            self.dashboard_backup.set("Latest backup: none")
            self.home_backup_value.set("No backups yet")

    def _all_backup_files(self):
        parents = set()
        for candidate in [self.loaded_path, self.loaded_user_settings_path]:
            if candidate:
                try:
                    parents.add(Path(candidate).parent)
                except Exception:
                    pass
        if not parents:
            parents.add(DEFAULT_PATH.parent)

        found = {}
        for parent in parents:
            for folder in [parent / BACKUP_FOLDER_NAME, parent / LEGACY_BACKUP_FOLDER_NAME, parent]:
                if not folder.exists():
                    continue
                for pattern in ["*.angeltune.*.bak", "*.tuctool.*.bak"]:
                    for item in folder.glob(pattern):
                        try:
                            found[str(item.resolve())] = item
                        except Exception:
                            found[str(item)] = item
        return list(found.values())

    def _backup_config_kind(self, path):
        name = Path(path).name
        if name.startswith("GameUserSettings.ini"):
            return "GameUserSettings.ini"
        if name.startswith("Game.ini"):
            return "Game.ini"
        return "Unknown"

    def compare_selected_backups(self):
        if not hasattr(self, "backup_tree"):
            return
        selected = list(self.backup_tree.selection())
        if len(selected) != 2:
            messagebox.showinfo(
                APP_NAME,
                "Select exactly two backups.\n\nCtrl-click two rows in Backup history.",
            )
            return

        paths = [self.backup_history_paths.get(item) for item in selected]
        if any(path is None or not path.exists() for path in paths):
            messagebox.showerror(APP_NAME, "One of the selected backups no longer exists.")
            self.refresh_backup_history()
            return

        kinds = [self._backup_config_kind(path) for path in paths]
        if kinds[0] != kinds[1]:
            messagebox.showwarning(
                APP_NAME,
                "Choose two backups of the same config file type.",
            )
            return

        paths.sort(key=lambda p: p.stat().st_mtime)
        older, newer = paths

        try:
            old_text, _enc1, _nl1 = read_text_preserving(older)
            new_text, _enc2, _nl2 = read_text_preserving(newer)
            old_values = parse_key_values(old_text)
            new_values = parse_key_values(new_text)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not compare backups:\n{exc}")
            return

        rows = []
        for key in sorted(set(old_values) | set(new_values), key=str.lower):
            old = old_values.get(key, "<missing>")
            new = new_values.get(key, "<missing>")
            if old != new:
                rows.append((key, old, new))

        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} - Backup Compare")
        win.geometry("1100x650")
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(2, weight=1)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=f"{kinds[0]} - {len(rows)} difference(s)",
            style="HeroSub.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            frame,
            text=(
                f"Older: {older.name}\n"
                f"Newer: {newer.name}"
            ),
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 8))

        tree = ttk.Treeview(
            frame,
            columns=("key", "older", "newer"),
            show="headings",
        )
        tree.heading("key", text="Key")
        tree.heading("older", text="Older backup")
        tree.heading("newer", text="Newer backup")
        tree.column("key", width=310, anchor="w")
        tree.column("older", width=340, anchor="w")
        tree.column("newer", width=340, anchor="w")
        tree.grid(row=2, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.grid(row=2, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)

        for key, old, new in rows:
            tree.insert("", "end", values=(key, old, new))

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=2, sticky="e", pady=(10, 0))

        def export_compare():
            filename = filedialog.asksaveasfilename(
                parent=win,
                title="Export backup comparison",
                defaultextension=".txt",
                initialfile="AngelTune_backup_compare.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if not filename:
                return
            lines = [
                "AngelTune Backup Compare",
                f"Older: {older.name}",
                f"Newer: {newer.name}",
                "",
            ]
            for key, old, new in rows:
                lines.extend([key, f"  {old} -> {new}", ""])
            Path(filename).write_text("\n".join(lines), encoding="utf-8")

        ttk.Button(buttons, text="Export...", command=export_compare).pack(side="left")
        ttk.Button(buttons, text="Close", command=win.destroy).pack(
            side="left", padx=(8, 0)
        )

        self._log_activity(
            f"Compared two {kinds[0]} backups ({len(rows)} differences)."
        )
        self._gremlin_say("Two backups inspected. Temporal config archaeology complete. :3")

    def refresh_backup_history(self):
        if not hasattr(self, "backup_tree"):
            return
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)
        self.backup_history_paths = {}

        backups = sorted(
            self._all_backup_files(),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for i, path in enumerate(backups):
            name = path.name
            kind = "backup"
            m = re.search(r"\.(?:angeltune|tuctool)\.([^.]+)\.", name)
            if m:
                kind = m.group(1).replace("_", " ")
            elif ".original.bak" in name:
                kind = "original"
            stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            size = path.stat().st_size
            shown_size = f"{size / 1024:.1f} KB"
            iid = f"backup_{i}"
            self.backup_tree.insert(
                "", "end", iid=iid,
                values=(name, kind, stamp, shown_size),
            )
            self.backup_history_paths[iid] = path
        self.update_dashboard()

    def restore_selected_backup(self):
        if not hasattr(self, "backup_tree"):
            return
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showinfo(APP_NAME, "Select a backup first.")
            return
        backup = self.backup_history_paths.get(selection[0])
        if not backup or not backup.exists():
            messagebox.showerror(APP_NAME, "The selected backup no longer exists.")
            self.refresh_backup_history()
            return
        if is_tower_running():
            messagebox.showwarning(APP_NAME, "Close Tower Unite before restoring a backup.")
            return

        if backup.name.startswith("GameUserSettings.ini"):
            target = self.loaded_user_settings_path or Path(self.user_settings_path.get()).expanduser()
        elif backup.name.startswith("Game.ini"):
            target = self.loaded_path or Path(self.path.get()).expanduser()
        else:
            messagebox.showerror(APP_NAME, "Could not determine which config this backup belongs to.")
            return

        if not messagebox.askyesno(
            APP_NAME,
            f"Restore this backup?\n\n{backup.name}\n\nTarget: {target.name}"
        ):
            return
        try:
            if not self._confirm_discard():
                return
            self._restore_config_bytes(backup, target)
            self.load_files(confirmed=True)
            self.refresh_backup_history()
            self.status.set(f"Restored {backup.name}.")
            self._log_activity(f"Restored backup {backup.name}.")
            self._gremlin_say("Backup restored. Timeline repaired. Probably. :3")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Restore failed:\n{e}")

    def _cleanup_old_auto_backups(self, silent=False):
        try:
            keep = max(1, min(500, int(self.backup_keep_auto.get())))
        except Exception:
            keep = 20
            self.backup_keep_auto.set(keep)

        grouped = {}
        for path in self._all_backup_files():
            name = path.name.lower()
            if ".angeltune.auto." not in name:
                continue
            base = "GameUserSettings.ini" if path.name.startswith("GameUserSettings.ini") else (
                "Game.ini" if path.name.startswith("Game.ini") else path.name.split(".angeltune.auto.", 1)[0]
            )
            grouped.setdefault(base, []).append(path)

        deleted = 0
        for _base, paths in grouped.items():
            paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            for path in paths[keep:]:
                try:
                    path.unlink()
                    deleted += 1
                except Exception:
                    pass

        self._save_tool_settings()
        self.refresh_backup_history()
        if deleted:
            self._log_activity(f"Backup cleanup removed {deleted} old automatic backup(s).")
        if not silent:
            messagebox.showinfo(
                APP_NAME,
                f"Backup cleanup complete.\n\nRemoved {deleted} old automatic backup(s).\nKept newest {keep} per config.\n\nManual, original, and before_restore backups were not touched.",
            )
        return deleted

    def restore_single_setting_from_backup(self):
        if not hasattr(self, "backup_tree"):
            return
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showinfo(APP_NAME, "Select a backup first.")
            return
        backup = self.backup_history_paths.get(selection[0])
        if not backup or not backup.exists():
            messagebox.showerror(APP_NAME, "The selected backup no longer exists.")
            return
        if is_tower_running():
            messagebox.showwarning(APP_NAME, "Close Tower Unite before restoring a setting.")
            return

        kind = self._backup_config_kind(backup)
        if kind == "Game.ini":
            target = self.loaded_path or Path(self.path.get()).expanduser()
        elif kind == "GameUserSettings.ini":
            target = self.loaded_user_settings_path or Path(self.user_settings_path.get()).expanduser()
        else:
            messagebox.showerror(APP_NAME, "Could not determine which config this backup belongs to.")
            return
        if not target.exists():
            messagebox.showerror(APP_NAME, "The target config file does not exist.")
            return

        try:
            backup_text, _be, _bn = read_text_preserving(backup)
            target_text, target_enc, target_nl = read_text_preserving(target)
            backup_values = parse_key_values(backup_text)
            target_values = parse_key_values(target_text)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not read backup/config:\n{exc}")
            return

        keys = sorted(
            [key for key in backup_values if key in target_values and backup_values[key] != target_values[key]],
            key=str.lower,
        )
        if not keys:
            messagebox.showinfo(APP_NAME, "This backup has no individual values that differ from the current config.")
            return

        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} - Restore single setting")
        win.transient(self)
        win.geometry("760x310")
        frame = ttk.Frame(win, padding=14)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        selected_key = tk.StringVar(value=keys[0])
        current_var = tk.StringVar()
        backup_var = tk.StringVar()
        ttk.Label(frame, text=f"Backup: {backup.name}", style="HeroSub.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        ttk.Label(frame, text="Setting key").grid(row=1, column=0, sticky="w", padx=(0, 8))
        combo = ttk.Combobox(frame, textvariable=selected_key, values=keys, state="readonly")
        combo.grid(row=1, column=1, sticky="ew")
        ttk.Label(frame, text="Current value").grid(row=2, column=0, sticky="nw", pady=(10, 0))
        ttk.Label(frame, textvariable=current_var, wraplength=560, justify="left").grid(row=2, column=1, sticky="w", pady=(10, 0))
        ttk.Label(frame, text="Backup value").grid(row=3, column=0, sticky="nw", pady=(8, 0))
        ttk.Label(frame, textvariable=backup_var, wraplength=560, justify="left").grid(row=3, column=1, sticky="w", pady=(8, 0))

        def refresh_values(*_args):
            key = selected_key.get()
            current_var.set(str(target_values.get(key, "<missing>")))
            backup_var.set(str(backup_values.get(key, "<missing>")))
        combo.bind("<<ComboboxSelected>>", refresh_values)
        refresh_values()

        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(18, 0))
        ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="left")

        def restore_key():
            key = selected_key.get()
            old_value = target_values.get(key)
            new_value = backup_values.get(key)
            if old_value is None or new_value is None:
                return
            if not messagebox.askyesno(
                APP_NAME,
                f"Restore only this setting?\n\n{key}\n\n{old_value} -> {new_value}",
                parent=win,
            ):
                return
            if not self._confirm_discard():
                return
            try:
                require_unchanged(target, config_bytes(target_text, target_enc))
                self._make_backup_for_path(target, "before_restore")
                new_text, did = replace_key(target_text, key, new_value)
                if not did:
                    raise ValueError("The setting could not be replaced in the target file.")
                write_text_preserving(target, new_text, target_enc, target_nl, original=target_text)
            except Exception as exc:
                messagebox.showerror(APP_NAME, f"Could not restore the setting:\n{exc}", parent=win)
                return
            win.destroy()
            self.load_files(confirmed=True)
            details = f"{kind}\n{key}\n  {old_value} -> {new_value}"
            self._log_activity(f"Restored single setting from backup: {key}.", details=details)
            self.status.set(f"Restored {key} from {backup.name}.")

        ttk.Button(buttons, text="Restore setting", command=restore_key, style="Accent.TButton").pack(side="left", padx=(8, 0))

    def _build_hud_tab(self):
        tab = self.create_scrollable_tab("HUD")

        box = self.section(tab, "HUD style", 0)
        box.columnconfigure(1, weight=1)
        box.columnconfigure(2, weight=1)

        ttk.Label(box, text="Unit HUD style").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.hud_style = tk.StringVar(value="Cute")
        hud_combo = ttk.Combobox(
            box,
            state="readonly",
            values=list(HUD_STYLES),
            textvariable=self.hud_style,
            width=22,
        )
        hud_combo.grid(row=0, column=1, sticky="w")
        hud_combo.bind("<<ComboboxSelected>>", self._update_hud_preview)
        self.register_search("Unit HUD style", "HUD.Mode", hud_combo)

        ttk.Label(
            box,
            text="Known mappings from your current Tower Unite build.",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))

        ttk.Label(
            box,
            text="Preview",
            font=self._ui_font(9, "bold"),
        ).grid(row=0, column=2, sticky="w", padx=(18, 0))

        self.hud_preview = tk.Canvas(
            box,
            width=320,
            height=180,
            highlightthickness=1,
            highlightbackground="#777",
            bg="#151823",
        )
        self.hud_preview.grid(
            row=1,
            column=2,
            rowspan=3,
            sticky="e",
            padx=(18, 0),
            pady=(5, 0),
        )

        ttk.Label(
            box,
            text="In-game screenshot preview of the selected Unit HUD style.",
            foreground="#666",
            wraplength=320,
            justify="left",
        ).grid(row=4, column=2, sticky="w", padx=(18, 0), pady=(4, 0))

        self._update_hud_preview()

        colors = self.section(tab, "Colors", 1)
        ttk.Button(
            colors,
            text="Use game defaults for all colors",
            command=self.reset_all_colors_to_game_default,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        ttk.Label(
            colors,
            text="Game default removes the saved override; Tower Unite chooses its built-in color next time it loads.",
            foreground="#666",
            wraplength=760,
            justify="left",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 6))

        color_preset_frame = ttk.Frame(colors)
        color_preset_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(2, 8))
        ttk.Label(color_preset_frame, text="Color preset").pack(side="left")
        self.color_preset_combo = ttk.Combobox(
            color_preset_frame,
            textvariable=self.color_preset_var,
            state="readonly",
            width=20,
        )
        self.color_preset_combo.pack(side="left", padx=(8, 0))
        ttk.Button(
            color_preset_frame,
            text="Apply to Inventory + Key Prompt",
            command=lambda: self.apply_color_preset("hud_pair"),
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            color_preset_frame,
            text="Apply to all colors",
            command=lambda: self.apply_color_preset("all"),
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            color_preset_frame,
            text="Save Inventory color…",
            command=self.save_custom_color_preset,
        ).pack(side="left", padx=(8, 0))

        for i, (label, key) in enumerate(COLOR_KEYS.items(), start=3):
            row = ColorRow(colors, label, key)
            row.grid(
                row=i, column=0, columnspan=2, sticky="ew", pady=4
            )
            self.color_rows[key] = row
            self.register_search(label, key, row.frame)

        inventory_row = self.color_rows.get("Inventory.Color")
        key_prompt_row = self.color_rows.get("HUD.KeyPrompt.Color")
        if inventory_row is not None and key_prompt_row is not None:
            inventory_row.set_on_change(self._hud_main_color_changed)
            key_prompt_row.set_on_change(self._hud_main_color_changed)

        link_row = ttk.Frame(colors)
        link_row.grid(
            row=4 + len(COLOR_KEYS),
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(10, 2),
        )
        ttk.Checkbutton(
            link_row,
            text="Link Inventory + Key Prompt colors",
            variable=self.link_hud_main_colors,
            command=self._toggle_hud_main_color_link,
        ).pack(side="left")

        ttk.Button(
            link_row,
            text="Sync now",
            command=self._sync_inventory_to_key_prompt,
        ).pack(side="left", padx=(10, 0))

        ttk.Label(
            colors,
            text=(
                "When linked, changing either Inventory Color or Key Prompt Color "
                "also changes the other one, including HEX, Alpha and Game Default."
            ),
            foreground="#666",
            wraplength=780,
            justify="left",
        ).grid(
            row=3 + len(COLOR_KEYS),
            column=0,
            columnspan=2,
            sticky="w",
            pady=(2, 0),
        )

        options = self.section(tab, "HUD options", 2)
        self.bool_control(
            options, 0, "Enable HUD", "Gameplay.EnableHUD"
        )
        self.bool_control(
            options, 1, "Always show player names",
            "HUD.PlayerNames.AlwaysShow"
        )
        self.bool_control(
            options, 2, "Show my own name tag",
            "HUD.PlayerNames.ShowNameTagOnSelf"
        )
        self.bool_control(
            options, 3, "Hide player names behind walls",
            "HUD.PlayerNames.HideBehindWalls"
        )
        self.bool_control(
            options, 4, "Floating chat", "HUD.EnableFloatingChat"
        )
        self.bool_control(
            options, 5, "Key prompt flash", "HUD.KeyPrompt.Flash"
        )
        self.spin_control(
            options, 6, "UI scale", "Graphics.UIScale",
            0.50, 2.00, 0.05
        )

    def _toggle_hud_main_color_link(self):
        if self.link_hud_main_colors.get():
            self._sync_inventory_to_key_prompt()
            self.status.set(
                "Inventory Color and Key Prompt Color are linked."
            )
        else:
            self.status.set(
                "Inventory Color and Key Prompt Color are no longer linked."
            )

    def _sync_inventory_to_key_prompt(self):
        source = self.color_rows.get("Inventory.Color")
        target = self.color_rows.get("HUD.KeyPrompt.Color")
        if source is None or target is None:
            return

        self._syncing_hud_main_colors = True
        try:
            target.copy_state_from(source)
        finally:
            self._syncing_hud_main_colors = False

        self.status.set(
            "Key Prompt Color matched to Inventory Color."
        )

    def _hud_main_color_changed(self, source_row):
        if not self.link_hud_main_colors.get():
            return
        if self._syncing_hud_main_colors:
            return

        if source_row.key == "Inventory.Color":
            target = self.color_rows.get("HUD.KeyPrompt.Color")
        elif source_row.key == "HUD.KeyPrompt.Color":
            target = self.color_rows.get("Inventory.Color")
        else:
            return

        if target is None:
            return

        self._syncing_hud_main_colors = True
        try:
            target.copy_state_from(source_row)
        finally:
            self._syncing_hud_main_colors = False

        self.status.set(
            "Linked HUD colors updated together."
        )

    def _update_hud_preview(self, _event=None):
        if not hasattr(self, "hud_preview"):
            return

        c = self.hud_preview
        c.delete("all")
        style = self.hud_style.get()

        filename = HUD_PREVIEW_FILES.get(style)
        if filename:
            image_path = resource_path("assets", filename)
            if image_path.exists():
                try:
                    self.hud_preview_image = tk.PhotoImage(file=str(image_path))
                    c.create_image(0, 0, image=self.hud_preview_image, anchor="nw")
                    return
                except Exception:
                    # Fall through to the local schematic fallback below.
                    self.hud_preview_image = None

        # Fallback if an asset is missing or cannot be loaded.
        w = 320
        h = 180
        c.create_rectangle(0, 0, w, h, fill="#111521", outline="")
        c.create_rectangle(0, 112, w, h, fill="#1A2030", outline="")
        c.create_polygon(
            0, 112, 88, 72, 156, 102, 226, 54, 320, 96, 320, 180, 0, 180,
            fill="#20283A",
            outline="",
        )
        c.create_text(
            160, 78,
            text=f"{style or 'HUD'} preview unavailable",
            fill="#FFFFFF",
            font=self._ui_font(11, "bold", family="Segoe UI"),
        )
        c.create_text(
            160, 103,
            text="Screenshot asset not found",
            fill="#AEB5C9",
            font=self._ui_font(9, family="Segoe UI"),
        )

    def _build_general_tab(self):
        tab = self.create_scrollable_tab("General")

        gameplay = self.section(tab, "Gameplay", 0)
        general_toggles = [
            ("Show first-person legs", "General.FirstPersonLegs"),
            ("Enable Steam Rich Presence", "General.EnableRichPresence"),
            ("Enable player ghosts", "Lobby.EnablePlayerGhosts"),
            ("Enable crosshair", "Gameplay.EnableCrosshair"),
            ("Enable casino history", "Gameplay.EnableCasinoHistory"),
            ("Enable key prompts", "Gameplay.EnableKeyPrompts"),
            ("Enable vomit effects", "Gameplay.EnableVomit"),
            ("Enable weapon scopes", "Gameplay.EnableWeaponScopes"),
            ("Arachnophobia mode", "Gameplay.ArachnophobiaMode"),
            ("Zoom mode toggle", "Gameplay.ZoomModeToggle"),
            ("Leave Me Alone mode", "Lobby.LeaveMeAlone"),
            ("Fishing minigame opaque mode", "Fishing.Minigame.OpaqueMode"),
        ]
        for i, (label, key) in enumerate(general_toggles):
            self.bool_control(gameplay, i, label, key)
        self.spin_control(
            gameplay,
            len(general_toggles),
            "Mouse sensitivity",
            "Gameplay.MouseSensitivity",
            0.001,
            1.0,
            0.001,
        )

        dialogue = self.section(tab, "Dialogue & Voice behavior", 1)
        self.bool_control(
            dialogue, 0, "Nearby NPC greets", "Dialogue.EnableNearbyGreets"
        )
        self.bool_control(
            dialogue, 1, "Event dialogue", "Dialogue.EnableEventDialogue"
        )
        self.bool_control(
            dialogue, 2, "Voice occlusion", "Voice.EnableOcclusion"
        )

        first_person = self.section(tab, "First person & wearables", 2)
        self.bool_control(
            first_person, 0, "Draw wearables in first person", "Wearable.DrawFirstPerson"
        )
        self.bool_control(
            first_person, 1, "Draw pets in first person", "Wearable.DrawPetsFirstPerson"
        )

        menu = self.section(tab, "Menu & Inventory", 3)
        self.bool_control(
            menu, 0, "Quick Access menu", "Menu.QuickAccessEnabled"
        )
        self.bool_control(
            menu, 1, "Toggle Inventory behavior", "Menu.ToggleInventory"
        )
        self.bool_control(
            menu, 2, "Toggle Scoreboard behavior", "Menu.ToggleScoreboard"
        )
        self.bool_control(
            menu, 3, "New Inventory prompt", "Inventory.NewInventoryPrompt"
        )
        self.bool_control(
            menu, 4, "Show Inventory titles", "Inventory.ShowTitles"
        )
        self.bool_control(
            menu, 5, "Show HUD leaderboards", "HUD.ShowLeaderboards"
        )
        self.bool_control(
            menu, 6, "Show HUD awards", "HUD.ShowAwards"
        )

        controls = self.section(tab, "Controller & Vehicle controls", 4)
        self.bool_control(
            controls, 0, "Invert plane Y axis", "Controls.Vehicle.Plane.InvertY"
        )
        self.bool_control(
            controls, 1, "Toggle vehicle acceleration", "Controls.Vehicle.ToggleAcceleration"
        )
        self.bool_control(
            controls, 2, "Invert gamepad aim", "Gamepad.InvertAim"
        )
        self.bool_control(
            controls, 3, "Gamepad rumble", "Gamepad.RumbleEnabled"
        )
        self.spin_control(
            controls, 4, "Gamepad sensitivity", "Gamepad.Sensitivity", 0.0, 1.0, 0.01
        )

        libretro = self.section(tab, "Libretro", 5)
        self.bool_control(
            libretro, 0, "Auto Save State", "Libretro.AutoSaveState"
        )
        self.spin_control(
            libretro,
            1,
            "Resolution scale (raw value)",
            "Libretro.ResolutionScale",
            0,
            8,
            1,
        )
        ttk.Label(
            libretro,
            text="Raw values are shown exactly as stored by Tower Unite; the tool does not invent enum labels.",
            foreground="#666",
            wraplength=760,
            justify="left",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def _build_graphics_tab(self):
        tab = self.create_scrollable_tab("Graphics")

        gfx = self.section(tab, "Resolution & rendering", 0)
        self.spin_control(gfx, 0, "FOV", "Graphics.FOV", 60, 140, 1)
        self.spin_control(
            gfx, 1, "Gamma", "Graphics.Gamma", 1.0, 4.0, 0.05
        )
        self.spin_control(
            gfx, 2, "Resolution scale (%)",
            "Graphics.ResolutionScale", 25, 200, 1
        )
        self.spin_control(
            gfx, 3, "Media resolution",
            "Graphics.MediaResolution", 240, 4320, 120
        )
        self.spin_control(
            gfx, 4, "Mirror resolution",
            "Graphics.MirrorResolution", 0.10, 2.00, 0.05
        )
        self.spin_control(
            gfx, 5, "Anti-aliasing mode (raw value)",
            "Settings.AAMode", 0, 4, 1
        )
        self.spin_control(
            gfx, 6, "Ocean quality (raw value)",
            "Graphics.OceanQuality", 0, 4, 1
        )
        self.spin_control(
            gfx, 7, "High quality shaders",
            "Graphics.HighQualityShaders", 0, 2, 1
        )
        self.spin_control(
            gfx, 8, "High quality shaders 2 (raw value)",
            "Graphics.HighQualityShaders2", 0, 4, 1
        )
        self.spin_control(
            gfx, 9, "Icon scale (raw value)",
            "Graphics.IconScale", 0, 4, 1
        )
        self.spin_control(
            gfx, 10, "Water simulation (raw value)",
            "Graphics.WaterSimulation", 0, 4, 1
        )

        visual = self.section(tab, "Visual effects", 1)
        self.bool_control(
            visual, 0, "Display FPS", "Graphics.DisplayFPS"
        )
        self.bool_control(
            visual, 1, "Weather particles",
            "Graphics.EnableWeatherParticles"
        )
        self.bool_control(
            visual, 2, "Weather scenery",
            "Graphics.EnableWeatherScenery"
        )
        self.bool_control(
            visual, 3, "Media dynamic lights",
            "Graphics.ShowMediaDynamicLights"
        )
        self.bool_control(
            visual, 4, "Ambient occlusion", "Graphics.AOEnabled"
        )
        self.bool_control(
            visual, 5, "Decals", "Graphics.DecalsEnabled"
        )
        self.bool_control(
            visual, 6, "Gun flash", "Graphics.GunFlashEnabled"
        )
        self.bool_control(
            visual, 7, "Placeable dynamic lights",
            "Graphics.PlaceableDynamicLights"
        )
        self.bool_control(
            visual, 8, "Color-blind mode", "General.ColorBlindMode"
        )
        self.bool_control(
            visual, 9, "Enable player fade", "Lobby.EnablePlayerFade"
        )
        self.spin_control(
            visual, 10, "Player fade amount",
            "Lobby.PlayerFadeAmount", 0.0, 1.0, 0.05
        )
        self.spin_control(
            visual, 11, "Nightclub brightness",
            "Nightclub.Brightness", 0.0, 2.0, 0.05
        )

        cam = self.section(tab, "Camera", 2)
        self.spin_control(
            cam, 0, "View bob", "Camera.ViewBob", 0.0, 2.0, 0.05
        )
        self.bool_control(
            cam, 1, "View bob in Plaza", "Camera.ViewBobPlaza"
        )

    def _build_sound_tab(self):
        tab = self.create_scrollable_tab("Sound")

        volumes = self.section(tab, "Volumes", 0)
        volumes.columnconfigure(1, weight=1)
        for i, (label, key) in enumerate(VOLUME_KEYS):
            self.volume_control(volumes, i, label, key)

        groups = self.section(tab, "Sound groups", 1)
        ttk.Label(
            groups,
            text="Quickly adjust related volume sliders together.",
            foreground="#666",
        ).grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 6))
        sound_buttons = [
            ("All 100%", "all100"),
            ("All 50%", "all50"),
            ("Mute all", "mute"),
            ("Mute music + media", "media_off"),
            ("Mute voice", "voice_off"),
            ("Restore loaded", "restore"),
        ]
        for i, (label, mode) in enumerate(sound_buttons):
            ttk.Button(
                groups,
                text=label,
                command=lambda m=mode: self.apply_sound_group(m),
            ).grid(row=1, column=i, padx=(0 if i == 0 else 8, 0), sticky="w")

        toggles = self.section(tab, "Sound & voice options", 2)
        sound_toggles = [
            ("Enable voice chat", "Gameplay.EnableVoiceChat"),
            ("Enable chat sounds", "Gameplay.EnableChatSounds"),
            ("Enable Unit effects", "Gameplay.EnableUnitEffects"),
            ("Enable Unit effect sounds", "Gameplay.EnableUnitEffectSounds"),
            (
                "Enable achievement unlock sound",
                "Gameplay.EnableAchievementUnlockSound",
            ),
            ("Enable Workshop sound packs", "Workshop.EnableSoundPacks"),
            (
                "Workshop sound packs: friends only",
                "Workshop.EnableSoundPacksFriendsOnly",
            ),
            ("Allow media volume toggle", "Media.AllowVolumeToggle"),
        ]
        for i, (label, key) in enumerate(sound_toggles):
            self.bool_control(toggles, i, label, key)

    def _build_items_tab(self):
        tab = self.create_scrollable_tab("Items")

        text_hat = self.section(tab, "Text Hat", 0)

        self.text_hat_entry = self.text_control(
            text_hat, 0, "Text", "Item.TextHatText"
        )

        ttk.Label(text_hat, text="Text preset").grid(
            row=1, column=0, sticky="w", pady=4, padx=(0, 10)
        )

        preset_frame = ttk.Frame(text_hat)
        preset_frame.grid(row=1, column=1, sticky="ew", pady=4)
        preset_frame.columnconfigure(0, weight=1)

        self.text_hat_preset_combo = ttk.Combobox(
            preset_frame,
            textvariable=self.text_hat_preset_var,
            state="readonly",
        )
        self.text_hat_preset_combo.grid(
            row=0, column=0, sticky="ew"
        )
        self.text_hat_preset_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self.apply_text_hat_preset(),
        )

        ttk.Button(
            preset_frame,
            text="Save text as…",
            command=self.save_text_hat_preset,
        ).grid(row=0, column=1, padx=(8, 0))

        ttk.Button(
            preset_frame,
            text="Apply",
            command=self.apply_text_hat_preset,
        ).grid(row=0, column=2, padx=(8, 0))

        ttk.Button(
            preset_frame,
            text="Delete",
            command=self.delete_text_hat_preset,
        ).grid(row=0, column=3, padx=(8, 0))
        ttk.Button(
            preset_frame,
            text="Export…",
            command=self.export_selected_text_hat_preset,
        ).grid(row=0, column=4, padx=(8, 0))

        ttk.Label(
            text_hat,
            text=(
                "Text Hat presets store the Text Hat text and Text color "
                "(including Alpha / Game default). Legacy Mode and other settings are not changed."
            ),
            foreground="#666",
            wraplength=780,
            justify="left",
        ).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(0, 5)
        )

        random_frame = ttk.LabelFrame(
            text_hat,
            text="Random Text Hat",
            padding=(8, 6),
        )
        random_frame.grid(
            row=3,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(5, 8),
        )
        random_frame.columnconfigure(2, weight=1)

        random_monitor_toggle = ttk.Checkbutton(
            random_frame,
            text="Random preset after each Tower Unite session",
            variable=self.random_text_hat_enabled,
            command=self._toggle_random_text_hat_monitor,
        )
        random_monitor_toggle.grid(row=0, column=0, sticky="w")
        self.add_tooltip(
            random_monitor_toggle,
            "While enabled and AngelTune is open, AngelTune checks whether Tower Unite "
            "is running. After a detected session ends, it chooses a preset from the pool. "
            "When disabled, no process polling runs.",
        )

        randomize_now_button = ttk.Button(
            random_frame,
            text="Randomize now",
            command=self.randomize_text_hat_now,
        )
        randomize_now_button.grid(row=0, column=1, padx=(10, 0))
        self.add_tooltip(
            randomize_now_button,
            "Immediately chooses one eligible Text Hat preset and writes it to Game.ini. "
            "Tower Unite must be closed.",
        )

        choose_pool_button = ttk.Button(
            random_frame,
            text="Choose pool…",
            command=self.choose_text_hat_random_pool,
        )
        choose_pool_button.grid(row=0, column=2, padx=(10, 0))
        self.add_tooltip(
            choose_pool_button,
            "Choose which saved Text Hat presets are eligible for random selection.",
        )

        ttk.Label(
            random_frame,
            textvariable=self.random_text_hat_status,
            foreground="#666",
            wraplength=360,
            justify="left",
        ).grid(row=0, column=3, sticky="w", padx=(12, 0))
        ttk.Label(
            random_frame,
            textvariable=self.text_hat_pool_status,
            foreground="#666",
        ).grid(row=1, column=0, columnspan=4, sticky="w", pady=(4, 0))

        ttk.Label(
            random_frame,
            text=(
                "AngelTune only checks the Tower Unite process while this option is enabled "
                "and AngelTune is open. When disabled, no background monitor or polling runs."
            ),
            foreground="#666",
            wraplength=820,
            justify="left",
        ).grid(
            row=2,
            column=0,
            columnspan=4,
            sticky="w",
            pady=(5, 0),
        )

        ttk.Label(text_hat, text="Text symbols / emoticons").grid(
            row=4, column=0, sticky="w", pady=4, padx=(0, 10)
        )

        symbol_frame = ttk.Frame(text_hat)
        symbol_frame.grid(row=4, column=1, sticky="ew", pady=4)
        symbol_frame.columnconfigure(0, weight=1)

        self.text_hat_symbol_choice = tk.StringVar(
            value=TEXT_HAT_SYMBOLS[0][0]
        )
        self.text_hat_symbol_combo = ttk.Combobox(
            symbol_frame,
            textvariable=self.text_hat_symbol_choice,
            values=[label for label, _symbol in TEXT_HAT_SYMBOLS],
            state="readonly",
            width=28,
        )
        self.text_hat_symbol_combo.grid(row=0, column=0, sticky="ew")

        ttk.Button(
            symbol_frame,
            text="Insert",
            command=self.insert_text_hat_symbol,
        ).grid(row=0, column=1, padx=(8, 0))

        quick = ttk.Frame(text_hat)
        quick.grid(row=5, column=1, sticky="w", pady=(0, 5))
        ttk.Label(quick, text="Quick:").pack(side="left", padx=(0, 5))
        for symbol in ["♡", "♥", "★", "✦", "♪", ":3"]:
            ttk.Button(
                quick,
                text=symbol,
                width=3,
                command=lambda s=symbol: self.insert_text_hat_symbol_value(s),
            ).pack(side="left", padx=(0, 4))

        ttk.Label(
            text_hat,
            text=(
                "Symbols are inserted at the current cursor position. "
                "Rendering depends on the font used by Tower Unite; unsupported "
                "characters may appear as a missing-glyph box."
            ),
            foreground="#666",
            wraplength=760,
            justify="left",
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(2, 5))

        self.bool_control(
            text_hat, 7, "Legacy mode", "Item.TextHatLegacyMode"
        )

        text_hat_color = ColorRow(
            text_hat, "Text color", "Item.TextHatColor"
        )
        text_hat_color.grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=4
        )
        self.color_rows["Item.TextHatColor"] = text_hat_color
        self.register_search(
            "Text Hat color",
            "Item.TextHatColor",
            text_hat_color.frame,
        )
        self.register_search(
            "Text Hat symbols",
            "Item.TextHatText",
            self.text_hat_symbol_combo,
        )
        self.register_search(
            "Text Hat preset",
            "Item.TextHatText",
            self.text_hat_preset_combo,
        )
        self.register_search(
            "Random Text Hat",
            "Item.TextHatText",
            random_frame,
        )

        self.refresh_text_hat_preset_list()

        colors = self.section(tab, "Item colors", 1)
        ttk.Button(
            colors,
            text="Use game defaults for all colors",
            command=self.reset_all_colors_to_game_default,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        row_num = 1
        for label, key in ITEM_COLOR_KEYS.items():
            if key == "Item.TextHatColor":
                continue
            row = ColorRow(colors, label, key)
            row.grid(
                row=row_num,
                column=0,
                columnspan=2,
                sticky="ew",
                pady=4,
            )
            self.color_rows[key] = row
            self.register_search(label, key, row.frame)
            row_num += 1

        ttk.Label(
            colors,
            text=(
                "Only color values that already exist in your Game.ini "
                "are written back."
            ),
            wraplength=760,
            justify="left",
        ).grid(
            row=row_num,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(8, 0),
        )

        game_mode_colors = self.section(tab, "Game mode colors", 2)
        ttk.Label(
            game_mode_colors,
            text=(
                "Direct color values used by specific game modes. "
                "These work with the same picker, HEX and preset system as the other colors."
            ),
            foreground="#666",
            wraplength=780,
            justify="left",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        game_mode_color_keys = [
            ("Accelerate cart color", "Accelerate.CartColor"),
            ("Ball Race color", "BallRace.Color"),
        ]
        for i, (label, key) in enumerate(game_mode_color_keys, start=1):
            row = ColorRow(game_mode_colors, label, key)
            row.grid(
                row=i,
                column=0,
                columnspan=2,
                sticky="ew",
                pady=4,
            )
            self.color_rows[key] = row
            self.register_search(label, key, row.frame)

    def insert_text_hat_symbol(self):
        label = self.text_hat_symbol_choice.get()
        symbol = TEXT_HAT_SYMBOL_MAP.get(label)
        if symbol:
            self.insert_text_hat_symbol_value(symbol)

    def insert_text_hat_symbol_value(self, symbol):
        var = self.vars.get("Item.TextHatText")
        if var is None or not hasattr(self, "text_hat_entry"):
            return

        current = var.get()
        try:
            cursor = self.text_hat_entry.index(tk.INSERT)
        except Exception:
            cursor = len(current)

        cursor = max(0, min(len(current), int(cursor)))
        updated = current[:cursor] + symbol + current[cursor:]
        var.set(updated)

        try:
            self.text_hat_entry.focus_set()
            self.text_hat_entry.icursor(cursor + len(symbol))
        except Exception:
            pass

        self.status.set(f'Inserted "{symbol}" into Text Hat text.')

    def _build_gameplay_tab(self):
        tab = self.create_scrollable_tab("Gameplay")

        chat = self.section(tab, "Chat", 0)
        chat_toggles = [
            ("Enable Global Chat", "Chat.EnableGlobalChat"),
            ("Enable Global Chat in games", "Chat.EnableGlobalChatGames"),
            ("Show local messages in Global Chat", "Chat.DisplayLocalMessagesInGlobal"),
            ("Show game messages in Global Chat", "Chat.DisplayGamesInGlobal"),
            ("Show Global messages in Local Chat", "Chat.DisplayGlobalMessagesInLocal"),
            ("Enable direct messages", "Chat.EnableDM"),
            ("Enable emojis", "Chat.EnableEmojis"),
            ("Enable URLs", "Chat.EnableURLs"),
            ("Enable sending awards", "Chat.EnableSendingAwards"),
            ("Enable game-create messages", "Chat.EnableSendingGameCreate"),
            ("Show timestamps", "Chat.EnableTimestamps"),
            ("Show location arrows", "Chat.EnableLocationArrows"),
        ]
        for i, (label, key) in enumerate(chat_toggles):
            self.bool_control(chat, i, label, key)
        self.spin_control(
            chat, len(chat_toggles), "Chat width", "Chat.Width", 250, 1400, 10
        )

        regions = self.section(tab, "Chat region filters", 1)
        ttk.Label(
            regions,
            text=(
                "These four switches edit Chat.RegionFilters exactly "
                "as stored by Tower Unite."
            ),
        ).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6)
        )
        region_row = ttk.Frame(regions)
        region_row.grid(
            row=1, column=0, columnspan=2, sticky="w"
        )
        labels = [
            ("US", "REGION_US"),
            ("EU", "REGION_EU"),
            ("APAC", "REGION_APAC"),
            ("AU", "REGION_AU"),
        ]
        for label, key in labels:
            check = ttk.Checkbutton(
                region_row,
                text=label,
                variable=self.region_vars[key],
            )
            check.pack(side="left", padx=(0, 18), pady=3)
            self.register_search(
                f"Chat region: {label}", "Chat.RegionFilters", check
            )

        movement = self.section(tab, "Movement", 2)
        self.bool_control(
            movement, 0, "Toggle sprint", "Controls.ToggleSprint"
        )
        self.bool_control(
            movement, 1, "Toggle walk", "Controls.ToggleWalk"
        )
        self.bool_control(
            movement, 2, "Toggle crouch", "Controls.ToggleCrouch"
        )

        emotes = self.section(tab, "Emote shortcuts", 3)
        ttk.Label(
            emotes, text="Comma-separated emote shortcut IDs"
        ).grid(row=0, column=0, columnspan=3, sticky="w")

        self.emotes = tk.StringVar()
        self.vars["Lobby.EmoteShortcuts"] = self.emotes
        emote_entry = ttk.Entry(emotes, textvariable=self.emotes)
        emote_entry.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(5, 6),
        )
        emotes.columnconfigure(0, weight=1)
        self.register_search(
            "Emote shortcuts", "Lobby.EmoteShortcuts", emote_entry
        )

        ttk.Label(
            emotes,
            textvariable=self.emote_observed_text,
            foreground="#555",
            wraplength=820,
            justify="left",
        ).grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(0, 5)
        )

        ttk.Label(
            emotes, text="Insert a verified / observed shortcut ID:"
        ).grid(row=3, column=0, sticky="w", pady=3)

        self.emote_id_combo = ttk.Combobox(
            emotes,
            textvariable=self.emote_id_choice,
            values=sorted(self.known_emote_ids, key=str.lower),
            state="readonly",
            width=24,
        )
        self.emote_id_combo.grid(row=3, column=1, sticky="w", pady=3)
        if self.emote_id_combo["values"]:
            self.emote_id_combo.current(0)

        ttk.Button(
            emotes,
            text="Add",
            command=self.add_verified_emote_id,
        ).grid(row=3, column=2, sticky="w", padx=(8, 0), pady=3)

        ttk.Label(
            emotes,
            text="Known Tower Unite player-emote names:",
            font=self._ui_font(9, "bold"),
        ).grid(row=4, column=0, columnspan=3, sticky="w", pady=(10, 4))

        emote_names_frame = ttk.Frame(emotes)
        emote_names_frame.grid(
            row=5, column=0, columnspan=3, sticky="ew"
        )
        emote_names_frame.columnconfigure(0, weight=1)

        self.emote_names_text = tk.Text(
            emote_names_frame,
            height=8,
            wrap="word",
            takefocus=False,
        )
        self.emote_names_text.grid(row=0, column=0, sticky="ew")
        emote_names_scroll = ttk.Scrollbar(
            emote_names_frame,
            orient="vertical",
            command=self.emote_names_text.yview,
        )
        emote_names_scroll.grid(row=0, column=1, sticky="ns")
        self.emote_names_text.configure(
            yscrollcommand=emote_names_scroll.set
        )

        lines = []
        for category, names in EMOTE_DISPLAY_NAMES.items():
            lines.append(f"{category}: " + ", ".join(names))
        self.emote_names_text.insert("1.0", "\n\n".join(lines))
        self.emote_names_text.configure(state="disabled")

        ttk.Label(
            emotes,
            text=(
                "Important: the list above contains valid in-game emote display names. "
                "Tower Unite stores shortcut tokens in Game.ini, and the exact token is "
                "not publicly documented for every emote. The editor therefore only "
                "auto-inserts IDs that were verified or observed in your Game.ini. "
                "Bind another emote in-game and press Reload both to learn its exact ID."
            ),
            foreground="#666",
            wraplength=820,
            justify="left",
        ).grid(
            row=6,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(7, 0),
        )

    def _refresh_emote_id_reference(self):
        current = self.values.get("Lobby.EmoteShortcuts", "")
        observed = [
            item.strip()
            for item in current.split(",")
            if item.strip()
        ]
        self.known_emote_ids.update(observed)

        values = sorted(self.known_emote_ids, key=str.lower)
        if hasattr(self, "emote_id_combo"):
            self.emote_id_combo["values"] = values
            if values and self.emote_id_choice.get() not in values:
                self.emote_id_choice.set(values[0])

        if observed:
            self.emote_observed_text.set(
                "Observed shortcut IDs in loaded Game.ini: "
                + ", ".join(observed)
                + "  |  Known verified IDs: "
                + ", ".join(values)
            )
        else:
            self.emote_observed_text.set(
                "Known verified shortcut IDs: " + ", ".join(values)
            )

    def add_verified_emote_id(self):
        token = self.emote_id_choice.get().strip()
        if not token:
            return

        current = [
            item.strip()
            for item in self.emotes.get().split(",")
            if item.strip()
        ]

        if token in current:
            self.status.set(f'Emote shortcut "{token}" is already in the list.')
            return

        # Tower Unite's emote menu exposes hotkeys 1-9.
        if len(current) >= 9:
            messagebox.showwarning(
                APP_NAME,
                "Tower Unite provides nine emote shortcut slots (1-9).\n\n"
                "Remove one existing shortcut before adding another."
            )
            return

        current.append(token)
        self.emotes.set(",".join(current))
        self.status.set(
            f'Added verified emote shortcut ID "{token}". Save changes to write it.'
        )

    def _build_workshop_canvas_tab(self):
        tab = self.create_scrollable_tab("Workshop")

        workshop = self.section(tab, "Workshop", 0)
        workshop_toggles = [
            ("Enable Workshop", "Workshop.Enabled"),
            ("Enable player models", "Workshop.EnablePlayerModels"),
            ("Enable polygon limits", "Workshop.EnablePolyLimits"),
            ("Enable Workshop in Game Worlds", "Workshop.EnabledForGameWorlds"),
            ("Draw Workshop shadows", "Workshop.DrawShadows"),
            ("Enable Workshop for SDNL", "Workshop.EnabledForSDNL"),
        ]
        for i, (label, key) in enumerate(workshop_toggles):
            self.bool_control(workshop, i, label, key)
        self.spin_control(
            workshop,
            len(workshop_toggles),
            "Workshop cache limit",
            "Workshop.CacheLimit",
            0,
            10000,
            50,
        )

        canvas = self.section(tab, "Canvas / Media cache", 1)
        self.bool_control(
            canvas, 0, "Enable Canvas disk cache", "Canvas.DiskCacheEnabled"
        )
        self.bool_control(
            canvas, 1, "Canvas disk cache: friends only", "Canvas.DiskCacheFriendsOnly"
        )
        self.bool_control(
            canvas, 2, "Allow only listed image hosts", "Canvas.AllowedImageHostOnly"
        )
        self.spin_control(
            canvas, 3, "Canvas disk cache limit", "Canvas.DiskCacheLimit", 0, 10000, 50
        )
        self.spin_control(
            canvas, 4, "Canvas safety level (raw value)", "Canvas.SafetyLevel", 0, 5, 1
        )
        ttk.Label(
            canvas,
            text="Allowed image hosts remain visible under Info. The safety level is kept as a raw stored value.",
            foreground="#666",
            wraplength=760,
            justify="left",
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def _build_condo_tab(self):
        tab = self.create_scrollable_tab("Condo")

        condo = self.section(tab, "Condo permissions", 0)
        controls = [
            ("Connect to Lobby Chat", "Condo.ConnectToLobbyChat"),
            ("Allow doorbell", "Condo.AllowDoorbell"),
            ("Allow consume edibles", "Condo.AllowConsumeEdibles"),
            ("Allow weapons", "Condo.AllowWeapons"),
            ("Allow weapon projectiles", "Condo.AllowWeaponProjectiles"),
            ("Allow melee", "Condo.AllowMelee"),
            ("Allow fall damage", "Condo.AllowFallDamage"),
            ("Allow RC vehicles", "Condo.AllowRCVehicles"),
            ("Allow light switches", "Condo.AllowLightSwitchUse"),
            ("Allow instruments", "Condo.AllowInstrumentUse"),
            ("Allow laser pointer", "Condo.AllowLaserPointerUse"),
            ("Allow Magic Trampoline", "Condo.AllowMagicTrampolineUse"),
            ("Allow jetpack", "Condo.AllowJetpackUse"),
            ("Allow potions", "Condo.AllowPotionUse"),
            ("Allow speed items", "Condo.AllowSpeedUse"),
            ("Allow flashlight", "Condo.AllowFlashlightUse"),
            ("Allow Gravboots", "Condo.AllowGravbootUse"),
            ("Allow Comment Box use", "Condo.AllowCommentBoxUse"),
            ("Allow rocket jump", "Condo.AllowRocketJumpUse"),
            ("Allow milestone item use", "Condo.AllowMilestoneUse"),
            ("Moderation opt-in", "Condo.ModerationOptIn"),
            ("Enable Condo backups", "Condo.EnableBackups"),
        ]
        for i, (label, key) in enumerate(controls):
            self.bool_control(condo, i, label, key)

        self.spin_control(
            condo,
            len(controls),
            "Maximum Condo backups (0 = game-defined/unlimited behavior)",
            "Condo.MaxBackups",
            0,
            500,
            1,
        )

    def _build_privacy_content_tab(self):
        tab = self.create_scrollable_tab("Privacy")

        parental = self.section(tab, "Content controls", 0)
        controls = [
            ("Disable media players", "ParentalControl.DisableMediaPlayer"),
            ("Disable gore", "ParentalControl.DisableGore"),
            ("Disable chat", "ParentalControl.DisableChat"),
            ("Disable profanity filter", "ParentalControl.DisableProfanityFilter"),
            ("Show NSFW Condo content", "ParentalControl.Condo.ShowNSFW"),
        ]
        for i, (label, key) in enumerate(controls):
            self.bool_control(parental, i, label, key)

        ttk.Label(
            parental,
            text=(
                "These are the exact boolean values already present in Game.ini. "
                "The 'Disable profanity filter' checkbox follows the config key literally: "
                "checked means the profanity filter is disabled."
            ),
            foreground="#666",
            wraplength=800,
            justify="left",
        ).grid(
            row=len(controls),
            column=0,
            columnspan=2,
            sticky="w",
            pady=(8, 0),
        )

        canvas = self.section(tab, "Canvas content", 1)
        self.bool_control(
            canvas,
            0,
            "Enable Canvas Quick UI",
            "ParentalControl.Canvas.EnableQuickUI",
        )
        self.bool_control(
            canvas,
            1,
            "Enable animated Canvas content",
            "ParentalControl.Canvas.EnableAnimated",
        )

        ttk.Label(
            canvas,
            text=(
                "These options expose the existing Canvas content-control flags. "
                "They do not change the allowed image-host list."
            ),
            foreground="#666",
            wraplength=800,
            justify="left",
        ).grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(8, 0),
        )

    def _build_profile_tab(self):
        tab = self.create_scrollable_tab("Info")

        supporter = self.section(tab, "Supporter tag display", 0)
        self.bool_control(
            supporter,
            0,
            "Hide my supporter tags",
            "Profile.HideMySupporterTags",
        )
        self.bool_control(
            supporter,
            1,
            "Collapse supporter tags",
            "Profile.CollapseSupporterTags",
        )
        ttk.Label(
            supporter,
            text=(
                "These options only control how supporter tags are displayed; "
                "they do not change your supporter status."
            ),
            foreground="#666",
            wraplength=780,
            justify="left",
        ).grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(6, 0),
        )

        info = self.section(tab, "Current profile IDs (read-only)", 1)
        self.profile_labels = {}
        profile_keys = [
            "Profile.Background",
            "Profile.Effects",
            "Profile.AvatarFrame",
            "Profile.ChatStyle",
            "Profile.Spray",
            "Profile.Flashlight",
        ]
        for i, key in enumerate(profile_keys):
            ttk.Label(info, text=key).grid(
                row=i, column=0, sticky="nw", pady=3, padx=(0, 10)
            )
            var = tk.StringVar(value="-")
            self.profile_labels[key] = var
            ent = ttk.Entry(info, textvariable=var, state="readonly")
            ent.grid(row=i, column=1, sticky="ew", pady=3)
            self.register_search(key, key, ent)
        info.columnconfigure(1, weight=1)

        host_box = self.section(
            tab, "Allowed image hosts (read-only)", 2
        )
        self.image_host_count = tk.StringVar(value="0 hosts")
        ttk.Label(
            host_box, textvariable=self.image_host_count
        ).grid(row=0, column=0, sticky="w", pady=(0, 5))

        host_frame = ttk.Frame(host_box)
        host_frame.grid(row=1, column=0, sticky="ew")
        host_frame.columnconfigure(0, weight=1)
        self.image_hosts_list = tk.Listbox(host_frame, height=6)
        self.image_hosts_list.grid(row=0, column=0, sticky="ew")
        sb = ttk.Scrollbar(
            host_frame,
            orient="vertical",
            command=self.image_hosts_list.yview,
        )
        sb.grid(row=0, column=1, sticky="ns")
        self.image_hosts_list.configure(yscrollcommand=sb.set)
        host_box.columnconfigure(0, weight=1)
        self.register_search(
            "Allowed image hosts",
            "Canvas.AllowedImageHosts",
            self.image_hosts_list,
        )

        hint = self.section(tab, "Seasonal progress", 3)
        ttk.Label(hint, text="Christmas and Halloween progress are now in Events.",
                  style="Muted.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10))
        ttk.Button(hint, text="Open Events", command=lambda: self._select_tab_by_name("Events")).grid(
            row=0, column=1, sticky="w")

    def _build_events_tab(self):
        tab = self.create_scrollable_tab("Events")
        self.event_panels = {}
        self.hidden_events = set()
        self.event_stamp = tk.StringVar(value="Waiting for Game.ini")
        quest_box = self.section(
            tab, "Seasonal progress (read-only)", 0
        )
        toolbar = ttk.Frame(quest_box)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        toolbar.columnconfigure(0, weight=1)
        ttk.Label(toolbar, textvariable=self.event_stamp, style="Muted.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Button(toolbar, text="Refresh events", command=self._read_events_only).grid(row=0, column=1)

        def panel(key, title, row, collapsed=False):
            header = ttk.Frame(quest_box)
            header.grid(row=row, column=0, sticky="ew", pady=(2, 4))
            header.columnconfigure(1, weight=1)
            ttk.Label(header, text=title, font=self._ui_font(11, "bold")).grid(
                row=0, column=0, sticky="w", padx=(0, 12))
            count = tk.StringVar(value="")
            ttk.Label(header, textvariable=count, style="Muted.TLabel").grid(row=0, column=1, sticky="w")
            button = ttk.Button(header, text="Hide", width=14,
                                command=lambda: self._toggle_event_panel(key))
            button.grid(row=0, column=2, sticky="e")
            body = ttk.Frame(quest_box, padding=(0, 4, 0, 6))
            body.grid(row=row + 1, column=0, sticky="ew", pady=(0, 8))
            self.event_panels[key] = (body, button, count)
            if collapsed:
                self._toggle_event_panel(key)
            return body

        christmas_box = panel("Christmas", "Christmas", 1)
        christmas_box.columnconfigure(0, weight=1)
        self.christmas_summary = tk.StringVar(value="Load Game.ini to see Christmas progress.")
        self.christmas_heading = ttk.Label(
            christmas_box, textvariable=self.christmas_summary,
            font=self._ui_font(10, "bold"), wraplength=760, justify="left",
        )
        self.christmas_heading.grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.christmas_total_bar = ttk.Progressbar(
            christmas_box, maximum=100, style="Angel.Horizontal.TProgressbar"
        )
        self.christmas_total_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.christmas_total_bar.grid_remove()
        cards = ttk.Frame(christmas_box)
        cards.grid(row=2, column=0, sticky="ew")
        self.christmas_widgets = []
        for col, (name, label, target) in enumerate(CHRISTMAS_QUESTS):
            cards.columnconfigure(col, weight=1, uniform="holiday")
            frame = ttk.LabelFrame(cards, text=label, padding=8)
            frame.grid(row=0, column=col, sticky="nsew", padx=(6 if col else 0, 0))
            value = tk.StringVar(value="—")
            detail = tk.StringVar(value="Waiting for Game.ini")
            ttk.Label(frame, textvariable=value, font=self._ui_font(10, "bold")).pack(anchor="w")
            bar = ttk.Progressbar(frame, maximum=target, style="Angel.Horizontal.TProgressbar")
            bar.pack(fill="x", pady=(5, 4))
            ttk.Label(frame, textvariable=detail, style="Muted.TLabel", wraplength=215,
                      justify="left").pack(anchor="w")
            self.christmas_widgets.append((value, detail, bar))
            self.register_search(f"Christmas {label}", "Lobby.QuestProgress", frame)
        event_browser = panel("Details", "Event Browser", 5, collapsed=True)
        event_browser.columnconfigure(1, weight=1)

        ttk.Label(event_browser, text="Event").grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.event_browser_combo = ttk.Combobox(
            event_browser,
            textvariable=self.event_browser_choice,
            state="readonly",
            values=["Christmas", "Halloween"],
        )
        self.event_browser_combo.grid(row=0, column=1, sticky="ew")
        self.event_browser_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._refresh_event_browser_view(),
        )

        ttk.Label(
            event_browser,
            textvariable=self.event_browser_summary,
            font=self._ui_font(9, "bold"),
            wraplength=760,
            justify="left",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(7, 4))

        self.event_browser_progress = ttk.Progressbar(
            event_browser,
            maximum=100,
            value=0,
            style="Angel.Horizontal.TProgressbar",
        )
        self.event_browser_progress.grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(0, 7)
        )

        self.event_browser_text = tk.Text(
            event_browser,
            height=8, width=1,
            wrap="word",
        )
        self.event_browser_text.grid(
            row=3, column=0, columnspan=2, sticky="ew"
        )
        scroll = ttk.Scrollbar(event_browser, orient="vertical", command=self.event_browser_text.yview)
        scroll.grid(row=3, column=2, sticky="ns")
        self.event_browser_text.configure(state="disabled", yscrollcommand=scroll.set)
        self.register_search("Event Browser - saved quest IDs", "Lobby.QuestProgress",
                             self.event_browser_text)

        halloween_box = panel("Halloween", "Halloween", 3)
        halloween_box.columnconfigure(0, weight=1)

        self.quest_summary = tk.StringVar(
            value="Load Game.ini to show Halloween progress."
        )
        ttk.Label(
            halloween_box,
            textvariable=self.quest_summary,
            font=self._ui_font(10, "bold"), wraplength=760, justify="left",
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        ttk.Label(
            halloween_box,
            textvariable=self.halloween_completion_var,
            style="HomeCardValue.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(0, 4))

        self.halloween_completion_bar = ttk.Progressbar(
            halloween_box,
            maximum=100,
            value=0,
            style="Angel.Horizontal.TProgressbar",
        )
        self.halloween_completion_bar.grid(
            row=2, column=0, sticky="ew", pady=(0, 8)
        )

        self.quest_progress_vars = {
            "characters": tk.StringVar(value="Characters: 0 / 10"),
            "bones": tk.StringVar(value="Bones: 0 / 10"),
            "puppy": tk.StringVar(value="Puppy: 0 / 1"),
            "lanterns": tk.StringVar(value=f"Jack-o'-lanterns: 0 / {HALLOWEEN_LANTERN_TOTAL}"),
        }
        progress_frame = ttk.Frame(halloween_box)
        progress_frame.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        for c in range(3):
            progress_frame.columnconfigure(c, weight=1)

        self.quest_progress_bars = {}
        for col, (key, maximum) in enumerate([
            ("characters", HALLOWEEN_CHARACTER_TOTAL),
            ("bones", HALLOWEEN_BONES_TOTAL),
            ("puppy", HALLOWEEN_PUPPY_TOTAL),
            ("lanterns", HALLOWEEN_LANTERN_TOTAL),
        ]):
            card = ttk.LabelFrame(progress_frame, padding=8)
            if key == "lanterns":
                card.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0))
                self.register_search("Halloween Jack-o'-lanterns", "Lobby.QuestProgress", card)
            else:
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
            ttk.Label(
                card,
                textvariable=self.quest_progress_vars[key],
                font=self._ui_font(9, "bold"),
            ).pack(anchor="w")
            bar = ttk.Progressbar(
                card,
                maximum=maximum,
                value=0,
                style="Angel.Horizontal.TProgressbar",
            )
            bar.pack(fill="x", pady=(6, 0))
            self.quest_progress_bars[key] = bar

        details = ttk.Frame(halloween_box)
        details.grid(row=4, column=0, sticky="ew")
        details.columnconfigure(0, weight=1)
        self.quest_text = tk.Text(details, height=4, width=1, wrap="word")
        self.quest_text.grid(row=0, column=0, sticky="ew")
        scroll = ttk.Scrollbar(details, orient="vertical", command=self.quest_text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.quest_text.configure(state="disabled", yscrollcommand=scroll.set)

        quest_box.columnconfigure(0, weight=1)
        quest_box.columnconfigure(1, weight=0)
        self.register_search(
            "Halloween event progress",
            "Lobby.QuestProgress",
            self.quest_text,
        )
        self.register_search("Christmas event progress", "Lobby.QuestProgress",
                             self.christmas_heading)

        hint = self.section(tab, "How progress works", 1)
        ttk.Label(
            hint,
            text=(
                "Christmas tracks 66 items across 25 snow pal hats, 32 presents and 9 reindeer.\n"
                "Halloween tracks 152 items across 10 characters, 10 bones, 1 puppy and 131 Jack-o'-lanterns. "
                "Treasure appears separately in the quest details.\n\n"
                "Green bars show all items collected. A check mark means the quest is complete in Game.ini. "
                "Show Details reveals the saved IDs. Refresh events reads only the saved progress and keeps your "
                "unsaved editor changes. Reload from disk updates all settings."
            ),
            wraplength=760,
            justify="left",
        ).grid(row=0, column=0, sticky="w")


    def _build_discovery_tab(self):
        tab = self.create_scrollable_tab("Discovery")

        mode = self.section(tab, "Developer / discovery mode", 0)
        developer_toggle = ttk.Checkbutton(
            mode,
            text="Enable developer / discovery mode",
            variable=self.developer_mode,
            command=self._toggle_developer_mode,
        )
        developer_toggle.grid(row=0, column=0, sticky="w")
        self.add_tooltip(
            developer_toggle,
            "Shows config keys AngelTune does not currently recognize. It is read-only and does not edit unknown values.",
        )
        ttk.Label(
            mode,
            text=(
                "Discovery mode is intended for finding new or changed Tower Unite config keys. "
                "Unknown does not mean unsafe or invalid."
            ),
            style="Muted.TLabel",
            wraplength=900,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        compat = self.section(tab, "Config compatibility check", 1)
        compat.columnconfigure(0, weight=1)
        ttk.Label(
            compat,
            textvariable=self.compatibility_status_var,
            wraplength=820,
            justify="left",
        ).grid(row=0, column=0, sticky="w")
        ttk.Button(
            compat,
            text="Run compatibility check",
            command=lambda: self.run_compatibility_check(show_dialog=True),
        ).grid(row=1, column=0, sticky="w", pady=(8, 0))

        unknown = self.section(tab, "Unknown keys explorer (read-only)", 2)
        unknown.columnconfigure(0, weight=1)
        ttk.Label(
            unknown,
            textvariable=self.discovery_summary_var,
            style="Muted.TLabel",
            wraplength=880,
            justify="left",
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.unknown_keys_tree = ttk.Treeview(
            unknown,
            columns=("source", "key", "status"),
            show="headings",
            height=16,
        )
        self.unknown_keys_tree.heading("source", text="File")
        self.unknown_keys_tree.heading("key", text="Unknown key")
        self.unknown_keys_tree.heading("status", text="Discovery")
        self.unknown_keys_tree.column("source", width=180, anchor="w")
        self.unknown_keys_tree.column("key", width=600, anchor="w")
        self.unknown_keys_tree.column("status", width=100, anchor="w")
        self.unknown_keys_tree.grid(row=1, column=0, columnspan=3, sticky="ew")

        ttk.Button(
            unknown,
            text="Refresh",
            command=self._refresh_unknown_keys_explorer,
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Button(
            unknown,
            text="Copy selected key",
            command=self.copy_selected_unknown_key,
        ).grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(8, 0))
        ttk.Button(
            unknown,
            text="Mark current set as seen",
            command=self.mark_unknown_keys_seen,
        ).grid(row=2, column=2, sticky="w", padx=(8, 0), pady=(8, 0))

    def _build_advanced_tab(self):
        tab = self.create_scrollable_tab("Advanced")

        editable = self.section(tab, "Additional GameUserSettings (editable)", 0)
        experimental_badge = ttk.Label(
            editable,
            text="EXPERIMENTAL",
            style="Experimental.TLabel",
        )
        experimental_badge.grid(row=0, column=2, sticky="e", padx=(12, 0))
        self.add_tooltip(
            experimental_badge,
            "These settings map to advanced GameUserSettings.ini values. "
            "Tower Unite may rewrite them, and their behavior can vary between updates.",
        )
        ttk.Label(
            editable,
            text="These advanced values may be rewritten by Tower Unite.",
            style="Muted.TLabel",
        ).grid(row=1, column=2, rowspan=2, sticky="ne", padx=(12, 0))

        self.gus_bool_control(
            editable, 0, "Use desired screen height", "bUseDesiredScreenHeight"
        )
        self.gus_bool_control(
            editable, 1, "MOTD enabled", "bMotdEnabled"
        )
        self.gus_bool_control(
            editable, 2, "GameUserSettings voice enabled", "bVoiceEnabled"
        )
        self.gus_spin_control(
            editable, 3, "Window position X", "WindowPosX", -1, 10000, 1
        )
        self.gus_spin_control(
            editable, 4, "Window position Y", "WindowPosY", -1, 10000, 1
        )
        self.gus_spin_control(
            editable, 5, "Audio quality level (raw value)", "AudioQualityLevel", 0, 4, 1
        )
        self.gus_spin_control(
            editable, 6, "Desired screen width", "DesiredScreenWidth", 640, 7680, 1
        )
        self.gus_spin_control(
            editable, 7, "Desired screen height", "DesiredScreenHeight", 480, 4320, 1
        )
        ttk.Label(
            editable,
            text=(
                "These values already exist in your GameUserSettings.ini. "
                "Some are Unreal/Tower internal preferences and may be rewritten by the game."
            ),
            foreground="#666",
            wraplength=760,
            justify="left",
        ).grid(row=8, column=0, columnspan=2, sticky="w", pady=(4, 0))

        raw_game = self.section(tab, "Game.ini internals (read-only)", 1)
        self.advanced_game_labels = {}
        advanced_game_keys = [
            "General.News.LastUpdateSeen",
            "Lobby.DayNightMode",
            "Condo.DayNightMode",
            "Condo.JoinPermissions",
            "Dialogue.TextSpeed",
            "HUD.PlayerNames.DrawDistanceMultiplier",
            "Gamepad.ControllerStyle",
            "Gameplay.VomitStyle",
            "Lobby.PVPAllowed",
            "Workshop.PlayerModel",
            "Workshop.Accelerate.VehicleModel",
        ]
        for i, key in enumerate(advanced_game_keys):
            ttk.Label(raw_game, text=key).grid(
                row=i, column=0, sticky="w", padx=(0, 10), pady=3
            )
            var = tk.StringVar(value="-")
            self.advanced_game_labels[key] = var
            ent = ttk.Entry(raw_game, textvariable=var, state="readonly")
            ent.grid(row=i, column=1, sticky="ew", pady=3)
            self.register_search(key, key, ent)
        raw_game.columnconfigure(1, weight=1)

        raw_gus = self.section(tab, "GameUserSettings internals (read-only)", 2)
        self.advanced_gus_labels = {}
        advanced_gus_keys = [
            "TowerVersion",
            "Version",
            "LastUserConfirmedResolutionSizeX",
            "LastUserConfirmedResolutionSizeY",
            "LastConfirmedFullscreenMode",
            "PreferredFullscreenMode",
            "LastConfirmedAudioQualityLevel",
            "LastUserConfirmedDesiredScreenWidth",
            "LastUserConfirmedDesiredScreenHeight",
            "LastRecommendedScreenWidth",
            "LastRecommendedScreenHeight",
            "LastCPUBenchmarkResult",
            "LastGPUBenchmarkResult",
            "LastGPUBenchmarkMultiplier",
            "LastOpened",
        ]
        for i, key in enumerate(advanced_gus_keys):
            ttk.Label(raw_gus, text=key).grid(
                row=i, column=0, sticky="w", padx=(0, 10), pady=3
            )
            var = tk.StringVar(value="-")
            self.advanced_gus_labels[key] = var
            ent = ttk.Entry(raw_gus, textvariable=var, state="readonly")
            ent.grid(row=i, column=1, sticky="ew", pady=3)
            self.register_search(key, f"GameUserSettings:{key}", ent)
        raw_gus.columnconfigure(1, weight=1)

        notes = self.section(tab, "Intentionally not editable", 3)
        ttk.Label(
            notes,
            text=(
                "Quest progress, casino chips, arcade tokens, blocked-player data, "
                "per-player voice volumes, internal save/loadout structures, and similar "
                "progress/account state are intentionally not exposed as editable fields."
            ),
            wraplength=780,
            justify="left",
        ).grid(row=0, column=0, sticky="w")

    def reset_all_colors_to_game_default(self):
        for row in self.color_rows.values():
            row.set_game_default()
        self.status.set(
            "All exposed colors are marked to use Tower Unite's built-in defaults on Save."
        )

    # ------------------------------------------------------------- loading --
    def _toggle_event_panel(self, key):
        panel, button, _ = self.event_panels[key]
        if key in self.hidden_events:
            panel.grid()
            self.hidden_events.remove(key)
            button.configure(text="Hide Details" if key == "Details" else "Hide")
        else:
            panel.grid_remove()
            self.hidden_events.add(key)
            button.configure(text="Show Details" if key == "Details" else "Show")

    def _reveal_event_target(self, widget):
        for key in list(self.hidden_events):
            body = self.event_panels[key][0]
            if str(widget) == str(body) or str(widget).startswith(str(body) + "."):
                self._toggle_event_panel(key)

    def _read_events_only(self):
        path = self.loaded_path
        if not path or path != Path(self.path.get()).expanduser():
            self.status.set("Load the selected Game.ini first.")
            return
        try:
            text, _, _ = read_text_preserving(path)
        except (OSError, UnicodeError) as exc:
            self.event_stamp.set("Refresh failed · Previous results shown")
            self.status.set(f"Could not read event progress: {exc}")
            return
        self._refresh_events(parse_key_values(text))
        if text != self.original_text:
            self.status.set("Event view refreshed. Game.ini changed on disk. Reload before saving.")
        else:
            self.status.set("Event progress refreshed from Game.ini.")

    @staticmethod
    def _event_bar(bar, count, maximum):
        style = "Complete.Horizontal.TProgressbar" if count == maximum else "Angel.Horizontal.TProgressbar"
        bar.configure(style=style)
        bar.configure(value=count)

    def _refresh_christmas_card(self, quests):
        rows, summary, percent = christmas_progress(quests)
        self.christmas_summary.set(summary)
        self._event_bar(self.christmas_total_bar, percent or 0, 100)
        self.event_panels["Christmas"][2].set(
            f"{sum(row[4] for row in rows)} / {CHRISTMAS_TARGET}" if percent is not None else "—"
        )
        if percent is None:
            self.christmas_total_bar.grid_remove()
        else:
            self.christmas_total_bar.grid()
        for row, widgets in zip(rows, self.christmas_widgets):
            label, target, state, count, credit = row
            value, detail, bar = widgets
            self._event_bar(bar, min(credit, target), target)
            if not state:
                value.set("—")
                detail.set(f"No saved entry · {target} total")
            elif count > target:
                value.set(f"{count} saved IDs")
                detail.set(f"{state.title()} · Check target")
            elif state == "COMPLETED":
                value.set(f"{target} / {target}")
                detail.set("✓ Completed")
            else:
                value.set(f"{count} / {target}")
                remaining = f"{target - count} left" if count < target else "Target reached"
                detail.set(f"{state.replace('_', ' ').title()} · {remaining}")

    def _event_name_from_quest(self, quest_name):
        name = str(quest_name or "").strip()
        if not name:
            return "Other"
        match = re.match(r"([A-Za-z]+)(?:\d{4})?(?:\.|$)", name)
        if match:
            raw = match.group(1)
            if raw.lower() in {"holiday", "christmas", "xmas"}:
                return "Christmas"
            return raw[:1].upper() + raw[1:]
        token = name.split(".", 1)[0]
        token = re.sub(r"\d+$", "", token) or "Other"
        return token[:1].upper() + token[1:]

    def _populate_event_browser(self, quests):
        groups = {}
        for quest in quests:
            event_name = self._event_name_from_quest(quest.get("name", ""))
            groups.setdefault(event_name, []).append(quest)

        # Use the first available group on initial load. Preserve a manual selection on reload.
        first_load = not self.event_groups
        names = ["Christmas", "Halloween"]
        names.extend(sorted(set(groups) - set(names), key=str.casefold))
        for event in names:
            groups.setdefault(event, [])
        self.event_groups = groups
        self.event_browser_combo["values"] = names
        if first_load or self.event_browser_choice.get() not in names:
            self.event_browser_choice.set(next((n for n in names if groups[n]), names[0]))
        self._refresh_event_browser_view()

    def _refresh_event_browser_view(self):
        if not hasattr(self, "event_browser_text"):
            return

        event_name = self.event_browser_choice.get().strip() or "Halloween"
        quests = self.event_groups.get(event_name, [])

        total = len(quests)
        completed = sum(q["state"] == "COMPLETED" for q in quests)
        self.event_browser_summary.set(
            f"{event_name}  ·  {completed} / {total} saved quests completed"
            if total else f"{event_name}  ·  No saved quests"
        )
        self._event_bar(self.event_browser_progress, 100 * completed / total if total else 0, 100)
        if total:
            self.event_browser_progress.grid()
        else:
            self.event_browser_progress.grid_remove()

        lines = []
        for quest in quests:
            name = quest.get("name", "Unknown")
            state = quest.get("state", "UNKNOWN")
            ids = list(quest.get("progress_ids", []))
            lines.append(f"{name} - {state}")
            if ids:
                lines.append(f"Saved IDs ({len(ids)}): " + ", ".join(ids))
            lines.append("")

        if not lines:
            lines = [
                f"No {event_name} quest entries are currently present in Game.ini."
            ]

        self.event_browser_text.configure(state="normal")
        self.event_browser_text.delete("1.0", tk.END)
        self.event_browser_text.insert("1.0", "\n".join(lines).rstrip())
        self.event_browser_text.yview_moveto(0)
        self.event_browser_text.configure(state="disabled")

    def _refresh_info_views(self):
        for key, var in self.profile_labels.items():
            var.set(self.values.get(key, "-"))

        for key, var in getattr(self, "advanced_game_labels", {}).items():
            var.set(self.values.get(key, "-"))

        hosts = parse_allowed_image_hosts(
            self.values.get("Canvas.AllowedImageHosts", "")
        )
        self.image_hosts_list.delete(0, tk.END)
        for host in hosts:
            self.image_hosts_list.insert(tk.END, host)
        self.image_host_count.set(
            f"{len(hosts)} allowed host"
            f'{"s" if len(hosts) != 1 else ""}'
        )

        self._refresh_events(self.values if self.loaded_path else None)

    def _refresh_events(self, values):
        quests = parse_quest_progress((values or {}).get("Lobby.QuestProgress", ""))
        self.event_stamp.set(datetime.now().strftime("Last read   %d %b %Y  ·  %H:%M:%S")
                             if values is not None else "Waiting for Game.ini")
        self._refresh_christmas_card(quests)
        halloween = {q["name"]: q for q in quests if self._event_name_from_quest(q["name"]) == "Halloween"}
        rows = (
            ("characters", "Characters", "Halloween2020.Character", HALLOWEEN_CHARACTER_TOTAL),
            ("bones", "Bones", "Halloween2020.Bones", HALLOWEEN_BONES_TOTAL),
            ("puppy", "Puppy", "Halloween2019.Puppy", HALLOWEEN_PUPPY_TOTAL),
            ("lanterns", "Jack-o'-lanterns", HALLOWEEN_LANTERN_KEY, HALLOWEEN_LANTERN_TOTAL),
        )
        total_found = 0
        total_items = sum(row[3] for row in rows)
        tracked = set()
        halloween_lines = []
        for key, title, name, maximum in rows:
            quest = halloween.get(name)
            tracked.add(name)
            ids = quest["progress_ids"] if quest else []
            done = bool(quest and quest["state"] == "COMPLETED")
            count = maximum if done else min(len(ids), maximum)
            total_found += count
            self._event_bar(self.quest_progress_bars[key], count, maximum)
            label = ("✓ " if done else "") + f"{title}: {count} / {maximum}"
            if not quest:
                label = f"{title}: —" if key != "lanterns" else f"{title}: —   ·   No saved entry"
            elif key == "lanterns":
                label += f"   ·   {maximum - count} left"
            self.quest_progress_vars[key].set(label)
            if not quest:
                continue
            if key == "characters":
                found = [HALLOWEEN_PROGRESS_ID_TO_NAME[i] for i in ids if i in HALLOWEEN_PROGRESS_ID_TO_NAME]
                unknown = len(ids) - len(found)
                missing = [n for n in HALLOWEEN_CHARACTER_NAMES if n not in found]
                if unknown == 1 and len(missing) == 1:
                    found.extend(missing)
                    missing = []
                if found:
                    halloween_lines.append("Found characters: " + ", ".join(found))
                if missing and not done:
                    halloween_lines.append(("Unconfirmed: " if unknown else "Missing: ") + ", ".join(missing))
            if key == "lanterns" or (count == maximum and not done):
                halloween_lines.append(f"{title} · {quest['state'].replace('_', ' ').title()} · {count} / {maximum}")
        for name, quest in halloween.items():
            if name not in tracked:
                title = "Treasure" if name == "Halloween2020.Treasure" else name.split(".")[-1]
                mark = "✓ " if quest["state"] == "COMPLETED" else ""
                halloween_lines.append(f"{mark}{title} · {quest['state'].replace('_', ' ').title()}")
        if not halloween_lines:
            halloween_lines.append("No additional Halloween details.")
        done_count = sum(q["state"] == "COMPLETED" for q in halloween.values())
        self.quest_summary.set(
            f"{done_count} / {len(halloween)} saved Halloween quests completed"
            if halloween else "No saved Halloween quests."
        )
        pct = round(100 * total_found / total_items)
        has_items = bool(tracked.intersection(halloween))
        self.halloween_completion_var.set(
            f"Halloween items: {total_found} / {total_items} ({pct}%)" if has_items else ""
        )
        self._event_bar(self.halloween_completion_bar, pct, 100)
        if has_items:
            self.halloween_completion_bar.grid()
        else:
            self.halloween_completion_bar.grid_remove()
        self.event_panels["Halloween"][2].set(f"{total_found} / {total_items}" if has_items else "—")
        self.event_panels["Details"][2].set(f"{len(quests)} saved quests")
        self.event_overview.set("     ·     ".join(
            f"{name}   {self.event_panels[name][2].get()}" for name in ("Christmas", "Halloween")
        ) if values is not None else "Load Game.ini to see seasonal progress.")

        self._populate_event_browser(quests)

        self.quest_text.configure(state="normal")
        self.quest_text.delete("1.0", tk.END)
        self.quest_text.insert("1.0", "\n".join(halloween_lines))
        self.quest_text.yview_moveto(0)
        self.quest_text.configure(state="disabled")


    def _startup_dialog_flow(self):
        self._offer_crash_recovery()
        self._startup_phase = False
        if not self.is_dirty:
            self._clear_recovery_state()
        first_run = not bool(self.app_settings.get("first_run_welcome_seen", False))
        if first_run:
            self.show_first_run_welcome()

        if self.show_startup_warning.get():
            self.show_startup_disclaimer()

        if not first_run:
            self.after(150, self._maybe_show_whats_new)

    def show_first_run_welcome(self):
        win = tk.Toplevel(self)
        win.title("Welcome to AngelTune ♡")
        win.transient(self)
        win.resizable(False, False)
        win.geometry("640x520")

        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text="Welcome to AngelTune ♡",
            style="Hero.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            frame,
            text=self._personality_text(
                "Your cute little Tower Unite config gremlin is ready. :3",
                "Tower Unite configuration editor is ready.",
            ),
            style="HeroSub.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 14))

        if self.personality_enabled.get():
            welcome_text = (
                "Before the gremlin starts touching buttons:\n\n"
                "• AngelTune edits known values in Game.ini and GameUserSettings.ini.\n"
                "• Automatic backups are created before successful saves.\n"
                "• Close Tower Unite before saving whenever possible.\n"
                "• Random Text Hat monitoring is OFF unless you enable it.\n"
                "• Automatic GitHub update checks are OFF unless you enable them.\n"
                "• Experimental options are marked clearly.\n\n"
                "You can always export a privacy-friendly diagnostic report or open "
                "the GitHub issue page from AngelTune if something behaves weird.\n\n"
                "Tiny config creature successfully briefed. ♡"
            )
        else:
            welcome_text = (
                "Before you start:\n\n"
                "• AngelTune edits known values in Game.ini and GameUserSettings.ini.\n"
                "• Automatic backups are created before successful saves.\n"
                "• Close Tower Unite before saving whenever possible.\n"
                "• Random Text Hat monitoring is OFF unless you enable it.\n"
                "• Automatic GitHub update checks are OFF unless you enable them.\n"
                "• Experimental options are marked clearly.\n\n"
                "You can export a privacy-friendly diagnostic report or open the "
                "GitHub issue page from AngelTune if you encounter a problem."
            )
        ttk.Label(
            frame,
            text=welcome_text,
            wraplength=590,
            justify="left",
        ).grid(row=2, column=0, sticky="w")

        def finish():
            data = dict(self.app_settings)
            data["first_run_welcome_seen"] = True
            data["last_seen_version"] = APP_VERSION
            self.app_settings = data
            save_app_settings(data)
            win.destroy()

        ttk.Button(
            frame,
            text=self._personality_text(
                "Got it - unleash the gremlin ♡",
                "Got it",
            ),
            command=finish,
            style="Accent.TButton",
        ).grid(row=3, column=0, sticky="e", pady=(18, 0))

        win.protocol("WM_DELETE_WINDOW", finish)
        win.grab_set()
        self.wait_window(win)

    def _maybe_show_whats_new(self):
        last_seen = str(self.app_settings.get("last_seen_version", ""))
        if last_seen == APP_VERSION:
            return
        data = dict(self.app_settings)
        data["last_seen_version"] = APP_VERSION
        self.app_settings = data
        save_app_settings(data)
        self.show_whats_new()

    def _version_history_text(self):
        lines = []
        for version, items in VERSION_HISTORY:
            lines.append(f"AngelTune v{version}")
            lines.append("-" * (12 + len(version)))
            for item in items:
                lines.append(f"- {item}")
            lines.append("")
        return "\n".join(lines).rstrip()

    def show_whats_new(self):
        current_items = VERSION_HISTORY[0][1] if VERSION_HISTORY else []
        if self.personality_enabled.get():
            text = (
                f"AngelTune v{APP_VERSION} ♡\n\n"
                "New little gremlin upgrades:\n\n"
                + "\n".join(f"- {item}" for item in current_items)
                + "\n\nNothing exploded during the upgrade. Suspiciously good. :3"
            )
        else:
            text = (
                f"AngelTune v{APP_VERSION}\n\n"
                "What's new:\n\n"
                + "\n".join(f"- {item}" for item in current_items)
            )
        self._show_text_window(
            f"What's new in v{APP_VERSION} ♡",
            text,
            width=90,
            height=28,
        )

    def show_version_history(self):
        self._show_text_window(
            "Version History ♡",
            self._version_history_text(),
            width=94,
            height=32,
        )

    def show_startup_disclaimer(self):
        if self.personality_enabled.get():
            title = f"{APP_NAME} - Tiny Config Gremlin Warning ♡"
            text = (
                "Heya, little config gremlin ♡\n\n"
                "AngelTune is an unofficial Tower Unite config editor.\n\n"
                "A few things before you start:\n"
                "- Game updates may overwrite configuration changes.\n"
                "- Some unusual settings can behave unexpectedly.\n"
                "- Modified config values are always used at your own risk.\n\n"
                "AngelTune creates automatic backups before saving, because losing "
                "a cute setup would be criminally un-fun. Keeping your own extra "
                "backup is still a very good idea.\n\n"
                "I cannot take responsibility for data loss, broken settings, game issues, "
                "account actions, or bans resulting from modified configuration values.\n\n"
                "AngelTune is not affiliated with PixelTail Games, Valve, or Steam.\n\n"
                "Before saving:\n"
                "Close Tower Unite first - otherwise the game may overwrite your "
                "changes like a tiny menace. ♡"
            )
        else:
            title = f"{APP_NAME} - Config Warning"
            text = (
                "AngelTune is an unofficial Tower Unite configuration editor.\n\n"
                "Before you start:\n"
                "- Game updates may overwrite configuration changes.\n"
                "- Some unusual settings can behave unexpectedly.\n"
                "- Modified config values are always used at your own risk.\n\n"
                "AngelTune creates automatic backups before saving. Keeping your "
                "own additional backup is still recommended.\n\n"
                "I cannot take responsibility for data loss, broken settings, game issues, "
                "account actions, or bans resulting from modified configuration values.\n\n"
                "AngelTune is not affiliated with PixelTail Games, Valve, or Steam.\n\n"
                "Before saving:\n"
                "Close Tower Unite first, otherwise the game may overwrite your changes."
            )

        messagebox.showwarning(title, text)

    def _set_window_icon(self):
        try:
            icon_path = resource_path("assets", "angeltune_icon.png")
            if icon_path.exists():
                self.window_icon = tk.PhotoImage(file=str(icon_path))
                self.iconphoto(True, self.window_icon)
        except Exception:
            pass

    # --------------------------------------------------------------- theme --
    def _current_theme_palette(self):
        if self.ui_theme != "default":
            return dict(
                THEME_PALETTES.get(
                    self.ui_theme,
                    THEME_PALETTES["angel"],
                )
            )

        style = ttk.Style(self)
        default_bg = style.lookup("TFrame", "background") or "#F0F0F0"
        return {
            "bg": default_bg,
            "panel": default_bg,
            "panel2": default_bg,
            "fg": "#202020",
            "muted": "#666666",
            "field": "#FFFFFF",
            "field_fg": "#202020",
            "accent": "#0078D7",
            "accent_hover": "#3399E8",
            "accent_dark": "#005A9E",
            "button": default_bg,
            "button_hover": default_bg,
            "border": "#777777",
            "selection": "#0078D7",
            "selection_fg": "#FFFFFF",
        }

    def toggle_ui_theme(self):
        keys = ["angel", "soft", "dark", "neon", "default"]
        try:
            index = keys.index(self.ui_theme)
        except ValueError:
            index = 0
        self.ui_theme = keys[(index + 1) % len(keys)]
        self._save_tool_settings()
        self.apply_ui_theme()

    def choose_ui_theme(self):
        win = tk.Toplevel(self)
        win.title("AngelTune - Theme variants")
        win.transient(self)
        win.resizable(False, False)

        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Theme variants ♡",
            style="HeroSub.TLabel",
            font=self._ui_font(12, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w")

        ttk.Label(
            frame,
            text=self._personality_text(
                "Pick the flavor of config gremlin you want to look at.",
                "Choose the interface theme you want to use.",
            ),
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 12))

        selected = tk.StringVar(value=self.ui_theme)

        for row, key in enumerate(
            ["angel", "soft", "dark", "neon", "default"],
            start=2,
        ):
            ttk.Radiobutton(
                frame,
                text=THEME_LABELS[key],
                value=key,
                variable=selected,
            ).grid(row=row, column=0, sticky="w", pady=3)

            ttk.Label(
                frame,
                text=THEME_DESCRIPTIONS[key],
                style="Muted.TLabel",
            ).grid(row=row, column=1, sticky="w", padx=(14, 0), pady=3)

        buttons = ttk.Frame(frame)
        buttons.grid(row=8, column=0, columnspan=2, sticky="e", pady=(14, 0))

        def apply_choice():
            theme = selected.get()
            if theme not in THEME_LABELS:
                theme = "angel"
            self.ui_theme = theme
            self._save_tool_settings()
            self.apply_ui_theme()
            self._log_activity(
                f"Theme changed to {THEME_LABELS[theme]}."
            )
            win.destroy()

        ttk.Button(
            buttons,
            text="Cancel",
            command=win.destroy,
        ).pack(side="left")
        ttk.Button(
            buttons,
            text="Apply theme",
            command=apply_choice,
            style="Accent.TButton",
        ).pack(side="left", padx=(8, 0))

        self._apply_tk_widget_theme(
            win,
            self._current_theme_palette(),
            self.ui_theme != "default",
        )

    def apply_ui_theme(self):
        style = ttk.Style(self)

        if self.ui_theme != "default":
            palette = dict(
                THEME_PALETTES.get(
                    self.ui_theme,
                    THEME_PALETTES["angel"],
                )
            )

            # "clam" reliably accepts custom colors on Windows.
            try:
                style.theme_use("clam")
            except tk.TclError:
                pass

            self.configure(background=palette["bg"])

            style.configure(".", background=palette["bg"], foreground=palette["fg"])
            style.configure("TFrame", background=palette["bg"])
            style.configure(
                "TLabel",
                background=palette["bg"],
                foreground=palette["fg"],
            )
            style.configure(
                "Hero.TLabel",
                background=palette["bg"],
                foreground=palette["accent_hover"],
                font=("TkDefaultFont", 20, "bold"),
            )
            style.configure(
                "HeroSub.TLabel",
                background=palette["bg"],
                foreground=palette["muted"],
                font=("TkDefaultFont", 10),
            )
            style.configure(
                "HomeHero.TFrame",
                background=palette["panel"],
                bordercolor=palette["border"],
                relief="solid",
            )
            style.configure(
                "HomeHero.TLabel",
                background=palette["panel"],
                foreground=palette["fg"],
            )
            style.configure(
                "HomeHeroTitle.TLabel",
                background=palette["panel"],
                foreground=palette["accent_hover"],
                font=("TkDefaultFont", 22, "bold"),
            )
            style.configure(
                "HomeHeroSub.TLabel",
                background=palette["panel"],
                foreground=palette["fg"],
                font=("TkDefaultFont", 11, "bold"),
            )
            style.configure(
                "HomeHeroMeta.TLabel",
                background=palette["panel"],
                foreground=palette["muted"],
                font=("TkDefaultFont", 8, "bold"),
            )
            style.configure(
                "HomeTiny.TLabel",
                background=palette["panel"],
                foreground=palette["muted"],
                font=("TkDefaultFont", 9),
            )
            style.configure(
                "HomeStatus.TLabel",
                background=palette["panel"],
                foreground=palette["accent_hover"],
                font=self._ui_font(10, "bold"),
            )
            style.configure(
                "HomeCard.TFrame",
                background=palette["panel2"],
                bordercolor=palette["border"],
                relief="solid",
            )
            style.configure(
                "HomeAction.TFrame",
                background=palette["panel2"],
                bordercolor=palette["border"],
                relief="solid",
            )
            style.configure(
                "HomeCardTitle.TLabel",
                background=palette["panel2"],
                foreground=palette["accent_hover"],
                font=("TkDefaultFont", 8, "bold"),
            )
            style.configure(
                "HomeCardValue.TLabel",
                background=palette["panel2"],
                foreground=palette["fg"],
                font=("TkDefaultFont", 11, "bold"),
            )
            style.configure(
                "HomeCardHint.TLabel",
                background=palette["panel2"],
                foreground=palette["muted"],
                font=("TkDefaultFont", 8),
            )
            style.configure(
                "HomeFooter.TFrame",
                background=palette["panel"],
                bordercolor=palette["border"],
                relief="solid",
            )
            style.configure(
                "HomeFooterTitle.TLabel",
                background=palette["panel"],
                foreground=palette["accent_hover"],
                font=self._ui_font(10, "bold"),
            )
            style.configure(
                "HomeFooterText.TLabel",
                background=palette["panel"],
                foreground=palette["muted"],
            )
            style.configure(
                "Muted.TLabel",
                background=palette["bg"],
                foreground=palette["muted"],
            )
            style.configure(
                "Experimental.TLabel",
                background=palette["accent_dark"],
                foreground=palette["fg"],
                font=("TkDefaultFont", 8, "bold"),
                padding=(6, 2),
            )
            style.configure(
                "SearchHighlight.TFrame",
                background=palette["panel2"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
                relief="solid",
            )
            style.configure(
                "SearchHighlight.TLabelframe",
                background=palette["bg"],
                foreground=palette["fg"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
                relief="solid",
            )
            style.configure(
                "SearchHighlight.TLabelframe.Label",
                background=palette["bg"],
                foreground=palette["accent_hover"],
                font=self._ui_font(9, "bold"),
            )
            style.configure(
                "SearchHighlight.TCheckbutton",
                background=palette["selection"],
                foreground=palette["selection_fg"],
                bordercolor=palette["accent_hover"],
                padding=(6, 4),
            )
            style.configure(
                "SearchHighlight.TEntry",
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
            )
            style.configure(
                "SearchHighlight.TCombobox",
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
            )
            style.configure(
                "SearchHighlight.TSpinbox",
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
            )
            style.configure(
                "SearchHighlight.TButton",
                background=palette["accent"],
                foreground=palette["selection_fg"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
                padding=(7, 4),
            )
            style.configure(
                "SearchHighlight.TLabel",
                background=palette["selection"],
                foreground=palette["selection_fg"],
                padding=(5, 3),
            )
            style.configure(
                "SearchHighlight.Horizontal.TScale",
                background=palette["selection"],
                troughcolor=palette["panel2"],
                bordercolor=palette["accent_hover"],
            )
            style.configure(
                "SearchHighlight.Treeview",
                background=palette["field"],
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                bordercolor=palette["accent_hover"],
                borderwidth=3,
            )
            style.configure(
                "Accent.TButton",
                background=palette["accent_dark"],
                foreground=palette["fg"],
                bordercolor=palette["accent"],
                padding=(9, 5),
            )
            style.map(
                "Accent.TButton",
                background=[("active", palette["accent"]), ("pressed", palette["accent_dark"])],
                foreground=[("active", palette["selection_fg"])],
            )
            style.configure(
                "Angel.Horizontal.TProgressbar",
                troughcolor=palette["panel2"],
                background=palette["accent"],
                bordercolor=palette["border"],
                lightcolor=palette["accent_hover"],
                darkcolor=palette["accent_dark"],
            )
            style.configure(
                "TLabelframe",
                background=palette["bg"],
                foreground=palette["fg"],
                bordercolor=palette["border"],
                lightcolor=palette["border"],
                darkcolor=palette["panel"],
            )
            style.configure(
                "TLabelframe.Label",
                background=palette["bg"],
                foreground=palette["accent_hover"],
            )
            style.configure(
                "TButton",
                background=palette["button"],
                foreground=palette["fg"],
                bordercolor=palette["border"],
                focusthickness=1,
                focuscolor=palette["accent"],
                padding=(7, 4),
            )
            style.map(
                "TButton",
                background=[
                    ("active", palette["button_hover"]),
                    ("pressed", palette["accent_dark"]),
                ],
                foreground=[("disabled", palette["muted"])],
            )
            style.configure(
                "TEntry",
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                insertcolor=palette["field_fg"],
                bordercolor=palette["border"],
            )
            style.configure(
                "TSpinbox",
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                arrowcolor=palette["accent_dark"],
                bordercolor=palette["border"],
            )
            style.configure(
                "TCombobox",
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                arrowcolor=palette["accent_dark"],
                bordercolor=palette["border"],
            )
            style.map(
                "TCombobox",
                fieldbackground=[
                    ("readonly", palette["field"]),
                    ("disabled", palette["panel"]),
                ],
                foreground=[
                    ("readonly", palette["field_fg"]),
                    ("disabled", palette["muted"]),
                ],
                selectbackground=[("readonly", palette["field"])],
                selectforeground=[("readonly", palette["field_fg"])],
            )
            style.configure(
                "TCheckbutton",
                background=palette["bg"],
                foreground=palette["fg"],
            )
            style.map(
                "TCheckbutton",
                background=[("active", palette["panel2"])],
                foreground=[("disabled", palette["muted"])],
            )
            style.configure(
                "TNotebook",
                background=palette["panel"],
                bordercolor=palette["border"],
            )
            style.configure(
                "TNotebook.Tab",
                background=palette["panel2"],
                foreground=palette["muted"],
                padding=(6, 5),
            )
            style.map(
                "TNotebook.Tab",
                background=[
                    ("selected", palette["accent_dark"]),
                    ("active", palette["button_hover"]),
                ],
                foreground=[
                    ("selected", palette["fg"]),
                    ("active", palette["fg"]),
                ],
            )
            style.configure(
                "Horizontal.TScale",
                background=palette["bg"],
                troughcolor=palette["panel2"],
                bordercolor=palette["border"],
                lightcolor=palette["accent"],
                darkcolor=palette["accent_dark"],
            )
            style.configure(
                "Vertical.TScrollbar",
                background=palette["button"],
                troughcolor=palette["panel"],
                bordercolor=palette["border"],
                arrowcolor=palette["fg"],
            )
            style.configure(
                "Horizontal.TScrollbar",
                background=palette["button"],
                troughcolor=palette["panel"],
                bordercolor=palette["border"],
                arrowcolor=palette["fg"],
            )
            style.configure(
                "Treeview",
                background=palette["field"],
                fieldbackground=palette["field"],
                foreground=palette["field_fg"],
                bordercolor=palette["border"],
                rowheight=25,
            )
            style.map(
                "Treeview",
                background=[("selected", palette["selection"])],
                foreground=[("selected", palette["selection_fg"])],
            )
            style.configure(
                "Treeview.Heading",
                background=palette["panel2"],
                foreground=palette["fg"],
                bordercolor=palette["border"],
            )

            # Non-ttk widgets do not inherit ttk styles.
            for info in self.tab_infos.values():
                try:
                    info["canvas"].configure(background=palette["bg"])
                except Exception:
                    pass

            for widget in self.winfo_children():
                self._apply_tk_widget_theme(widget, palette, angel=True)

            if hasattr(self, "theme_button"):
                self.theme_button.configure(text=f"🎨 {THEME_LABELS.get(self.ui_theme, 'Angel')}")

        else:
            # Return to the user's normal platform ttk theme.
            try:
                style.theme_use(self.default_ttk_theme)
            except tk.TclError:
                pass

            default_bg = style.lookup("TFrame", "background") or "#F0F0F0"
            self.configure(background=default_bg)

            default_palette = {
                "bg": default_bg,
                "panel": default_bg,
                "panel2": default_bg,
                "fg": "#202020",
                "muted": "#666666",
                "field": "#FFFFFF",
                "field_fg": "#202020",
                "accent": "#0078D7",
                "accent_hover": "#0078D7",
                "accent_dark": "#005A9E",
                "button": default_bg,
                "button_hover": default_bg,
                "border": "#777777",
                "selection": "#0078D7",
                "selection_fg": "#FFFFFF",
            }

            style.configure("Hero.TLabel", font=("TkDefaultFont", 20, "bold"))
            style.configure("HeroSub.TLabel", foreground="#666666")
            style.configure("Muted.TLabel", foreground="#666666")
            style.configure(
                "Experimental.TLabel",
                foreground="#9D4268",
                font=("TkDefaultFont", 8, "bold"),
                padding=(6, 2),
            )
            style.configure(
                "SearchHighlight.TFrame",
                borderwidth=3,
                relief="solid",
            )
            style.configure(
                "SearchHighlight.TLabelframe",
                borderwidth=3,
                relief="solid",
            )
            style.configure(
                "SearchHighlight.TLabelframe.Label",
                foreground="#005A9E",
                font=self._ui_font(9, "bold"),
            )
            style.configure(
                "SearchHighlight.TCheckbutton",
                background="#CCE8FF",
                foreground="#202020",
                padding=(6, 4),
            )
            style.configure(
                "SearchHighlight.TEntry",
                fieldbackground="#FFFFFF",
                foreground="#202020",
            )
            style.configure(
                "SearchHighlight.TCombobox",
                fieldbackground="#FFFFFF",
                foreground="#202020",
            )
            style.configure(
                "SearchHighlight.TSpinbox",
                fieldbackground="#FFFFFF",
                foreground="#202020",
            )
            style.configure(
                "SearchHighlight.TButton",
                padding=(7, 4),
            )
            style.configure(
                "SearchHighlight.TLabel",
                background="#CCE8FF",
                foreground="#202020",
                padding=(5, 3),
            )
            style.configure(
                "SearchHighlight.Horizontal.TScale",
                background="#CCE8FF",
            )
            style.configure(
                "SearchHighlight.Treeview",
                background="#FFFFFF",
                fieldbackground="#FFFFFF",
                foreground="#202020",
            )
            style.configure("HomeHero.TFrame", relief="solid", borderwidth=1)
            style.configure("HomeHero.TLabel")
            style.configure("HomeHeroTitle.TLabel", font=("TkDefaultFont", 22, "bold"))
            style.configure("HomeHeroSub.TLabel", font=("TkDefaultFont", 11, "bold"))
            style.configure("HomeHeroMeta.TLabel", foreground="#666666", font=("TkDefaultFont", 8, "bold"))
            style.configure("HomeTiny.TLabel", foreground="#666666", font=("TkDefaultFont", 9))
            style.configure("HomeStatus.TLabel", font=("TkDefaultFont", 10, "bold"))
            style.configure("HomeCard.TFrame", relief="solid", borderwidth=1)
            style.configure("HomeAction.TFrame", relief="solid", borderwidth=1)
            style.configure("HomeCardTitle.TLabel", foreground="#666666", font=("TkDefaultFont", 8, "bold"))
            style.configure("HomeCardValue.TLabel", font=("TkDefaultFont", 11, "bold"))
            style.configure("HomeCardHint.TLabel", foreground="#666666", font=("TkDefaultFont", 8))
            style.configure("HomeFooter.TFrame", relief="solid", borderwidth=1)
            style.configure("HomeFooterTitle.TLabel", font=("TkDefaultFont", 10, "bold"))
            style.configure("HomeFooterText.TLabel", foreground="#666666")
            style.configure("Accent.TButton", padding=(9, 5))
            style.configure(
                "Angel.Horizontal.TProgressbar",
                troughcolor="#DDDDDD",
                background="#0078D7",
            )

            for info in self.tab_infos.values():
                try:
                    info["canvas"].configure(background=default_bg)
                except Exception:
                    pass

            for widget in self.winfo_children():
                self._apply_tk_widget_theme(widget, default_palette, angel=False)

            if hasattr(self, "theme_button"):
                self.theme_button.configure(text=f"🎨 {THEME_LABELS.get(self.ui_theme, 'Default')}")

        style.configure("Complete.Horizontal.TProgressbar", background="#26B879",
                        lightcolor="#43CF90", darkcolor="#139660",
                        troughcolor=style.lookup("Angel.Horizontal.TProgressbar", "troughcolor"))
        self._apply_ui_scale_style_overrides(style)
        self._apply_compact_styles(style)

        # Redraw color swatches after general Canvas styling.
        for row in self.color_rows.values():
            try:
                row.refresh()
            except Exception:
                pass

        # Restore the HUD image/fallback after any theme changes.
        try:
            self._update_hud_preview()
        except Exception:
            pass

    def _apply_tk_widget_theme(self, widget, palette, angel):
        """Theme classic Tk widgets while leaving color-preview canvases alone."""
        try:
            children = widget.winfo_children()
        except Exception:
            children = []

        for child in children:
            cls = child.winfo_class()

            try:
                if isinstance(child, tk.Listbox):
                    child.configure(
                        background=palette["field"],
                        foreground=palette["field_fg"],
                        selectbackground=palette["selection"],
                        selectforeground=palette["selection_fg"],
                    )
                elif isinstance(child, tk.Text):
                    child.configure(
                        background=palette["field"],
                        foreground=palette["field_fg"],
                        insertbackground=palette["field_fg"],
                        selectbackground=palette["selection"],
                        selectforeground=palette["selection_fg"],
                    )
                elif isinstance(child, tk.Canvas):
                    # Large canvases are layout/HUD canvases. Small canvases are
                    # color swatches and should keep showing the actual chosen color.
                    try:
                        width = int(float(child.cget("width")))
                        height = int(float(child.cget("height")))
                    except Exception:
                        width, height = 999, 999

                    if width > 80 or height > 40:
                        # Keep the HUD screenshot canvas dark; scroll canvases are
                        # separately recolored through self.tab_infos.
                        if child is not getattr(self, "hud_preview", None):
                            child.configure(background=palette["bg"])
            except Exception:
                pass

            self._apply_tk_widget_theme(child, palette, angel)

    def browse(self):
        p = filedialog.askopenfilename(
            title="Choose Tower Unite Game.ini",
            filetypes=[
                ("Game.ini", "Game.ini"),
                ("INI files", "*.ini"),
                ("All files", "*.*"),
            ],
        )
        if p and self._confirm_discard():
            self.path.set(p)
            self.user_settings_path.set(str(Path(p).parent / "GameUserSettings.ini"))
            self.load_files(confirmed=True)

    def browse_user_settings(self):
        p = filedialog.askopenfilename(
            title="Choose Tower Unite GameUserSettings.ini",
            filetypes=[
                ("GameUserSettings.ini", "GameUserSettings.ini"),
                ("INI files", "*.ini"),
                ("All files", "*.*"),
            ],
        )
        if p and self._confirm_discard():
            self.user_settings_path.set(p)
            self.path.set(str(Path(p).parent / "Game.ini"))
            self.load_files(confirmed=True)

    def _remember_config_paths(self):
        data = dict(self.app_settings)
        data["game_ini_path"] = self.path.get().strip()
        data["game_user_settings_ini_path"] = self.user_settings_path.get().strip()
        self.app_settings = data
        save_app_settings(data)

    def auto_detect_configs(self):
        game, gus = detect_tower_config_paths()
        if not game.exists() and not gus.exists():
            messagebox.showerror(
                APP_NAME,
                "Could not find Tower Unite config files automatically.\n\n"
                "Use Browse to select your current Game.ini.",
            )
            return
        if self._confirm_discard():
            self.path.set(str(game))
            self.user_settings_path.set(str(gus))
            self.load_files(confirmed=True)

    def _reset_game_editor_for_disk_load(self):
        # A reload must not keep an old UI value if a key disappeared from disk.
        self.hud_style.set("Default")
        self._update_hud_preview()

        for row in self.color_rows.values():
            row.load_as_game_default()

        for var in self.vars.values():
            if isinstance(var, tk.BooleanVar):
                var.set(False)
            else:
                var.set("")

        for key, var in self.volume_vars.items():
            var.set(100.0)
            if key in self.volume_value_labels:
                self.volume_value_labels[key].set("100%")

        for var in self.region_vars.values():
            var.set(False)

    def _reset_gus_editor_for_disk_load(self):
        for var in self.gus_vars.values():
            if isinstance(var, tk.BooleanVar):
                var.set(False)
            else:
                var.set("")
        self.resolution_preset.set("")
        self.display_mode.set("")

        for var in getattr(self, "gus_info_labels", {}).values():
            var.set("-")
        for var in getattr(self, "advanced_gus_labels", {}).values():
            var.set("-")

    def _update_config_source_status(self):
        parts = []
        if self.loaded_path:
            parts.append(
                f"Game.ini: {self.loaded_path} "
                f"(modified {file_modified_text(self.loaded_path)}, "
                f"encoding {self.encoding}, {len(self.values)} keys)"
            )
        if self.loaded_user_settings_path:
            parts.append(
                "GameUserSettings.ini: "
                f"{self.loaded_user_settings_path} "
                f"(modified {file_modified_text(self.loaded_user_settings_path)}, "
                f"encoding {self.user_settings_encoding}, "
                f"{len(self.user_settings_values)} keys)"
            )
        self.config_source_status.set(
            " | ".join(parts) if parts else "Config source: not loaded"
        )

    def _confirm_discard(self):
        return not self.is_dirty or messagebox.askyesno(
            APP_NAME, "Reloading will discard your unsaved edits. Continue?",
            icon="warning", default="no", parent=self,
        )

    def load_files(self, *, confirmed=False):
        if not confirmed and not self._confirm_discard():
            return False
        # Auto-detection runs at startup or on explicit request. A missing manual
        # selection must never silently switch the user to another installation.
        old_suppress = self._suppress_dirty
        self._suppress_dirty = True
        try:
            self.load_file()
            self.load_user_settings()
            self.refresh_preset_list()
            self.refresh_text_hat_preset_list()
        finally:
            self._suppress_dirty = old_suppress

        if self.loaded_path or self.loaded_user_settings_path:
            self._remember_config_paths()

        self._update_config_source_status()
        self._set_clean_baseline()
        self._remember_loaded_mtimes()
        self.refresh_backup_history()
        self.update_dashboard()
        self.run_compatibility_check(show_dialog=False)
        self._refresh_unknown_keys_explorer()
        if not self._startup_phase:
            self._clear_recovery_state()
        loaded_names = []
        if self.loaded_path:
            loaded_names.append("Game.ini")
        if self.loaded_user_settings_path:
            loaded_names.append("GameUserSettings.ini")
        if loaded_names:
            self._log_activity("Reloaded " + " + ".join(loaded_names) + " from disk.")
            self._gremlin_say("Configs loaded. Nothing exploded. ♡")
        if not self.loaded_path or not self.loaded_user_settings_path:
            self.status.set("Loaded only " + loaded_names[0] + ". Check the other file path."
                            if loaded_names else "No config loaded. Check both file paths.")
        return bool(loaded_names)

    def open_folder(self):
        p = Path(self.path.get()).expanduser()
        folder = p.parent if p.suffix else p
        if not folder.exists():
            messagebox.showerror(
                APP_NAME, "The folder does not exist."
            )
            return
        try:
            if os.name == "nt":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))

    def load_file(self):
        self.loaded_path = None
        self.original_text = ""
        self.encoding, self.newline = "utf-8", "\r\n"
        self.values = {}
        self._reset_game_editor_for_disk_load()
        try:
            p = Path(self.path.get()).expanduser()
            if not p.is_file():
                raise FileNotFoundError("Game.ini not found.")
            text, enc, nl = read_text_preserving(p)
            values = parse_key_values(text)
        except Exception as exc:
            self._refresh_info_views()
            self._refresh_emote_id_reference()
            self.status.set("Game.ini not loaded.")
            if not isinstance(exc, FileNotFoundError):
                messagebox.showerror(APP_NAME, f"Could not read Game.ini:\n{exc}")
            return

        self.loaded_path = p
        self.original_text = text
        self.encoding = enc
        self.newline = nl
        self.values = values

        hud_raw = values.get("HUD.Mode", "")
        self.hud_style.set(
            HUD_STYLES_REV.get(
                hud_raw,
                f"Unknown ({hud_raw})" if hud_raw else "Default",
            )
        )
        self._update_hud_preview()

        for key, row in self.color_rows.items():
            if key in values:
                row.load(values[key])
            else:
                row.load_as_game_default()

        for key, var in self.vars.items():
            if key not in values:
                continue
            raw = values[key]
            if isinstance(var, tk.BooleanVar):
                var.set(raw.lower() == "true")
            else:
                var.set(raw)

        for key, var in self.volume_vars.items():
            if key not in values:
                continue
            try:
                pct = max(
                    0,
                    min(100, round(float(values[key]) * 100)),
                )
            except Exception:
                pct = 100
            var.set(pct)
            self.volume_value_labels[key].set(f"{pct}%")

        region_values = parse_region_filters(
            values.get("Chat.RegionFilters", "")
        )
        for key, var in self.region_vars.items():
            var.set(region_values.get(key, False))

        self._refresh_info_views()
        self._refresh_emote_id_reference()
        known_game_keys = (
            set(self.vars)
            | set(self.volume_vars)
            | set(self.color_rows)
            | {"HUD.Mode", "Chat.RegionFilters"}
        )
        matched = len(set(values) & known_game_keys)
        self.status.set(
            f"Reloaded from disk: {p.name} - {len(values)} keys, "
            f"{matched} AngelTune keys matched ({enc})."
        )


    def load_user_settings(self):
        self.loaded_user_settings_path = None
        self.user_settings_original_text = ""
        self.user_settings_encoding, self.user_settings_newline = "utf-8", "\r\n"
        self.user_settings_values = {}
        self._reset_gus_editor_for_disk_load()
        try:
            p = Path(self.user_settings_path.get()).expanduser()
            if not p.is_file():
                raise FileNotFoundError("GameUserSettings.ini not found.")
            text, enc, nl = read_text_preserving(p)
            values = parse_key_values(text)
        except Exception as exc:
            self.status.set("GameUserSettings.ini not loaded.")
            if not isinstance(exc, FileNotFoundError):
                messagebox.showerror(APP_NAME, f"Could not read GameUserSettings.ini:\n{exc}")
            return

        self.loaded_user_settings_path = p
        self.user_settings_original_text = text
        self.user_settings_encoding = enc
        self.user_settings_newline = nl
        self.user_settings_values = values

        for key, var in self.gus_vars.items():
            if key not in values:
                continue
            raw = values[key]
            if isinstance(var, tk.BooleanVar):
                var.set(raw.lower() == "true")
            else:
                var.set(raw)

        x = values.get("ResolutionSizeX")
        y = values.get("ResolutionSizeY")
        if x and y:
            self.resolution_preset.set(f"{x} x {y}")

        mode_raw = values.get("FullscreenMode", "0")
        self.display_mode.set(DISPLAY_MODE_VALUES.get(mode_raw, f"Raw value {mode_raw}"))

        for key, var in getattr(self, "gus_info_labels", {}).items():
            var.set(values.get(key, "-"))

        for key, var in getattr(self, "advanced_gus_labels", {}).items():
            var.set(values.get(key, "-"))

        game_name = self.loaded_path.name if self.loaded_path else "Game.ini"
        known_game_keys = (
            set(self.vars)
            | set(self.volume_vars)
            | set(self.color_rows)
            | {"HUD.Mode", "Chat.RegionFilters"}
        )
        game_matches = len(set(self.values) & known_game_keys)
        gus_matches = len(set(values) & set(self.gus_vars))
        self.status.set(
            f"Reloaded from disk: {game_name} + {p.name} - "
            f"{game_matches} Game.ini + {gus_matches} GameUserSettings.ini "
            f"AngelTune keys matched."
        )

    # --------------------------------------------------------------- saving --
    def collect_changes(self):
        changes = {}

        style = self.hud_style.get()
        if style in HUD_STYLES:
            changes["HUD.Mode"] = HUD_STYLES[style]

        for key, row in self.color_rows.items():
            changes[key] = row.value()

        changes["Chat.RegionFilters"] = format_region_filters(
            {key: var.get() for key, var in self.region_vars.items()}
        )

        # Commit manually typed percentage fields before reading slider values.
        for key, apply_entry in getattr(self, "volume_entry_apply", {}).items():
            apply_entry()

        for key, var in self.volume_vars.items():
            try:
                pct = max(0.0, min(100.0, float(var.get())))
            except Exception:
                pct = 100.0
            changes[key] = f"{pct / 100.0:.6f}"

        for key, var in self.vars.items():
            if key not in self.values:
                continue
            if isinstance(var, tk.BooleanVar):
                changes[key] = "True" if var.get() else "False"
                continue

            raw = str(var.get()).strip()
            if key in FLOAT_KEYS:
                try:
                    n = float(raw)
                except ValueError:
                    raise ValueError(f"{key}: expected a number")
                if key == "Graphics.UIScale":
                    n = min(2.0, max(0.50, n))
                elif key == "Graphics.FOV":
                    n = min(140.0, max(60.0, n))
                elif key == "Graphics.Gamma":
                    n = min(4.0, max(1.0, n))
                elif key == "Camera.ViewBob":
                    n = min(2.0, max(0.0, n))
                elif key == "Graphics.MirrorResolution":
                    n = min(2.0, max(0.10, n))
                elif key == "Lobby.PlayerFadeAmount":
                    n = min(1.0, max(0.0, n))
                elif key == "Nightclub.Brightness":
                    n = min(2.0, max(0.0, n))
                elif key == "Gameplay.MouseSensitivity":
                    n = min(1.0, max(0.001, n))
                elif key == "Gamepad.Sensitivity":
                    n = min(1.0, max(0.0, n))
                changes[key] = f"{n:.6f}"
            elif key in INT_KEYS:
                try:
                    n = int(float(raw))
                except ValueError:
                    raise ValueError(
                        f"{key}: expected a whole number"
                    )

                if key in {"Workshop.CacheLimit", "Canvas.DiskCacheLimit"}:
                    n = max(0, min(10000, n))
                elif key == "Canvas.SafetyLevel":
                    n = max(0, min(5, n))
                elif key == "Condo.MaxBackups":
                    n = max(0, min(500, n))
                elif key == "Libretro.ResolutionScale":
                    n = max(0, min(8, n))

                changes[key] = str(n)
            else:
                changes[key] = raw

        return changes

    def collect_user_settings_changes(self):
        changes = {}

        # Resolution / monitor / scalar values.
        for key, var in self.gus_vars.items():
            if key not in self.user_settings_values:
                continue
            if isinstance(var, tk.BooleanVar):
                changes[key] = "True" if var.get() else "False"
                continue

            raw = str(var.get()).strip()
            if key in {
                "ResolutionSizeX",
                "ResolutionSizeY",
                "MonitorIndex",
                "HDRDisplayOutputNits",
                "WindowPosX",
                "WindowPosY",
                "AudioQualityLevel",
                "DesiredScreenWidth",
                "DesiredScreenHeight",
            }:
                try:
                    value = int(float(raw))
                except ValueError:
                    raise ValueError(f"GameUserSettings {key}: expected a whole number")

                if key == "ResolutionSizeX":
                    value = max(640, min(7680, value))
                elif key == "ResolutionSizeY":
                    value = max(480, min(4320, value))
                elif key == "MonitorIndex":
                    value = max(0, min(15, value))
                elif key == "HDRDisplayOutputNits":
                    value = max(100, min(4000, value))
                elif key in {"WindowPosX", "WindowPosY"}:
                    value = max(-1, min(10000, value))
                elif key == "AudioQualityLevel":
                    value = max(0, min(4, value))
                elif key == "DesiredScreenWidth":
                    value = max(640, min(7680, value))
                elif key == "DesiredScreenHeight":
                    value = max(480, min(4320, value))

                changes[key] = str(value)
            elif key == "sg.ResolutionQuality":
                try:
                    value = max(25.0, min(200.0, float(raw)))
                except ValueError:
                    raise ValueError("Resolution quality must be a number")
                changes[key] = f"{value:.6f}"
            elif key.startswith("sg."):
                try:
                    value = max(0, min(4, int(float(raw))))
                except ValueError:
                    raise ValueError(f"{key}: expected 0 to 4")
                changes[key] = str(value)
            else:
                changes[key] = raw

        mode = self.display_mode.get()
        if mode in DISPLAY_MODE_LABELS:
            changes["FullscreenMode"] = DISPLAY_MODE_LABELS[mode]

        return changes

    # -------------------------------------------- Random Text Hat monitor --
    def _update_text_hat_pool_status(self):
        if not hasattr(self, "text_hat_pool_status"):
            return
        total = len(getattr(self, "text_hat_preset_paths", {}))
        if not self.text_hat_random_pool:
            self.text_hat_pool_status.set(f"Pool: all saved presets ({total})")
            return
        eligible = sum(
            1 for path in self.text_hat_preset_paths.values()
            if Path(path).name in self.text_hat_random_pool
        )
        self.text_hat_pool_status.set(f"Pool: {eligible} selected preset(s)")

    def _eligible_text_hat_presets(self):
        self.refresh_text_hat_preset_list()
        candidates = []
        use_all = not self.text_hat_random_pool
        for display_name, path in self.text_hat_preset_paths.items():
            if not use_all and Path(path).name not in self.text_hat_random_pool:
                continue
            data = self._read_text_hat_preset_data(path)
            if data is not None:
                candidates.append((display_name, path, data))
        return candidates

    def choose_text_hat_random_pool(self):
        self.refresh_text_hat_preset_list()
        items = list(self.text_hat_preset_paths.items())
        if not items:
            messagebox.showinfo(APP_NAME, "Save or import Text Hat presets first.")
            return

        win = tk.Toplevel(self)
        win.title(f"{APP_NAME} - Text Hat Random Pool")
        win.transient(self)
        win.geometry("560x470")
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        ttk.Label(
            frame,
            text=(
                "Choose which saved Text Hat presets may be selected at random. "
                "At least two are recommended for session randomizing."
            ),
            wraplength=500,
            justify="left",
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        lb = tk.Listbox(frame, selectmode="multiple", exportselection=False)
        lb.grid(row=1, column=0, columnspan=3, sticky="nsew")
        for display_name, path in items:
            lb.insert(tk.END, display_name)
        if not self.text_hat_random_pool:
            lb.selection_set(0, tk.END)
        else:
            for idx, (_name, path) in enumerate(items):
                if Path(path).name in self.text_hat_random_pool:
                    lb.selection_set(idx)

        def select_all():
            lb.selection_set(0, tk.END)

        def save_pool():
            selected = list(lb.curselection())
            if not selected:
                messagebox.showwarning(APP_NAME, "Select at least one preset for the pool.", parent=win)
                return
            if len(selected) == len(items):
                self.text_hat_random_pool = set()  # empty means all
            else:
                self.text_hat_random_pool = {
                    Path(items[i][1]).name for i in selected
                }
            self._save_tool_settings()
            self._update_text_hat_pool_status()
            win.destroy()
            self.status.set("Text Hat random pool updated.")

        ttk.Button(frame, text="Select all", command=select_all).grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Button(frame, text="Use selection", command=save_pool).grid(row=2, column=1, padx=(8, 0), pady=(10, 0))
        ttk.Button(frame, text="Cancel", command=win.destroy).grid(row=2, column=2, padx=(8, 0), pady=(10, 0))
        self._apply_tk_widget_theme(
            win,
            self._current_theme_palette(),
            self.ui_theme != "default",
        )

    def _toggle_random_text_hat_monitor(self):
        if self.random_text_hat_enabled.get():
            self.refresh_text_hat_preset_list()

            eligible = self._eligible_text_hat_presets()
            if len(eligible) < 2:
                self.random_text_hat_enabled.set(False)
                self.random_text_hat_status.set(
                    "Off - at least 2 presets are required in the random pool"
                )
                messagebox.showwarning(
                    APP_NAME,
                    "Random Text Hat needs at least two eligible presets in its random pool."
                )
                return

            # Start monitoring only now. Nothing is scheduled while the option is off.
            self._random_text_hat_saw_game = is_tower_running()
            if self._random_text_hat_saw_game:
                self.random_text_hat_status.set(
                    "On - Tower Unite detected; waiting for it to close"
                )
            else:
                self.random_text_hat_status.set(
                    "On - waiting for Tower Unite to start"
                )

            self._schedule_random_text_hat_monitor()
        else:
            self._stop_random_text_hat_monitor()
            self.random_text_hat_status.set(
                "Off - no background monitoring"
            )
            self.status.set(
                "Random Text Hat disabled. No background monitoring is running."
            )

    def _schedule_random_text_hat_monitor(self):
        if not self.random_text_hat_enabled.get():
            return
        if self._random_text_hat_monitor_job is not None:
            return

        self._random_text_hat_monitor_job = self.after(
            3000,
            self._poll_random_text_hat_monitor,
        )

    def _stop_random_text_hat_monitor(self):
        job = self._random_text_hat_monitor_job
        self._random_text_hat_monitor_job = None
        self._random_text_hat_saw_game = False

        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass

    def _poll_random_text_hat_monitor(self):
        # This callback exists only while the option is enabled.
        self._random_text_hat_monitor_job = None

        if not self.random_text_hat_enabled.get():
            return

        running = is_tower_running()

        if running:
            if not self._random_text_hat_saw_game:
                self._random_text_hat_saw_game = True
                self.random_text_hat_status.set(
                    "On - Tower Unite is running"
                )

        elif self._random_text_hat_saw_game:
            # A running -> stopped transition means one game session just ended.
            self._random_text_hat_saw_game = False
            self.random_text_hat_status.set(
                "On - game closed; choosing next Text Hat..."
            )
            self._randomize_text_hat_after_session()

        else:
            self.random_text_hat_status.set(
                "On - waiting for Tower Unite to start"
            )

        self._schedule_random_text_hat_monitor()

    def _read_text_hat_preset_data(self, path):
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception:
            return None

        if not isinstance(data, dict) or "text" not in data:
            return None
        return data

    def _choose_random_text_hat_preset(self):
        self.refresh_text_hat_preset_list()

        candidates = self._eligible_text_hat_presets()

        if not candidates:
            return None

        # Prefer a preset that differs from what Game.ini currently contains.
        current_text = self.values.get("Item.TextHatText", "")
        current_color = self.values.get("Item.TextHatColor")

        different = []
        for item in candidates:
            _name, path, data = item
            preset_text = str(data.get("text", ""))

            if "text_color" in data:
                preset_color = data.get("text_color")
                same_color = (
                    (preset_color is None and current_color is None)
                    or preset_color == current_color
                )
                same = preset_text == current_text and same_color
            else:
                same = preset_text == current_text

            if not same:
                different.append(item)

        pool = different or candidates

        # Also avoid selecting the exact same preset twice in a row when possible.
        if self._random_text_hat_last_path is not None and len(pool) > 1:
            filtered = [
                item
                for item in pool
                if Path(item[1]) != Path(self._random_text_hat_last_path)
            ]
            if filtered:
                pool = filtered

        return random.choice(pool)

    def randomize_text_hat_now(self):
        if is_tower_running():
            messagebox.showwarning(
                APP_NAME,
                "Close Tower Unite before randomizing the Text Hat preset."
            )
            return

        if not self._confirm_discard():
            return
        result = self._apply_random_text_hat_preset()
        if result:
            name = result
            self.status.set(
                f'Random Text Hat preset "{name}" applied to Game.ini.'
            )
            self._log_activity(f'Random Text Hat applied preset "{name}".')
            self._gremlin_say("Text Hat randomized. Fashion crime successfully randomized. ♡")
        else:
            self.status.set("No eligible Text Hat preset could be randomized.")

    def _randomize_text_hat_after_session(self):
        if self.is_dirty:
            self.random_text_hat_status.set("Skipped this session to keep your unsaved edits.")
            return
        # Never write while the game is still running.
        if is_tower_running():
            self.random_text_hat_status.set(
                "On - game is still running; waiting"
            )
            self._random_text_hat_saw_game = True
            return

        result = self._apply_random_text_hat_preset()
        if result:
            self.random_text_hat_status.set(
                f'On - next Text Hat: {result}'
            )
        else:
            self.random_text_hat_status.set(
                "On - could not choose/apply a Text Hat preset"
            )

    def _apply_random_text_hat_preset(self):
        choice = self._choose_random_text_hat_preset()
        if choice is None:
            return None

        display_name, preset_path, data = choice

        p = self.loaded_path
        if not p or not p.exists():
            try:
                p = Path(self.path.get()).expanduser()
            except Exception:
                p = None

        if not p or not p.exists():
            self.status.set(
                "Random Text Hat could not find Game.ini."
            )
            return None

        try:
            text, enc, nl = read_text_preserving(p)
            values = parse_key_values(text)
        except Exception as e:
            self.status.set(f"Random Text Hat could not read Game.ini: {e}")
            return None

        if "Item.TextHatText" not in values:
            self.status.set(
                "Random Text Hat skipped: Item.TextHatText is not in Game.ini."
            )
            return None

        updated = text
        changed = False

        new_text = str(data.get("text", ""))
        next_text, did = replace_key(
            updated,
            "Item.TextHatText",
            new_text,
        )
        if did and next_text != updated:
            changed = True
        updated = next_text

        if "text_color" in data:
            color_value = data.get("text_color")

            if color_value is None:
                if "Item.TextHatColor" in parse_key_values(updated):
                    next_text, did = delete_key(
                        updated,
                        "Item.TextHatColor",
                    )
                    if did and next_text != updated:
                        changed = True
                    updated = next_text

            elif "Item.TextHatColor" in parse_key_values(updated):
                next_text, did = replace_key(
                    updated,
                    "Item.TextHatColor",
                    str(color_value),
                )
                if did and next_text != updated:
                    changed = True
                updated = next_text

        if not changed:
            # The chosen preset already matches the file; still remember it.
            self._random_text_hat_last_path = Path(preset_path)
            self.text_hat_preset_var.set(display_name)
            return display_name

        try:
            self._ensure_original_backup(p)
            self._make_backup_for_path(p, "random_text_hat")
            write_text_preserving(p, updated, enc, nl, original=text)
        except Exception as e:
            self.status.set(
                f"Random Text Hat could not save Game.ini: {e}"
            )
            return None

        self._random_text_hat_last_path = Path(preset_path)
        self.text_hat_preset_var.set(display_name)

        # Refresh AngelTune from the just-written file and make that the new baseline.
        self.load_files(confirmed=True)
        self.text_hat_preset_var.set(display_name)
        self.update_dashboard()
        return display_name

    def _on_close(self):
        if self.is_dirty:
            leave = messagebox.askyesno(
                APP_NAME,
                "You have unsaved config changes.\n\nExit AngelTune and discard those changes?"
            )
            if not leave:
                return
        self._closing = True
        if self._external_watch_job is not None:
            try:
                self.after_cancel(self._external_watch_job)
            except Exception:
                pass
            self._external_watch_job = None
        self.random_text_hat_enabled.set(False)
        self._stop_random_text_hat_monitor()
        self._clear_recovery_state()
        self._save_tool_settings()
        self.destroy()

    # ---------------------------------------------------- Text Hat presets --
    def _text_hat_preset_dir(self, create=False):
        folder = self._preset_dir(create=create) / "TextHat"
        if create:
            folder.mkdir(parents=True, exist_ok=True)
        return folder

    def refresh_text_hat_preset_list(self):
        if not hasattr(self, "text_hat_preset_combo"):
            return

        folders = [self._text_hat_preset_dir(create=False)]
        legacy_folder = self._preset_base_dir() / LEGACY_PRESET_FOLDER_NAME / "TextHat"
        if legacy_folder not in folders:
            folders.append(legacy_folder)

        entries = []
        paths = {}

        for folder in folders:
            if not folder.exists():
                continue

            for path in sorted(folder.glob("*.json"), key=lambda p: p.name.lower()):
                display_name = path.stem
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(data, dict) and data.get("name"):
                        display_name = str(data["name"])
                except Exception:
                    pass

                unique_name = display_name
                n = 2
                while unique_name in paths:
                    unique_name = f"{display_name} ({n})"
                    n += 1

                paths[unique_name] = path
                entries.append(unique_name)

        self.text_hat_preset_paths = paths
        self.text_hat_preset_combo["values"] = entries

        current = self.text_hat_preset_var.get()
        if current not in paths:
            self.text_hat_preset_var.set(entries[0] if entries else "")
        self._update_text_hat_pool_status()

    def save_text_hat_preset(self):
        var = self.vars.get("Item.TextHatText")
        if var is None:
            return

        current_text = str(var.get())

        name = simpledialog.askstring(
            APP_NAME,
            "Text Hat preset name:",
            parent=self,
        )
        if name is None:
            return

        name = name.strip()
        if not name:
            messagebox.showwarning(APP_NAME, "Please enter a preset name.")
            return

        folder = self._text_hat_preset_dir(create=True)
        path = folder / self._safe_preset_filename(name)

        if path.exists():
            if not messagebox.askyesno(
                APP_NAME,
                f'A Text Hat preset named "{name}" already exists.\\n\\nOverwrite it?'
            ):
                return

        color_row = self.color_rows.get("Item.TextHatColor")
        current_color = color_row.value() if color_row is not None else None

        data = {
            "schema_version": 2,
            "type": "text_hat_text_color",
            "name": name,
            "text": current_text,
            "text_color": current_color,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "created_with": APP_VERSION,
        }

        try:
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            messagebox.showerror(
                APP_NAME,
                f"Could not save Text Hat preset:\\n{e}"
            )
            return

        self.refresh_text_hat_preset_list()

        for display_name, preset_path in self.text_hat_preset_paths.items():
            try:
                if preset_path.resolve() == path.resolve():
                    self.text_hat_preset_var.set(display_name)
                    break
            except Exception:
                pass

        self.status.set(f'Text Hat preset "{name}" saved.')
        self._log_activity(f'Text Hat preset "{name}" saved.')
        self._gremlin_say("Text Hat preset saved. Tiny hat, serious business. ♡")

    def apply_text_hat_preset(self):
        name = self.text_hat_preset_var.get().strip()
        path = self.text_hat_preset_paths.get(name)

        if not path:
            self.status.set("No Text Hat preset selected.")
            return

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            messagebox.showerror(
                APP_NAME,
                f"Could not read Text Hat preset:\\n{e}"
            )
            return

        if not isinstance(data, dict) or "text" not in data:
            messagebox.showerror(
                APP_NAME,
                "The selected Text Hat preset is invalid."
            )
            return

        var = self.vars.get("Item.TextHatText")
        if var is None:
            return

        var.set(str(data.get("text", "")))

        # v1.16+ presets can also carry the Text Hat color. Older v1.15
        # text-only presets deliberately leave the current color untouched.
        if "text_color" in data:
            color_row = self.color_rows.get("Item.TextHatColor")
            if color_row is not None:
                color_value = data.get("text_color")
                if color_value is None:
                    color_row.load_as_game_default()
                elif isinstance(color_value, str):
                    color_row.load(color_value)

        try:
            self.text_hat_entry.focus_set()
            self.text_hat_entry.icursor(tk.END)
        except Exception:
            pass

        self._mark_dirty()
        self.status.set(
            f'Text Hat preset "{data.get("name", name)}" loaded '
            "(text + color when stored). Click Save changes to write it to Game.ini."
        )

    def delete_text_hat_preset(self):
        name = self.text_hat_preset_var.get().strip()
        path = self.text_hat_preset_paths.get(name)

        if not path:
            self.status.set("No Text Hat preset selected.")
            return

        if not messagebox.askyesno(
            APP_NAME,
            f'Delete Text Hat preset "{name}"?'
        ):
            return

        try:
            path.unlink()
        except Exception as e:
            messagebox.showerror(
                APP_NAME,
                f"Could not delete Text Hat preset:\\n{e}"
            )
            return

        self.refresh_text_hat_preset_list()
        self.status.set(f'Text Hat preset "{name}" deleted.')

    # -------------------------------------------------------------- presets --
    def _preset_base_dir(self):
        if self.loaded_path and self.loaded_path.exists():
            return self.loaded_path.parent
        if self.loaded_user_settings_path and self.loaded_user_settings_path.exists():
            return self.loaded_user_settings_path.parent

        for raw in (self.path.get(), self.user_settings_path.get()):
            try:
                candidate = Path(raw).expanduser()
                if candidate.parent.exists():
                    return candidate.parent
            except Exception:
                pass

        return DEFAULT_PATH.parent

    def _preset_dir(self, create=False):
        folder = self._preset_base_dir() / PRESET_FOLDER_NAME
        if create:
            folder.mkdir(parents=True, exist_ok=True)
        return folder

    def _safe_preset_filename(self, name):
        cleaned = re.sub(r'[<>:"/\\\\|?*]+', "_", str(name)).strip().rstrip(". ")
        cleaned = re.sub(r"\\s+", " ", cleaned)
        if not cleaned:
            cleaned = "Preset"
        return cleaned[:80] + ".json"

    def refresh_preset_list(self):
        if not hasattr(self, "preset_combo"):
            return

        folders = [self._preset_dir(create=False)]
        legacy_folder = self._preset_base_dir() / LEGACY_PRESET_FOLDER_NAME
        if legacy_folder not in folders:
            folders.append(legacy_folder)

        entries = []
        paths = {}

        for folder in folders:
            if not folder.exists():
                continue

            for path in sorted(folder.glob("*.json"), key=lambda p: p.name.lower()):
                display_name = path.stem
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(data, dict) and data.get("name"):
                        display_name = str(data["name"])
                except Exception:
                    pass

                # Keep duplicate display names distinguishable.
                unique_name = display_name
                n = 2
                while unique_name in paths:
                    unique_name = f"{display_name} ({n})"
                    n += 1

                paths[unique_name] = path
                entries.append(unique_name)

        self.preset_paths = paths
        self.preset_combo["values"] = entries

        current = self.preset_var.get()
        if current not in paths:
            self.preset_var.set(entries[0] if entries else "")

    def _capture_preset_state(self):
        colors = {}
        for key, row in self.color_rows.items():
            colors[key] = row.value()

        normal_vars = {}
        for key, var in self.vars.items():
            try:
                normal_vars[key] = var.get()
            except Exception:
                pass

        gus_vars = {}
        for key, var in self.gus_vars.items():
            try:
                gus_vars[key] = var.get()
            except Exception:
                pass

        volumes = {}
        for key, var in self.volume_vars.items():
            try:
                volumes[key] = float(var.get())
            except Exception:
                pass

        regions = {
            key: bool(var.get())
            for key, var in self.region_vars.items()
        }

        return {
            "schema_version": PRESET_SCHEMA_VERSION,
            "created_with": APP_VERSION,
            "hud_style": self.hud_style.get(),
            "display_mode": self.display_mode.get(),
            "resolution_preset": self.resolution_preset.get(),
            "colors": colors,
            "game_vars": normal_vars,
            "game_user_settings_vars": gus_vars,
            "volumes_percent": volumes,
            "region_filters": regions,
        }

    def save_current_preset(self):
        if not self.loaded_path and not self.loaded_user_settings_path:
            messagebox.showwarning(
                APP_NAME,
                "Load Game.ini and/or GameUserSettings.ini before creating a preset."
            )
            return

        name = simpledialog.askstring(
            APP_NAME,
            "Preset name:",
            parent=self,
        )
        if name is None:
            return

        name = name.strip()
        if not name:
            messagebox.showwarning(APP_NAME, "Please enter a preset name.")
            return

        folder = self._preset_dir(create=True)
        filename = self._safe_preset_filename(name)
        path = folder / filename

        if path.exists():
            if not messagebox.askyesno(
                APP_NAME,
                f'A preset named "{name}" already exists.\\n\\nOverwrite it?'
            ):
                return

        data = self._capture_preset_state()
        data["name"] = name
        data["saved_at"] = datetime.now().isoformat(timespec="seconds")

        try:
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not save preset:\\n{e}")
            return

        self.refresh_preset_list()

        # Select the just-saved preset even if its sanitized filename differs.
        for display_name, preset_path in self.preset_paths.items():
            try:
                if preset_path.resolve() == path.resolve():
                    self.preset_var.set(display_name)
                    break
            except Exception:
                pass

        self.status.set(f'Preset "{name}" saved.')
        self._log_activity(f'Preset "{name}" saved.')
        self._gremlin_say("Preset saved. Hoarding configurations responsibly. :3")
        messagebox.showinfo(
            APP_NAME,
            f'Preset "{name}" saved.\\n\\n'
            "It stores the editable values currently shown in the tool."
        )

    def _set_tk_var_from_preset(self, var, value):
        try:
            if isinstance(var, tk.BooleanVar):
                if isinstance(value, str):
                    var.set(value.strip().lower() == "true")
                else:
                    var.set(bool(value))
            else:
                var.set(value)
        except Exception:
            pass

    def apply_selected_preset(self):
        name = self.preset_var.get().strip()
        path = self.preset_paths.get(name)
        if not path:
            if name:
                self.refresh_preset_list()
                path = self.preset_paths.get(self.preset_var.get())
            if not path:
                self.status.set("No preset selected.")
                return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not read preset:\n{e}")
            return
        if not isinstance(data, dict):
            messagebox.showerror(APP_NAME, "The selected preset is invalid.")
            return

        shown_name = str(data.get("name", name))
        before = self._capture_editor_snapshot()
        old_suppress = self._suppress_dirty
        self._suppress_dirty = True
        try:
            self._apply_full_preset_payload(data, mark_dirty=False)
            after = self._capture_editor_snapshot()
            self._restore_editor_snapshot(before)
        finally:
            self._suppress_dirty = old_suppress

        rows = self._snapshot_change_rows_between(before, after)
        if not self._confirm_preset_preview(shown_name, rows):
            self.status.set(f'Preset "{shown_name}" preview cancelled.')
            return

        self._apply_full_preset_payload(data, mark_dirty=True)
        self.status.set(
            f'Preset "{shown_name}" loaded into the editor. Click Save changes to write it to the INI files.'
        )
        self._log_activity(f'Preset "{shown_name}" applied to the editor ({len(rows)} change(s)).')
        self._gremlin_say("Preset applied. Config makeover pending save. ♡")

    def delete_selected_preset(self):
        name = self.preset_var.get().strip()
        path = self.preset_paths.get(name)
        if not path:
            self.status.set("No preset selected.")
            return

        if not messagebox.askyesno(
            APP_NAME,
            f'Delete preset "{name}"?'
        ):
            return

        try:
            path.unlink()
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not delete preset:\\n{e}")
            return

        self.refresh_preset_list()
        self.status.set(f'Preset "{name}" deleted.')

    def _preset_import_summary(self, data, fallback_name="Preset"):
        preset_type = str(data.get("type", "")).strip()
        name = str(data.get("name") or fallback_name)
        created_with = str(data.get("created_with", "unknown"))
        share = data.get("share_pack", {}) if isinstance(data.get("share_pack"), dict) else {}

        lines = [f"Name: {name}"]
        if preset_type in {"text_hat_text", "text_hat_text_color"}:
            lines.append("Type: Text Hat preset")
            lines.append(f"Text: {str(data.get('text', ''))[:120]}")
            lines.append("Stored color: yes" if "text_color" in data else "Stored color: no")
        else:
            lines.append("Type: Full AngelTune preset")
            counts = [
                ("Game settings", len(data.get("game_vars", {}))),
                ("GameUserSettings", len(data.get("game_user_settings_vars", {}))),
                ("Colors", len(data.get("colors", {}))),
                ("Volumes", len(data.get("volumes_percent", {}))),
                ("Regions", len(data.get("region_filters", {}))),
            ]
            lines.extend(f"{label}: {count}" for label, count in counts if count)
            if data.get("hud_style"):
                lines.append(f"HUD style: {data.get('hud_style')}")
            if data.get("display_mode"):
                lines.append(f"Display mode: {data.get('display_mode')}")
        lines.append(f"Created with: {created_with}")
        if share:
            if share.get("author"):
                lines.append(f"Shared by: {share.get('author')}")
            if share.get("description"):
                lines.append(f"Description: {share.get('description')}")
            if share.get("exported_with"):
                lines.append(f"Exported with AngelTune {share.get('exported_with')}")
        return "\n".join(lines)

    def _export_preset_path(self, source_path, display_name):
        if not source_path or not Path(source_path).exists():
            messagebox.showinfo(APP_NAME, "Select a preset to export first.")
            return
        try:
            data = json.loads(Path(source_path).read_text(encoding="utf-8"))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not read preset:\n{e}")
            return
        if not isinstance(data, dict):
            messagebox.showerror(APP_NAME, "The selected preset is not valid JSON.")
            return

        author = simpledialog.askstring(
            APP_NAME,
            "Optional name/author for the Share Pack (Cancel = blank):",
            parent=self,
        )
        if author is None:
            author = ""
        description = simpledialog.askstring(
            APP_NAME,
            "Optional short description (Cancel = blank):",
            parent=self,
        )
        if description is None:
            description = ""

        export_data = dict(data)
        export_data["share_pack"] = {
            "format": "AngelTune Share Pack",
            "exported_with": APP_VERSION,
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "author": author.strip(),
            "description": description.strip(),
        }

        suggested = self._safe_preset_filename(display_name).replace(".json", "_AngelTune.json")
        destination = filedialog.asksaveasfilename(
            title="Export AngelTune Share Pack",
            defaultextension=".json",
            initialfile=suggested,
            filetypes=[("AngelTune preset", "*.json"), ("All files", "*.*")],
        )
        if not destination:
            return
        try:
            Path(destination).write_text(
                json.dumps(export_data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not export preset:\n{e}")
            return
        self.status.set(f'Exported Share Pack "{display_name}".')
        messagebox.showinfo(APP_NAME, "AngelTune Share Pack exported successfully.")

    def export_selected_preset(self):
        name = self.preset_var.get().strip()
        path = self.preset_paths.get(name)
        self._export_preset_path(path, name or "Preset")

    def export_selected_text_hat_preset(self):
        name = self.text_hat_preset_var.get().strip()
        path = self.text_hat_preset_paths.get(name)
        self._export_preset_path(path, name or "TextHat")

    def import_preset_file(self):
        selected = filedialog.askopenfilename(
            title="Import AngelTune preset",
            filetypes=[
                ("AngelTune / JSON preset", "*.json"),
                ("All files", "*.*"),
            ],
        )
        if not selected:
            return
        source = Path(selected)
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not read preset JSON:\n{e}")
            return
        if not isinstance(data, dict):
            messagebox.showerror(APP_NAME, "This file is not a valid AngelTune preset.")
            return

        preset_type = str(data.get("type", "")).strip()
        if preset_type in {"text_hat_text", "text_hat_text_color"}:
            if "text" not in data:
                messagebox.showerror(APP_NAME, "This Text Hat preset is missing its text value.")
                return
            destination_dir = self._text_hat_preset_dir(create=True)
            is_text_hat = True
        else:
            known_sections = {
                "hud_style",
                "display_mode",
                "resolution_preset",
                "colors",
                "game_vars",
                "game_user_settings_vars",
                "volumes_percent",
                "region_filters",
            }
            if not any(key in data for key in known_sections):
                messagebox.showerror(
                    APP_NAME,
                    "This JSON file does not look like a compatible AngelTune preset."
                )
                return
            destination_dir = self._preset_dir(create=True)
            is_text_hat = False

        preview = self._preset_import_summary(data, source.stem)
        if not messagebox.askyesno(
            APP_NAME,
            "Preset preview\n\n" + preview + "\n\nImport this preset?"
        ):
            return

        display_name = str(data.get("name") or source.stem).strip() or source.stem
        filename = self._safe_preset_filename(display_name)
        destination = destination_dir / filename
        if destination.exists():
            if not messagebox.askyesno(
                APP_NAME,
                f'A preset named "{display_name}" already exists.\n\nOverwrite it?'
            ):
                return
        try:
            destination.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not import preset:\n{e}")
            return

        if is_text_hat:
            self.refresh_text_hat_preset_list()
            for name, path in self.text_hat_preset_paths.items():
                try:
                    if path.resolve() == destination.resolve():
                        self.text_hat_preset_var.set(name)
                        break
                except Exception:
                    pass
            self.status.set(f'Imported Text Hat preset "{display_name}".')
        else:
            self.refresh_preset_list()
            for name, path in self.preset_paths.items():
                try:
                    if path.resolve() == destination.resolve():
                        self.preset_var.set(name)
                        break
                except Exception:
                    pass
            self.status.set(f'Imported preset "{display_name}". Select Apply to load it.')
        messagebox.showinfo(APP_NAME, f'Preset "{display_name}" imported successfully.')

    def open_preset_folder(self):
        folder = self._preset_dir(create=True)
        try:
            if os.name == "nt":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not open preset folder:\\n{e}")

    def _backup_dir_for_path(self, path: Path):
        backup_dir = path.parent / BACKUP_FOLDER_NAME
        backup_dir.mkdir(parents=True, exist_ok=True)
        return backup_dir

    def _original_backup_path(self, path: Path):
        return self._backup_dir_for_path(path) / (path.name + ".angeltune.original.bak")

    def _legacy_original_backup_candidates(self, path: Path):
        return [
            path.parent / LEGACY_BACKUP_FOLDER_NAME / (path.name + ".tuctool.original.bak"),
            path.with_name(path.name + ".tuctool.original.bak"),
        ]

    def _ensure_original_backup(self, path: Path):
        target = self._original_backup_path(path)
        if target.exists():
            return target

        # Preserve the earliest known original backup from pre-AngelTune builds.
        for legacy in self._legacy_original_backup_candidates(path):
            if legacy.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(legacy, target)
                return target

        shutil.copy2(path, target)
        return target

    def _make_backup_for_path(self, path: Path, kind="manual"):
        if not path or not path.exists():
            raise FileNotFoundError("Config file does not exist.")
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_dir = self._backup_dir_for_path(path)
        # mkstemp uses exclusive creation, including for simultaneous backups.
        backup = None
        try:
            with path.open("rb") as source, tempfile.NamedTemporaryFile(
                dir=backup_dir, prefix=f"{path.name}.angeltune.{kind}.{ts}.",
                suffix=".bak", delete=False
            ) as handle:
                backup = Path(handle.name)
                shutil.copyfileobj(source, handle)
                handle.flush()
                os.fsync(handle.fileno())
            return backup
        except Exception:
            if backup is not None:
                backup.unlink(missing_ok=True)
            raise

    def _restore_config_bytes(self, backup, target):
        data = backup.read_bytes()
        expected = target.read_bytes() if target.exists() else None
        if expected is not None:
            self._make_backup_for_path(target, "before_restore")
        atomic_config_write(target, data, expected=expected)

    def open_backup_folder(self):
        source = self.loaded_path or self.loaded_user_settings_path

        if source and source.exists():
            folder = self._backup_dir_for_path(source)
        else:
            folder = DEFAULT_PATH.parent / BACKUP_FOLDER_NAME
            folder.mkdir(parents=True, exist_ok=True)

        try:
            if os.name == "nt":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not open backup folder:\\n{e}")

    def _make_backup(self, kind="manual"):
        if not self.loaded_path:
            raise FileNotFoundError("Load a Game.ini first.")
        return self._make_backup_for_path(self.loaded_path, kind)

    def create_manual_backup(self):
        paths = [p for p in [self.loaded_path, self.loaded_user_settings_path] if p and p.exists()]
        if not paths:
            messagebox.showwarning(APP_NAME, "Load a config file first.")
            return

        if is_tower_running():
            proceed = messagebox.askyesno(
                APP_NAME,
                "Tower Unite appears to be running.\n\n"
                "For the cleanest backup it is better to close the game first.\n\n"
                "Create the backup anyway?"
            )
            if not proceed:
                return

        backups = []
        try:
            for p in paths:
                backups.append(self._make_backup_for_path(p, "manual"))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not create backup:\n{e}")
            return

        self.status.set("Manual backup created for: " + ", ".join(p.name for p in paths))
        self.refresh_backup_history()
        self.update_dashboard()
        self._log_activity(
            "Manual backup created for " + ", ".join(p.name for p in paths) + "."
        )
        self._gremlin_say("Backup created. Responsible behavior detected. Weird. ♡")
        messagebox.showinfo(
            APP_NAME,
            "Backup created successfully:\n\n" + "\n".join(b.name for b in backups)
        )

    def _check_save_targets(self, game_keys, gus_keys):
        targets = [
            (game_keys, self.loaded_path, self.path, self.original_text, self.encoding, "Game.ini"),
            (gus_keys, self.loaded_user_settings_path, self.user_settings_path,
             self.user_settings_original_text, self.user_settings_encoding, "GameUserSettings.ini"),
        ]
        for keys, path, selected, text, enc, name in targets:
            if not keys:
                continue
            if not path or path.resolve() != Path(selected.get()).expanduser().resolve():
                raise ValueError(f"Reload {name} before saving changes to this path.")
            require_unchanged(path, config_bytes(text, enc))

    def save_changes(self):
        if not self.loaded_path and not self.loaded_user_settings_path:
            messagebox.showwarning(APP_NAME, "Load Game.ini and/or GameUserSettings.ini first.")
            return

        if is_tower_running():
            proceed = messagebox.askyesno(
                APP_NAME,
                "Tower Unite appears to be running.\n\n"
                "The game may overwrite its config files while it is open.\n"
                "It is safer to close Tower Unite first.\n\n"
                "Save anyway?"
            )
            if not proceed:
                return

        try:
            game_changes = self.collect_changes() if self.loaded_path else {}
            gus_changes = self.collect_user_settings_changes() if self.loaded_user_settings_path else {}
        except ValueError as e:
            messagebox.showerror(APP_NAME, str(e))
            return

        summaries = []
        backups = []
        changed_game_keys, changed_gus_keys = self._changed_editor_keys()
        pending_rows, _pending_error = self._collect_change_rows()

        # Check both pending targets before changing either file. A second byte
        # comparison happens after staging each write, immediately before replace.
        try:
            self._check_save_targets(changed_game_keys, changed_gus_keys)
        except (OSError, ValueError, RuntimeError) as exc:
            messagebox.showwarning(APP_NAME, f"Save stopped. Your edits are still in the editor.\n\n{exc}")
            return

        # ---- Game.ini ----
        if self.loaded_path:
            text = self.original_text
            changed_count = 0
            missing = []
            for key, value in game_changes.items():
                if key not in changed_game_keys:
                    continue
                if value is None:
                    if key not in self.values:
                        continue
                    new_text, did = delete_key(text, key)
                else:
                    if key not in self.values:
                        missing.append(key)
                        continue
                    new_text, did = replace_key(text, key, value)

                if did:
                    if new_text != text:
                        changed_count += 1
                    text = new_text

            if changed_count:
                p = self.loaded_path
                try:
                    self._ensure_original_backup(p)
                    auto_backup = self._make_backup_for_path(p, "auto")
                    text = write_text_preserving(
                        p, text, self.encoding, self.newline, original=self.original_text
                    )
                except Exception as e:
                    messagebox.showerror(APP_NAME, f"Could not save Game.ini:\n{e}")
                    return
                backups.append(auto_backup.name)
                self.original_text = text
                self.values = parse_key_values(text)
                self._refresh_info_views()
                self._refresh_emote_id_reference()
                summaries.append(f"Game.ini: {changed_count} change(s)")
                if missing:
                    summaries.append(f"Game.ini skipped {len(missing)} absent key(s)")

        # ---- GameUserSettings.ini ----
        if self.loaded_user_settings_path:
            text = self.user_settings_original_text
            changed_count = 0
            missing = []
            for key, value in gus_changes.items():
                if key not in changed_gus_keys:
                    continue
                if key not in self.user_settings_values:
                    missing.append(key)
                    continue
                new_text, did = replace_key(text, key, value)
                if did:
                    if new_text != text:
                        changed_count += 1
                    text = new_text

            if changed_count:
                p = self.loaded_user_settings_path
                try:
                    self._ensure_original_backup(p)
                    auto_backup = self._make_backup_for_path(p, "auto")
                    text = write_text_preserving(
                        p, text, self.user_settings_encoding, self.user_settings_newline,
                        original=self.user_settings_original_text,
                    )
                except Exception as e:
                    prior = "Game.ini was saved. " if summaries else ""
                    messagebox.showerror(APP_NAME, prior + f"Could not save GameUserSettings.ini:\n{e}")
                    return
                backups.append(auto_backup.name)
                self.user_settings_original_text = text
                self.user_settings_values = parse_key_values(text)
                for key, var in getattr(self, "gus_info_labels", {}).items():
                    var.set(self.user_settings_values.get(key, "-"))
                for key, var in getattr(self, "advanced_gus_labels", {}).items():
                    var.set(self.user_settings_values.get(key, "-"))
                summaries.append(f"GameUserSettings.ini: {changed_count} change(s)")
                if missing:
                    summaries.append(f"GameUserSettings.ini skipped {len(missing)} absent key(s)")

        if not summaries:
            self.status.set("No changes to save.")
            self._set_clean_baseline()
            return

        self.status.set(" | ".join(summaries))
        self._set_clean_baseline()
        self._clear_recovery_state()
        self._remember_loaded_mtimes()
        if self.auto_cleanup_backups.get():
            self._cleanup_old_auto_backups(silent=True)
        self.refresh_backup_history()
        self.update_dashboard()
        saved_rows = list(pending_rows)
        saved_count = len(saved_rows)

        if saved_count:
            saved_keys = [row[1] for row in saved_rows]
            if saved_count <= 5:
                activity_message = (
                    f"Saved {saved_count} config change(s) - "
                    + ", ".join(saved_keys)
                )
            else:
                activity_message = (
                    f"Saved {saved_count} config changes - double-click for details."
                )

            details = self._format_change_details(
                saved_rows,
                f"Saved {saved_count} config change(s)",
            )
            self._log_activity(
                activity_message,
                details=details,
            )
        else:
            self._log_activity("Saved config changes: " + " | ".join(summaries))

        self._gremlin_say("Changes saved. Config gremlin successfully supervised. ♡")
        messagebox.showinfo(
            APP_NAME,
            "Changes saved.\n\nAutomatic backups created before writing:\n"
            + ("\n".join(backups) if backups else "No file required a backup.")
        )

    def restore_backup(self):
        paths = [p for p in [self.loaded_path, self.loaded_user_settings_path] if p and p.exists()]
        if not paths:
            messagebox.showwarning(APP_NAME, "Load a config file first.")
            return

        if is_tower_running():
            messagebox.showwarning(APP_NAME, "Close Tower Unite before restoring backups.")
            return

        restore_pairs = []
        for p in paths:
            backup_dir = self._backup_dir_for_path(p)

            # AngelTune backups use .angeltune.* in AngelTune_Backups.
            # Older .tuctool.* backups remain restorable from both the legacy
            # backup folder and the config directory.
            candidates = list(backup_dir.glob(p.name + ".angeltune.*.bak"))
            candidates.extend(backup_dir.glob(p.name + ".tuctool.*.bak"))

            legacy_dir = p.parent / LEGACY_BACKUP_FOLDER_NAME
            if legacy_dir.exists():
                candidates.extend(legacy_dir.glob(p.name + ".tuctool.*.bak"))

            candidates.extend(p.parent.glob(p.name + ".tuctool.*.bak"))

            # De-duplicate in case paths ever overlap.
            unique = {str(item.resolve()): item for item in candidates}
            backups = sorted(
                unique.values(),
                key=lambda x: x.stat().st_mtime,
                reverse=True,
            )
            if backups:
                restore_pairs.append((p, backups[0]))

        if not restore_pairs:
            messagebox.showinfo(APP_NAME, "No AngelTune backups were found.")
            return

        detail = "\n".join(f"{p.name}  ←  {b.name}" for p, b in restore_pairs)
        if not messagebox.askyesno(APP_NAME, "Restore the latest backup(s)?\n\n" + detail):
            return

        try:
            if not self._confirm_discard():
                return
            for p, backup in restore_pairs:
                self._restore_config_bytes(backup, p)
            self.load_files(confirmed=True)
            self.status.set("Restored latest backup(s).")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Restore failed:\n{e}")


def check_packaged_ui():
    """Launch the actual Tk application against temporary fixtures before release."""
    if not CHECK_UI or Path(_check_folder.name) not in DEFAULT_PATH.parents:
        raise RuntimeError("UI checks require a separate temporary profile.")
    DEFAULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_PATH.write_bytes(config_bytes(
        'Graphics.FOV=90\r\nLobby.QuestProgress=(Quests=(('
        'Name="Holiday2023.SnowHat",State=STARTED,ProgressIDs=("Hat1")),'
        '(Name="Halloween2020.JackOLantern",State=COMPLETED)))\r\n',
        "utf-16-le-bom"))
    DEFAULT_USER_SETTINGS_PATH.write_bytes(b"ResolutionSizeX=1920\r\nResolutionSizeY=1080\r\n")
    errors = []
    app = App()
    try:
        app.withdraw()
        app.report_callback_exception = lambda typ, err, tb: errors.append(str(err))
        app.load_files(confirmed=True)
        app._select_tab_by_name("Events")
        for theme in THEME_LABELS:
            app.ui_theme = theme
            app.apply_ui_theme()
            app.update_idletasks()
        if str(app.tabs.select()) != str(app.tab_infos["Events"]["outer"]):
            raise RuntimeError("Could not select the Events tab")
        app._toggle_event_panel("Details")
        app._read_events_only()
        if app.collect_changes().get("Graphics.FOV") != "90.000000":
            raise RuntimeError("Could not read the test FOV")
        if ("1 / 25" not in app.christmas_widgets[0][0].get()
                or "131 / 131" not in app.quest_progress_vars["lanterns"].get()
                or "Hat1" not in app.event_browser_text.get("1.0", "end")
                or app.loaded_user_settings_path != DEFAULT_USER_SETTINGS_PATH):
            raise RuntimeError("Could not read the bundled UI test fixtures")
        if errors:
            raise RuntimeError(", ".join(errors))
    finally:
        app.destroy()


if __name__ == "__main__":
    if CHECK_UI:
        try:
            check_packaged_ui()
        finally:
            _check_folder.cleanup()
    else:
        app = App()
        app.mainloop()
