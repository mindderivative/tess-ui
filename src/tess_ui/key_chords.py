"""Key chords as text: `Ctrl+Alt+Shift+Meta+Key`, as the `KeyChordField` widget writes and reads them.

A chord is its modifiers, always in the order Ctrl, Alt, Shift, Meta, and then one key, last, the parts joined by `+`: `Ctrl+Shift+F1`, `Alt+Left`, `Meta+Space`, `Ctrl+A`. A named key is in title
case (`Escape`, `Enter`, `Backspace`, `Tab`, `Space`, `Delete`, `Insert`, `Home`, `End`, `PageUp`, `PageDown`, `Left`, `Right`, `Up`, `Down`, and `Plus`, `Minus`, `Comma`, `Period` for the characters that
are hard to write in a `+`-joined text), a function key is `F1` to `F24`, a letter is a capital and any other single character is itself. The media and hardware keys are written with the X key names without the `XF86` prefix: `AudioRaiseVolume`, `AudioLowerVolume`, `AudioMute`, `AudioMicMute`, `AudioPlay`, `AudioPause`, `AudioStop`, `AudioNext`, `AudioPrev`, `MonBrightnessUp`, `MonBrightnessDown`.

`normalise(text)` reads a chord written any way a person might (`ctrl+shift+f1`, `Control + Return`, `super+pgup`: any case, `Control`, `Option`, `Super`, `Win` and `Cmd` as modifier names, `Esc`, `Return`, `Del`,
`PgUp` and the engine's own `arrow_left` as key names, the media and hardware keys with or without the X prefix (`XF86AudioMute` is `AudioMute`), spaces around the `+`) and returns the canonical text, or `None` when it is not a chord. `from_event(key, ...)` builds the chord for a key press as the engine reports
it. Both use the one table below, so what is recorded and what is typed come out the same.
"""

from __future__ import annotations

from tess_ui.i18n import N_, translate

__all__ = ["MODIFIERS", "canonical_key", "display", "from_event", "is_modifier_key", "modifier_of", "normalise", "word"]

#: The modifiers, in the order they are written.
MODIFIERS = ("Ctrl", "Alt", "Shift", "Meta")

_MODIFIER_NAMES = {
    "ctrl": "Ctrl", "control": "Ctrl", "ctl": "Ctrl",
    "alt": "Alt", "option": "Alt", "opt": "Alt",
    "shift": "Shift",
    "meta": "Meta", "super": "Meta", "win": "Meta", "windows": "Meta", "cmd": "Meta", "command": "Meta",
}

#: A key's name with no case and no `_`, `-` or space, and the canonical name it stands for.
_NAMED_KEYS = {
    "escape": "Escape", "esc": "Escape",
    "backspace": "Backspace", "bksp": "Backspace",
    "enter": "Enter", "return": "Enter",
    "tab": "Tab",
    "space": "Space", "spacebar": "Space",
    "delete": "Delete", "del": "Delete",
    "insert": "Insert", "ins": "Insert",
    "home": "Home", "end": "End",
    "pageup": "PageUp", "pgup": "PageUp", "prior": "PageUp",
    "pagedown": "PageDown", "pgdown": "PageDown", "pgdn": "PageDown", "next": "PageDown",
    "left": "Left", "arrowleft": "Left",
    "right": "Right", "arrowright": "Right",
    "up": "Up", "arrowup": "Up",
    "down": "Down", "arrowdown": "Down",
    "plus": "Plus", "minus": "Minus", "comma": "Comma", "period": "Period",
    # media and hardware keys, written with the X key names without their `XF86` prefix; the engine's own names for them (`audio_volume_up`, `media_play_pause`, ...) are read too
    "audioraisevolume": "AudioRaiseVolume", "audiovolumeup": "AudioRaiseVolume",
    "audiolowervolume": "AudioLowerVolume", "audiovolumedown": "AudioLowerVolume",
    "audiomute": "AudioMute", "audiovolumemute": "AudioMute",
    "audiomicmute": "AudioMicMute", "microphonevolumemute": "AudioMicMute",
    "audioplay": "AudioPlay", "mediaplay": "AudioPlay",
    "audiopause": "AudioPause", "mediapause": "AudioPause",
    "audiostop": "AudioStop", "mediastop": "AudioStop",
    "audionext": "AudioNext", "mediatracknext": "AudioNext",
    "audioprev": "AudioPrev", "mediatrackprevious": "AudioPrev",
    "monbrightnessup": "MonBrightnessUp", "brightnessup": "MonBrightnessUp",
    "monbrightnessdown": "MonBrightnessDown", "brightnessdown": "MonBrightnessDown",
}

#: The names of keys that are only modifiers (or locks), which the engine reports as keys of their own: pressing one does not finish a chord. The `_left` and `_right` forms are the same keys.
_MODIFIER_KEYS = frozenset({"shift", "control", "ctrl", "alt", "altgr", "altgraph", "meta", "super", "hyper", "os", "capslock", "numlock", "scrolllock", "fn", "fnlock", "symbol", "symbollock"})


#: The words a person reads for the modifiers and the named keys (the context is `key name`). A chord is stored and compared in the English form above; only what is shown, and what is typed
#: back into the key chord field, is in the language of the app (`display`, `normalise`).
_KEY_WORDS = (
    N_("Ctrl", context="key name"), N_("Alt", context="key name"), N_("Shift", context="key name"), N_("Meta", context="key name"), N_("Escape", context="key name"),
    N_("Backspace", context="key name"), N_("Enter", context="key name"), N_("Tab", context="key name"), N_("Space", context="key name"), N_("Delete", context="key name"),
    N_("Insert", context="key name"), N_("Home", context="key name"), N_("End", context="key name"), N_("PageUp", context="key name"), N_("PageDown", context="key name"),
    N_("Left", context="key name"), N_("Right", context="key name"), N_("Up", context="key name"), N_("Down", context="key name"), N_("Plus", context="key name"),
    N_("Minus", context="key name"), N_("Comma", context="key name"), N_("Period", context="key name"), N_("AudioRaiseVolume", context="key name"), N_("AudioLowerVolume", context="key name"),
    N_("AudioMute", context="key name"), N_("AudioMicMute", context="key name"), N_("AudioPlay", context="key name"), N_("AudioPause", context="key name"), N_("AudioStop", context="key name"),
    N_("AudioNext", context="key name"), N_("AudioPrev", context="key name"), N_("MonBrightnessUp", context="key name"), N_("MonBrightnessDown", context="key name"),
)


def word(name: str) -> str:
    """One part of a chord (a modifier on its own, or a named key) in the app's language; a letter, a digit or an F key is as it is."""
    return translate(name, context="key name") if name in _KEY_WORDS else name


def display(chord: str) -> str:
    """The canonical `chord` as it is shown in the app's language (`Ctrl+Shift+F1`, with `Strg` for `Ctrl` in a language that has it); text that is not a canonical chord is returned as it is.
    With no catalog the result is `chord` itself. `normalise` reads the shown form back."""
    if normalise(chord) != chord:
        return chord
    return "+".join(word(part) for part in chord.split("+"))


def _from_shown(part: str) -> str | None:
    """The English name of `part` when it is the word an app's language has for a modifier or named key (any case), else `None`."""
    wanted = part.lower()
    for name in _KEY_WORDS:
        if word(name).lower() == wanted:
            return name
    return None


def _wide(part: str) -> bool:
    """Whether `part` is one character that is not ASCII, which an app's language may use as the whole word for a key (Chinese, Japanese and Korean words are often one character)."""
    return len(part) == 1 and not part.isascii()


def _squash(name: str) -> str:
    return name.lower().replace("_", "").replace("-", "").replace(" ", "")


def _named(name: str) -> str | None:
    """The canonical named key for `name`; the X key names are read with or without their `XF86` prefix, and written without it."""
    squashed = _squash(name)
    if squashed.startswith("xf86") and squashed[4:] in _NAMED_KEYS:
        squashed = squashed[4:]
        if not squashed.startswith(("audio", "monbrightness")):
            return None  # `XF86Home` is not a thing: only the media and hardware names take the prefix
    return _NAMED_KEYS.get(squashed)


def is_modifier_key(name: str) -> bool:
    """Whether the engine's key `name` is a modifier or a lock, which is no key of a chord (`shift`, `control_left`, `alt_graph`, `caps_lock`, ...)."""
    squashed = _squash(name)
    for suffix in ("left", "right"):
        if squashed.endswith(suffix) and squashed[: -len(suffix)] in _MODIFIER_KEYS:
            return True
    return squashed in _MODIFIER_KEYS


def modifier_of(name: str) -> str | None:
    """The modifier (`Ctrl`, `Alt`, `Shift` or `Meta`) the engine's key `name` is, or `None` for any other key, a lock included (`control_left` is `Ctrl`, `caps_lock` is `None`)."""
    squashed = _squash(name)
    for suffix in ("left", "right"):
        if squashed.endswith(suffix):
            squashed = squashed[: -len(suffix)]
            break
    if squashed in ("shift",):
        return "Shift"
    if squashed in ("control", "ctrl"):
        return "Ctrl"
    if squashed in ("alt", "altgr", "altgraph"):
        return "Alt"
    if squashed in ("meta", "super", "hyper", "os"):
        return "Meta"
    return None


def canonical_key(name: str) -> str | None:
    """The canonical name of the key `name` (as typed or as the engine reports it), or `None` when it is not a key a chord can have."""
    if name == " ":
        return "Space"
    if name == "+":
        return "Plus"
    if len(name) == 1 and name.isprintable():
        return name.upper()
    squashed = _squash(name)
    named = _named(name)
    if named is not None:
        return named
    if squashed.startswith("f") and squashed[1:].isdigit() and 1 <= int(squashed[1:]) <= 24 and squashed[1:] == str(int(squashed[1:])):
        return f"F{int(squashed[1:])}"
    return None


def _join(modifiers: set[str], key: str) -> str:
    return "+".join([*(m for m in MODIFIERS if m in modifiers), key])


def normalise(text: str) -> str | None:
    """`text` as the canonical chord, or `None` when it is not one: parts joined by `+` (spaces around them are fine), zero or more modifiers then exactly one key, a modifier named once at most.
    Any case is read. An empty text is not a chord (`None`): the empty shortcut is the caller's to allow."""
    parts = [part.strip() for part in text.split("+")]
    if len(parts) < 2 and not parts[0]:
        return None
    modifiers: set[str] = set()
    key: str | None = None
    for index, part in enumerate(parts):
        if not part:
            return None
        modifier = _MODIFIER_NAMES.get(part.lower())
        shown = _from_shown(part) if _wide(part) else None  # one character, not ASCII (`控`, `左`): the app's word for a key or modifier before the key of that character
        if modifier is None and index < len(parts) - 1 and (shown is not None or canonical_key(part) is None):
            modifier = _MODIFIER_NAMES.get((shown or _from_shown(part) or "").lower())  # the word of the app's language for a modifier
        if modifier is not None and index < len(parts) - 1:
            if modifier in modifiers:
                return None
            modifiers.add(modifier)
        elif index == len(parts) - 1:
            key = canonical_key(shown) if shown is not None else canonical_key(part)
            if key is None and (shown := shown or _from_shown(part)) is not None:  # the word of the app's language for a named key
                key = canonical_key(shown)
            if key is None:
                return None
        else:
            return None
    return _join(modifiers, key) if key is not None else None


def from_event(key: str, *, ctrl: bool = False, alt: bool = False, shift: bool = False, meta: bool = False) -> str | None:
    """The chord for the key press `key` (the engine's name for it) with the modifiers held, or `None` when `key` is a modifier of its own or a key a chord cannot have."""
    if is_modifier_key(key):
        return None
    name = canonical_key(key)
    if name is None:
        return None
    return _join({m for m, held in (("Ctrl", ctrl), ("Alt", alt), ("Shift", shift), ("Meta", meta)) if held}, name)
