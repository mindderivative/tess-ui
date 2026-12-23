"""Translation: `T(...)` in a view, gettext catalogs, and the locale an app runs in.

Source text is English. A message is looked up in the catalogs of the active locale and, when there is none, is shown as written, so an app with no catalogs
reads as it always did. The catalogs are plain gettext `.mo` files (`<dir>/<lang>/LC_MESSAGES/<domain>.mo`) read with the standard library, so the plural rules come from
each catalog's own header and no table of languages is kept here.

- `Translator`: the catalog directories per domain, the locale, the lookup. `translator` is the one the toolkit and `T` use.
- `translate(msgid, plural=None, n=None, context=None, params=None)`: the lookup, with `{name}` placeholders filled from `params` (and `n`). It never raises on data.
- `locale`: a `Signal` holding the locale name; the TEL function `T` reads it, so a bound text follows `set_locale`.
- `resolve_locale(explicit=None)`: the locale an app starts in (the explicit name, else `LC_ALL`, `LC_MESSAGES`, `LANG`, else `en`).
- `T(msgid, plural=None, n=None, context=None, **params)`: the TEL host function.
- `N_(msgid)`: marks a message in a table of words that is translated when it is used (`translate(WORDS[i])`), so a tool that collects messages finds it.
- `month_name`, `weekday_name`, `weekday_initial`: the names of the calendar in the locale (the toolkit's date pickers and `format_date` use them).
"""

from __future__ import annotations

import gettext
import os
from pathlib import Path
from typing import Any, Mapping

from loguru import logger

from tess_ui.reactive import Signal

__all__ = ["DOMAIN", "PACKAGE_LOCALE", "SOURCE_LOCALE", "N_", "Translator", "T", "languages", "locale", "month_name", "normalize", "resolve_locale", "set_locale", "translate", "translator",
           "weekday_initial", "weekday_name"]

#: The domain of the toolkit's own words; its catalogs ship in the wheel under `tess_ui/locale/`.
DOMAIN = "tess_ui"
PACKAGE_LOCALE = Path(__file__).parent.parent / "locale"
#: The locale of the source text: nothing is looked up for it.
SOURCE_LOCALE = "en"


def N_(msgid: str, context: str | None = None) -> str:  # noqa: N802 - the name gettext tools look for
    """`msgid` itself: marks a word in a table so it is collected for translation; it is translated where the table is read. A word that is looked up with a
    `context` is marked with the same one, written as a literal, or the extracted template lists it without the context and no catalog entry matches the lookup."""
    return msgid


_MONTHS = (N_("January"), N_("February"), N_("March"), N_("April"), N_("May"), N_("June"), N_("July"), N_("August"), N_("September"), N_("October"), N_("November"), N_("December"))
_MONTHS_SHORT = (N_("Jan", context="month abbreviation"), N_("Feb", context="month abbreviation"), N_("Mar", context="month abbreviation"), N_("Apr", context="month abbreviation"), N_("May", context="month abbreviation"), N_("Jun", context="month abbreviation"), N_("Jul", context="month abbreviation"), N_("Aug", context="month abbreviation"), N_("Sep", context="month abbreviation"), N_("Oct", context="month abbreviation"), N_("Nov", context="month abbreviation"), N_("Dec", context="month abbreviation"))
_WEEKDAYS = (N_("Monday"), N_("Tuesday"), N_("Wednesday"), N_("Thursday"), N_("Friday"), N_("Saturday"), N_("Sunday"))
_WEEKDAYS_SHORT = (N_("Mon", context="weekday abbreviation"), N_("Tue", context="weekday abbreviation"), N_("Wed", context="weekday abbreviation"), N_("Thu", context="weekday abbreviation"), N_("Fri", context="weekday abbreviation"), N_("Sat", context="weekday abbreviation"), N_("Sun", context="weekday abbreviation"))
#: The one-letter head of a weekday column: a message per day (with the day as its context), because many languages do not use the first letter of the name.
_WEEKDAY_INITIALS = (N_("M", context="Monday initial"), N_("T", context="Tuesday initial"), N_("W", context="Wednesday initial"), N_("T", context="Thursday initial"), N_("F", context="Friday initial"), N_("S", context="Saturday initial"), N_("S", context="Sunday initial"))


def normalize(name: str) -> str:
    """A locale name without its encoding and modifier, with `_` between language and region: `de_AT.UTF-8` and `de-AT@euro` are `de_AT`; empty, `C` and `POSIX` are `en`."""
    base = str(name).split(".")[0].split("@")[0].replace("-", "_").strip()
    if base in ("", "C", "POSIX"):
        return SOURCE_LOCALE
    language, _, region = base.partition("_")
    return language.lower() + ("_" + region.upper() if region else "")


def languages(name: str) -> list[str]:
    """The names to try for a locale, most specific first: `de_AT` gives `de_AT`, `de`."""
    full = normalize(name)
    language = full.partition("_")[0]
    return [full, language] if language != full else [full]


def resolve_locale(explicit: str | None = None, environ: Mapping[str, str] | None = None) -> str:
    """The locale to start in: `explicit`, else the first of `LC_ALL`, `LC_MESSAGES` and `LANG` that is set and not empty, else `en`."""
    if explicit:
        return normalize(explicit)
    env = os.environ if environ is None else environ
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = env.get(key, "")
        if value:
            return normalize(value)
    return SOURCE_LOCALE


class _Keep:
    """A placeholder with no value: it formats back as it was written, so a missing parameter leaves its `{name}` in the text."""

    def __init__(self, key: str, seen: list[str]) -> None:
        self.key = key
        self.seen = seen

    def __format__(self, spec: str) -> str:
        self.seen.append(self.key)
        return "{" + self.key + (":" + spec if spec else "") + "}"


class _Params(dict):
    def __init__(self, values: Mapping[str, Any]) -> None:
        super().__init__(values)
        self.missing: list[str] = []

    def __missing__(self, key: str) -> _Keep:
        return _Keep(key, self.missing)


class Translator:
    """Gettext catalogs per domain, and the locale they are read for.

    A domain is a name (`tess_ui` for the toolkit, an app's own for its words) with a directory holding `<lang>/LC_MESSAGES/<domain>.mo`. A message is looked up in the domains
    in order, the most recently added app domain first and the toolkit's last, and the first catalog that has it answers. `locale` is a `Signal`: whatever reads it while it
    runs (a bound `T(...)`) runs again when `set_locale` changes it."""

    def __init__(self, locale: str | None = None) -> None:
        self.locale = Signal(resolve_locale(locale))
        self._dirs: dict[str, Path] = {DOMAIN: PACKAGE_LOCALE}
        self._order: list[str] = [DOMAIN]
        self._loaded: dict[tuple[str, str], gettext.NullTranslations | None] = {}
        self._said: set[tuple[str, str]] = set()
        self._originals: dict[str, str] = {}  # a translation that was shown -> the message it is of (see `original`)

    def add_catalog_dir(self, domain: str, path: str | Path) -> None:
        """Reads the catalogs of `domain` from `path` (`<path>/<lang>/LC_MESSAGES/<domain>.mo`). An app's domain is looked in before the toolkit's."""
        self._dirs[domain] = Path(path)
        self._loaded = {key: value for key, value in self._loaded.items() if key[0] != domain}
        if domain in self._order:
            self._order.remove(domain)
        self._order.insert(0 if domain != DOMAIN else len(self._order), domain)

    def set_locale(self, name: str) -> None:
        """Changes the locale (`de`, `de_AT`, `de_AT.UTF-8`); everything that read `locale` runs again."""
        self.locale.set(normalize(name))

    def reset(self) -> None:
        """Back to the toolkit's own domain and the locale of the environment (what a fresh process has)."""
        self._dirs = {DOMAIN: PACKAGE_LOCALE}
        self._order = [DOMAIN]
        self._loaded = {}
        self._said = set()
        self._originals = {}
        self.locale.set(resolve_locale())

    def _catalog(self, domain: str, name: str) -> gettext.NullTranslations | None:
        key = (domain, name)
        if key not in self._loaded:
            found = None
            directory = self._dirs.get(domain)
            if directory is not None:
                try:
                    with open(directory / name / "LC_MESSAGES" / f"{domain}.mo", "rb") as file:
                        found = gettext.GNUTranslations(file)
                except (OSError, ValueError, UnicodeError, EOFError, SyntaxError) as exc:  # no catalog, or a broken one: the source text shows
                    if not isinstance(exc, FileNotFoundError):
                        logger.debug("i18n: catalog {} for {} could not be read: {}", domain, name, exc)
            self._loaded[key] = found
        return self._loaded[key]

    def _find(self, msgid: str, plural: str | None, n: int | None, context: str | None) -> str | None:
        """The translation from the first catalog that has one (the locale's language first, then its base language), or `None`."""
        for name in languages(self.locale.get()):
            if name == SOURCE_LOCALE:
                continue
            for domain in self._order:
                catalog = self._catalog(domain, name)
                if catalog is None:
                    continue
                if plural is None:
                    found = catalog.gettext(msgid) if context is None else catalog.pgettext(context, msgid)
                    missed = found == msgid
                else:
                    assert n is not None
                    found = catalog.ngettext(msgid, plural, n) if context is None else catalog.npgettext(context, msgid, plural, n)
                    missed = found in (msgid, plural)
                if not missed:
                    return found
        return None

    def translate(self, msgid: str, plural: str | None = None, n: int | float | None = None, context: str | None = None,
                  params: Mapping[str, Any] | None = None) -> str:
        """`msgid` in the locale (`plural` when `n` is not 1 in a language with no catalog), with `{name}` filled from `params` and `{n}` from `n`.

        A message with no translation is returned as written and noted once at debug level; nothing here raises on the data it is given. Giving `plural` without `n` is a call
        that cannot mean anything, and raises `ValueError`."""
        if plural is not None and n is None:
            raise ValueError("T: a plural needs n (T('{n} file', 'files', count))")
        count: int | None = None
        if n is not None:
            count = int(n) if float(n) == int(n) else 2
        found = self._find(msgid, plural, count, context)
        if found is None:
            if languages(self.locale.get())[-1] != SOURCE_LOCALE:  # English of any region is the text as written: nothing is missing
                self._note(("miss", msgid), "i18n: no {} translation of {!r}", self.locale.get(), msgid)
            found = msgid if plural is None or count == 1 else plural
        elif plural is None and not params and "{" not in found:
            self._originals[found] = msgid
        return self._fill(found, params, n)

    def original(self, text: str) -> str:
        """The message `text` is the translation of, as the source writes it, if `translate` has given `text` out (the last message that did); else `text`.
        Only messages with no plural and no parameters are remembered. A dock uses it to name a tab the same in every language."""
        return self._originals.get(text, text)

    def _fill(self, text: str, params: Mapping[str, Any] | None, n: int | float | None) -> str:
        if "{" not in text and "}" not in text:
            return text
        values = _Params(params or {})
        if n is not None and "n" not in values:
            values["n"] = n
        try:
            filled = text.format_map(values)
        except (ValueError, IndexError, KeyError, AttributeError, TypeError) as exc:  # a malformed placeholder in data: the text stays as it is
            self._note(("format", text), "i18n: {!r} could not be filled: {}", text, exc)
            return text
        for key in values.missing:
            self._note(("param", text + "\0" + key), "i18n: {!r} has no value for {{{}}}", text, key)
        return filled

    def _note(self, key: tuple[str, str], message: str, *args: Any) -> None:
        if key not in self._said:
            self._said.add(key)
            logger.debug(message, *args)


#: The translator the toolkit, `T` and `App` use.
translator = Translator()
#: The locale name, as a `Signal`: read it in an effect (or a bound expression through `T`) to follow `set_locale`.
locale = translator.locale


def set_locale(name: str) -> None:
    """Changes the locale of `translator`."""
    translator.set_locale(name)


def translate(msgid: str, plural: str | None = None, n: int | float | None = None, context: str | None = None, params: Mapping[str, Any] | None = None) -> str:
    """`Translator.translate` of the shared `translator`."""
    return translator.translate(msgid, plural, n, context, params)


def T(msgid: str, plural: str | None = None, n: int | float | None = None, context: str | None = None, **params: Any) -> str:  # noqa: N802 - the name views write
    """The text of a message in the app's locale: `T('Cancel')`, `T('{n} file', 'files', count)`, `T('Open', context='menu')`, `T('Hello, {name}', name=user)`.
    `plural` and `n` choose the form (a plural without `n` is an error); `context` tells two messages that read alike apart; each `{name}` in the text is filled from the
    keyword arguments, and `{n}` from `n`. A message with no translation is shown as written. It reads the locale, so a bound text follows `app.set_locale`."""
    return translator.translate(msgid, plural, n, context, params)


def month_name(month: int, short: bool = False) -> str:
    """The name of month `month` (1 to 12) in the locale; `short` is the abbreviation (`Mar`)."""
    if short:
        return translate(_MONTHS_SHORT[month - 1], context="month abbreviation")
    return translate(_MONTHS[month - 1])


def weekday_name(index: int, short: bool = False) -> str:
    """The name of weekday `index` (0 for Monday to 6) in the locale; `short` is the abbreviation (`Mon`)."""
    if short:
        return translate(_WEEKDAYS_SHORT[index], context="weekday abbreviation")
    return translate(_WEEKDAYS[index])


def weekday_initial(index: int) -> str:
    """The one letter that heads the column of weekday `index` (0 for Monday to 6) in the locale (`M`)."""
    return translate(_WEEKDAY_INITIALS[index], context=f"{_WEEKDAYS[index]} initial")

