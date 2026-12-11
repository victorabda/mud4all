"""Muitos triggers ao mesmo tempo (o manual do VipMud fala em 800).

Não mede tempo, que varia de um computador para outro: confere que os padrões
são compilados uma vez só, que é o que mantém cada linha rápida.
"""

from vip_host import make

from mud4all.patterns import compile_pattern
from mud4all.scripts import WILDCARD, LoopGuard, Trigger, run_triggers

MANY = 800


def test_many_window_triggers_compile_each_pattern_only_once():
    triggers = [Trigger("", f"* chega do norte {i}.", WILDCARD, speak="chegou") for i in range(MANY)]
    guard = LoopGuard()
    run_triggers("Voce esta numa sala escura.", triggers, [], guard)
    compiled = compile_pattern.cache_info().misses
    result = run_triggers(f"Um orc chega do norte {MANY - 1}.", triggers, [], guard)
    assert result.speak == ["chegou"]
    assert compile_pattern.cache_info().misses == compiled


def test_many_set_file_triggers_still_fire():
    interp, host = make("\n".join(f"#trigger {{* chega do norte {i}.}} {{olhar %1}}" for i in range(MANY)))
    interp.on_line(f"Um orc chega do norte {MANY - 1}.", (), 0.0)
    assert host.sent == ["olhar Um orc"]
