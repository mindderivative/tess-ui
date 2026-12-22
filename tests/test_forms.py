"""`tess_ui.forms`: dirty and touched rules, when an error shows, cross-field checks, async checks (debounce, a stale answer, an exception, submit waiting), reset and commit, groups, translated messages."""

import pytest

from tess_ui import i18n
from tess_ui.forms import (Field, FieldGroup, Form, ThreadScheduler, async_validator, in_range, matches, max_length, min_length, one_of, pattern, required)
from tess_ui.i18n_tools import write_mo


class FakeScheduler:
    """Time and a worker by hand: `advance(ms)` fires the waits that are due, `run_work()` runs the queued checks and delivers their answers (`deliver=False` to hold them for `deliver()`)."""

    def __init__(self):
        self.now = 0
        self.waits = []  # [due, fn, cancelled]
        self.jobs = []  # (fn, done)
        self.answers = []

    def later(self, ms, fn):
        entry = [self.now + ms, fn, False]
        self.waits.append(entry)

        def cancel():
            entry[2] = True
        return cancel

    def work(self, fn, done):
        self.jobs.append((fn, done))

    def advance(self, ms):
        self.now += ms
        due = [w for w in self.waits if w[0] <= self.now and not w[2]]
        self.waits = [w for w in self.waits if w not in due]
        for w in due:
            w[1]()

    def run_work(self, deliver=True):
        jobs, self.jobs = self.jobs, []
        for fn, done in jobs:
            try:
                answer = (fn(), None)
            except BaseException as error:  # noqa: BLE001
                answer = (None, error)
            self.answers.append((done, answer))
        if deliver:
            self.deliver()

    def deliver(self):
        answers, self.answers = self.answers, []
        for done, (result, error) in answers:
            done(result, error)


def signup(scheduler=None, **kw):
    return Form([Field("email", validators=[required(), pattern(r"[^@\s]+@[^@\s]+")]), Field("password", validators=[min_length(8)]),
                 Field("confirm", validators=[matches("password")])], scheduler=scheduler or FakeScheduler(), **kw)


def test_dirty_follows_the_initial_value():
    form = Form([Field("name", "Ada")], scheduler=FakeScheduler())
    name = form.name
    assert not name.dirty.get() and not form.dirty.get()
    name.value.set("Bob")
    assert name.dirty.get() and form.dirty.get()
    name.value.set("Ada")
    assert not form.dirty.get()
    assert Form([Field("n", "x", initial="y")], scheduler=FakeScheduler()).n.dirty.get()


def test_an_error_shows_only_after_the_field_was_touched_or_a_submit_was_tried():
    form = signup()
    email = form.field("email")
    assert email.problem.get() == "This field is required"
    assert email.error.get() == "" and not email.show_error.get()
    email.touch()
    assert email.error.get() == "This field is required"
    assert form.field("password").error.get() == ""
    form.submit(lambda values: None)
    assert form.field("password").error.get() == ""  # an empty value passes min_length
    form.field("password").value.set("abc")
    assert form.field("password").error.get() == "Enter at least 8 characters"
    assert form.error_count.get() == 3  # email, password and confirm (abc is not "")


def test_typing_does_not_touch_and_a_fixed_value_clears_the_error():
    form = signup()
    email = form.email
    email.touch()
    email.value.set("a@b.c")
    assert email.error.get() == "" and email.valid.get()
    assert email.touched.get()
    form.password.value.set("x")
    assert not form.password.touched.get() and form.password.error.get() == ""


def test_cross_field_check_follows_the_other_field():
    form = signup()
    form.password.value.set("longenough")
    form.confirm.value.set("longenough")
    assert form.confirm.problem.get() == ""
    form.password.value.set("different!")
    assert form.confirm.problem.get() == "The values do not match"
    form.confirm.value.set("different!")
    assert form.confirm.problem.get() == ""


def test_built_in_validators():
    form = Form([Field("n")], scheduler=FakeScheduler())

    def run(validator, value):
        return validator(value, form)

    assert run(required(), "  ") and run(required(), None) and run(required(), []) and not run(required(), 0) and not run(required(), False)
    assert run(min_length(3), "ab") == "Enter at least 3 characters" and run(min_length(1), "") is None and not run(min_length(1), "a")
    assert run(max_length(2), "abc") == "Enter at most 2 characters" and run(max_length(1), "ab") == "Enter at most 1 character"
    assert run(pattern(r"\d+"), "12a") and not run(pattern(r"\d+"), "12") and not run(pattern(r"\d+"), "")
    assert run(in_range(1, 5), "7") == "Enter a value from 1 to 5" and not run(in_range(1, 5), " 3 ") and run(in_range(1, 5), "x") == "Enter a number"
    assert run(in_range(None, 5), 9) == "Enter a value of at most 5" and run(in_range(2), 1) == "Enter a value of at least 2"
    assert run(in_range(1, 5), True) == "Enter a number" and run(in_range(1, 5), float("nan")) == "Enter a number"
    assert run(one_of("ab"), "c") and not run(one_of(["a", "b"]), "a") and not run(one_of("ab"), "")
    assert run(required("Say it"), "") == "Say it"


def test_required_flag_puts_the_required_check_first():
    form = Form([Field("n", required=True, validators=[min_length(3)])], scheduler=FakeScheduler())
    assert form.n.problem.get() == "This field is required"
    form.n.value.set("ab")
    assert form.n.problem.get() == "Enter at least 3 characters"


def test_a_bad_field_or_validator_is_refused():
    for bad in ("", "9x", "_x", "a b"):
        with pytest.raises(ValueError, match="field name"):
            Field(bad)
    with pytest.raises(TypeError, match="validator"):
        Field("a", validators=["nope"])
    with pytest.raises(ValueError, match="two fields"):
        Form([Field("a"), Field("a")])
    with pytest.raises(KeyError, match="no field"):
        signup().field("nope")
    with pytest.raises(ValueError, match="debounce_ms"):
        async_validator(lambda v: None, -1)
    field = Field("x")
    Form([field], scheduler=FakeScheduler())
    with pytest.raises(ValueError, match="already in a form"):
        Form([field], scheduler=FakeScheduler())
    with pytest.raises(KeyError):
        Form([Field("a")], [FieldGroup("g", ["b"])], scheduler=FakeScheduler())


# -- async ---------------------------------------------------------------------------------------------------------------------------------------


def taken_form(calls, scheduler):
    def check(value):
        calls.append(value)
        return "Taken" if value == "ada" else None
    return Form([Field("user", validators=[min_length(2), async_validator(check, debounce_ms=300)])], scheduler=scheduler)


def test_an_async_check_waits_out_its_debounce_and_runs_off_the_event_thread():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    user = form.user
    user.value.set("ada")
    assert user.validating.get() and form.pending.get() and not user.valid.get()
    scheduler.advance(299)
    assert scheduler.jobs == [] and calls == []
    scheduler.advance(1)
    assert len(scheduler.jobs) == 1 and calls == []
    scheduler.run_work()
    assert calls == ["ada"] and user.problem.get() == "Taken" and not user.validating.get()
    user.touch()
    assert user.error.get() == "Taken"


def test_typing_again_restarts_the_wait_and_clears_the_old_answer():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    user = form.user
    user.value.set("ada")
    scheduler.advance(300)
    scheduler.run_work()
    assert user.problem.get() == "Taken"
    user.value.set("adam")
    assert user.problem.get() == "" and user.validating.get()
    scheduler.advance(200)
    user.value.set("adams")
    scheduler.advance(200)
    assert scheduler.jobs == []  # 200 ms after the last change: still waiting
    scheduler.advance(100)
    scheduler.run_work()
    assert calls == ["ada", "adams"] and user.valid.get()


def test_a_stale_answer_is_dropped():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    user = form.user
    user.value.set("ada")
    scheduler.advance(300)
    scheduler.run_work(deliver=False)  # the check ran; its answer is still on the way
    user.value.set("bob")
    scheduler.deliver()  # the "Taken" for "ada" lands now
    assert user.problem.get() == "" and user.validating.get()  # still waiting on "bob"
    scheduler.advance(300)
    scheduler.run_work()
    assert user.valid.get() and calls == ["ada", "bob"]


def test_the_async_check_is_skipped_while_a_sync_one_fails():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    form.user.value.set("a")
    assert not form.user.validating.get() and scheduler.waits == []
    assert form.user.problem.get() == "Enter at least 2 characters"


def test_an_exception_in_the_check_becomes_a_message():
    scheduler = FakeScheduler()

    def boom(value):
        raise RuntimeError("down")

    form = Form([Field("user", validators=[async_validator(boom, 0)])], scheduler=scheduler)
    form.user.value.set("x")
    scheduler.advance(0)
    scheduler.run_work()
    assert form.user.problem.get() == "Could not check this value" and not form.user.validating.get()


def test_submit_flushes_the_debounce_and_waits_for_the_answer():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    results = []
    form.user.value.set("bob")
    form.submit(lambda values: results.append(("valid", values)), lambda errors: results.append(("invalid", errors)))
    assert results == [] and len(scheduler.jobs) == 1  # no waiting for the 300 ms
    scheduler.run_work()
    assert results == [("valid", {"user": "bob"})]
    scheduler.advance(1000)
    assert scheduler.jobs == []  # the cancelled wait does not start a second check

    results.clear()
    form.user.value.set("ada")
    form.submit(lambda values: results.append("valid"), lambda errors: results.append(errors))
    scheduler.run_work()
    assert results == [{"user": "Taken"}]


def test_submit_checks_a_value_that_was_never_checked():
    scheduler = FakeScheduler()
    form = Form([Field("user", "ada", validators=[async_validator(lambda v: "Taken" if v == "ada" else None, 300)])], scheduler=scheduler)
    results = []
    form.submit(lambda values: results.append("valid"), lambda errors: results.append(errors))
    scheduler.run_work()
    assert results == [{"user": "Taken"}]


def test_a_waiting_submit_goes_on_when_a_new_value_fails_a_sync_check():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    results = []
    form.user.value.set("bob")
    form.submit(lambda values: results.append("valid"), lambda errors: results.append(errors))
    form.user.value.set("b")  # the check for "bob" is no longer wanted and "b" fails the sync check
    assert results == [{"user": "Enter at least 2 characters"}]


def test_submit_without_pending_checks_answers_at_once():
    form = signup()
    seen = []
    form.submit(seen.append, lambda errors: seen.append(sorted(errors)))
    assert seen == [["email"]]
    form.email.value.set("a@b.c")
    form.submit(seen.append)
    assert seen[-1] == {"email": "a@b.c", "password": "", "confirm": ""}
    assert form.attempted.get()
    Form([Field("x", validators=[required()])], scheduler=FakeScheduler()).submit(seen.append)  # no on_invalid: nothing called
    assert len(seen) == 2


# -- reset, commit, groups -----------------------------------------------------------------------------------------------------------------------


def test_reset_and_commit():
    form = signup()
    form.email.value.set("a@b.c")
    form.email.touch()
    form.submit(lambda values: None)
    form.reset()
    assert form.email.value.get() == "" and not form.email.touched.get() and not form.attempted.get() and not form.dirty.get()
    assert form.email.error.get() == ""
    form.email.value.set("a@b.c")
    form.commit()
    assert not form.dirty.get() and form.email.initial.get() == "a@b.c" and not form.email.touched.get()
    form.email.value.set("z@b.c")
    form.reset()
    assert form.email.value.get() == "a@b.c"


def test_reset_does_not_start_an_async_check_and_drops_a_running_one():
    scheduler, calls = FakeScheduler(), []
    form = taken_form(calls, scheduler)
    form.user.value.set("ada")
    scheduler.advance(300)
    form.reset()
    assert not form.user.validating.get()
    scheduler.run_work()  # the check had started: it ends, and its "Taken" is dropped
    assert form.user.problem.get() == "" and not form.user.validating.get()
    form.user.value.set("ada")
    form.reset()  # back to "" while waiting: the wait is cancelled
    scheduler.advance(1000)
    assert scheduler.jobs == []


def test_a_group_counts_its_own_errors_and_flags():
    form = Form([Field("email", validators=[required()]), Field("password", validators=[required()]), Field("nick", validators=[required()])],
                [FieldGroup("account", ["email", "password"]), FieldGroup("profile", ["nick"])], scheduler=FakeScheduler())
    account, profile = form.group("account"), form.group("profile")
    assert account.error_count.get() == 0 and not account.valid.get()
    form.email.touch()
    assert account.error_count.get() == 1 and profile.error_count.get() == 0
    form.password.touch()
    assert account.error_count.get() == 2
    form.email.value.set("a")
    form.password.value.set("b")
    assert account.valid.get() and account.dirty.get() and not profile.dirty.get() and not form.valid.get()
    form.submit(lambda values: None)
    assert profile.error_count.get() == 1 and form.error_count.get() == 1
    with pytest.raises(KeyError):
        form.group("nope")


def test_first_invalid_and_errors_are_in_field_order():
    form = signup()
    assert form.first_invalid() == "email"
    form.email.value.set("a@b.c")
    assert form.first_invalid() is None
    form.password.value.set("x")
    form.confirm.value.set("y")
    assert form.first_invalid() == "password" and list(form.errors()) == ["password", "confirm"]
    form.touch_all()
    assert form.error_count.get() == 2


def test_the_default_scheduler_runs_a_check_on_a_worker_thread_and_posts_the_answer():
    import threading

    posted, ready = [], threading.Event()

    def post(fn):
        posted.append(fn)
        ready.set()

    form = Form([Field("user", validators=[async_validator(lambda v: "Taken", 0)])], post=post)
    assert isinstance(form._scheduler, ThreadScheduler)
    form.user.value.set("x")
    assert ready.wait(2)  # the wait fired and was posted
    ready.clear()
    posted.pop()()  # run it "on the engine thread": it starts the worker
    assert ready.wait(2)
    posted.pop()()
    assert form.user.problem.get() == "Taken" and not form.user.validating.get()
    form.dispose()


# -- translation ---------------------------------------------------------------------------------------------------------------------------------


def test_the_messages_are_translated(tmp_path, monkeypatch):
    write_mo(tmp_path / "de" / "LC_MESSAGES" / "tess_ui.mo", {
        "This field is required": "Dieses Feld ist erforderlich",
        "Enter at least {n} character\0Enter at least {n} characters": "Mindestens {n} Zeichen eingeben\0Mindestens {n} Zeichen eingeben",
        "Enter a value from {low} to {high}": "Wert von {low} bis {high} eingeben",
        "The values do not match": "Die Werte stimmen nicht überein",
    })
    translator = i18n.Translator("en")
    translator.add_catalog_dir("tess_ui", tmp_path)
    monkeypatch.setattr(i18n, "translator", translator)
    assert Form([Field("a", validators=[required()])], scheduler=FakeScheduler()).a.problem.get() == "This field is required"
    translator.set_locale("de")
    form = Form([Field("a", validators=[required()]), Field("b", "xy", validators=[min_length(3)]), Field("n", "9", validators=[in_range(1, 2)]),
                 Field("c", "q", validators=[matches("b")])], scheduler=FakeScheduler())
    assert form.a.problem.get() == "Dieses Feld ist erforderlich"
    assert form.b.problem.get() == "Mindestens 3 Zeichen eingeben"
    assert form.n.problem.get() == "Wert von 1 bis 2 eingeben"
    assert form.c.problem.get() == "Die Werte stimmen nicht überein"


def test_summary_lists_the_errors_that_show_in_field_order_with_a_label_or_the_name():
    form = Form([Field("email", validators=[required()], label="Email address"), Field("password", validators=[required()]), Field("note")])
    assert form.summary.get() == []
    form.touch_all()
    assert form.summary.get() == [{"name": "email", "label": "Email address", "message": form.email.error.get()},
                                  {"name": "password", "label": "password", "message": form.password.error.get()}]
    form.email.value.set("a@b.c")
    assert [entry["name"] for entry in form.summary.get()] == ["password"]


def test_focus_first_invalid_asks_the_view_for_the_first_field_with_a_problem():
    class View:
        def __init__(self, result=True):
            self.asked, self.result = [], result

        def focus_name(self, name):
            self.asked.append(name)
            return self.result

    form = signup()
    view = View()
    assert form.focus_first_invalid(view) is True and view.asked == ["email"]
    assert form.focus_first_invalid(View(False)) is False
    form.email.value.set("a@b.c")
    form.password.value.set("longenough")
    form.confirm.value.set("longenough")
    view = View()
    assert form.focus_first_invalid(view) is False and view.asked == []
