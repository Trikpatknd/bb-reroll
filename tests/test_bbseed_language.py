"""Language-level behaviour of the Squirrel interpreter."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bbseed.sq.vm import VM
from bbseed.sq.runtime import SqError, SqTable


def run(src):
    vm = VM()
    out = []
    vm.print_fn = out.append
    vm.run(src, "test.nut")
    return out


@pytest.mark.core
def test_arithmetic_and_types():
    assert run('print(7 / 2); print(-7 / 2); print(7 % 3); print(-7 % 3); print(7 / 2.0); print(1 + 2.5)') == \
        ["3", "-3", "1", "-1", "3.5", "3.5"]
    assert run('print(2147483647 + 1); print(typeof 1); print(typeof 1.0); print(typeof "a"); print(typeof null)') == \
        ["-2147483648", "integer", "float", "string", "null"]
    assert run('print(1 == 1.0); print("a" + 1 + 2.5); print(0.1 + 0.2); print(10000000.0)') == \
        ["true", "a12.5", "0.3", "1e+07"]


@pytest.mark.core
def test_locals_closures_and_loops():
    src = '''
    local fns = [];
    for (local i = 0; i < 3; i++) { local j = i * 10; fns.push(function () { return j; }); }
    foreach (f in fns) print(f());
    local counter = function () { local n = 0; return function () { n += 1; return n; } }();
    counter(); print(counter());
    local total = 0;
    foreach (i, v in [5, 6, 7]) { if (i == 1) continue; total += v; }
    print(total);
    local k = 0; while (true) { k++; if (k > 4) break; } print(k);
    '''
    assert run(src) == ["0", "10", "20", "2", "12", "5"]


@pytest.mark.core
def test_clone_inserts_every_entry_again():
    """SQTable::Clone of Squirrel 3.0.4 walks the table and inserts each entry into a new one of the same size. So entries
    whose hashes meet can change places, and a clone of a clone can change them again. Legends 20 makes its list of random
    traits from `clone ::Legends.Trait`: with another order a seed gives other brothers."""
    src = '''
    local walk = function (t) { local s = ""; foreach (k, v in t) s += k + v + " "; return s; };
    local t = { cedar = 1, hazel = 2, birch = 3, pine = 4, ash = 5, yew = 6 };
    local c = clone t;
    print(walk(t)); print(walk(c)); print(walk(clone c)); print(walk(clone t)); print(walk(t));
    '''
    assert run(src) == ["ash5 cedar1 birch3 yew6 pine4 hazel2 ", "ash5 cedar1 birch3 hazel2 yew6 pine4 ",
                        "ash5 cedar1 birch3 pine4 yew6 hazel2 ", "ash5 cedar1 birch3 hazel2 yew6 pine4 ",
                        "ash5 cedar1 birch3 yew6 pine4 hazel2 "]


@pytest.mark.edge
def test_a_clone_follows_every_change_of_its_table():
    """Clones of one table between inserts and deletes, against the rule written out: a table of the same size that gets the
    entries in walking order."""
    import random
    rnd = random.Random(20)
    names = ["%s_%d" % (word, n) for word in ("ash", "elm", "oak", "yew") for n in range(12)]
    moved = 0
    for _round in range(60):
        table = SqTable(rnd.choice((0, 5, 20)))
        for step in range(40):
            name = rnd.choice(names)
            if name in table and rnd.random() < 0.5:
                table.remove(name)
            else:
                table.newslot(name, step)
            clone, rule = table.clone(), SqTable(table.size)
            for key, value in table.items():
                rule.newslot(key, value)
            assert clone.items() == rule.items() and clone.clone().items() == rule.clone().items()
            assert (clone.size, clone.firstfree, clone.used, clone.nxt) == (rule.size, rule.firstfree, rule.used, rule.nxt)
            moved += clone.key_list() != table.key_list()
    assert moved > 100


@pytest.mark.core
def test_tables_this_and_root_fallback():
    src = '''
    ::G <- 5;
    local t = { a = 1, function get() { return this.a + G; }, function viaThis() { return this.G; } };
    print(t.get()); print(t.viaThis()); print("a" in t); print("zz" in t);
    t.b <- 2; t.a = 10; print(t.a + t.b); delete t.b; print("b" in t);
    function t::added() { return 42; }
    print(t.added());
    local threw = false; try { t.nope = 1; } catch (e) { threw = true; } print(threw);
    '''
    assert run(src) == ["6", "5", "true", "false", "12", "false", "42", "true"]


@pytest.mark.core
def test_switch_ternary_logic():
    src = '''
    local function f(x) { switch (x) { case 1: return "one"; case 2: case 3: return "few"; default: return "many"; } }
    print(f(1) + f(3) + f(9));
    print(null || "dflt"); print(0 && "no"); print(5 > 3 ? "y" : "n");
    '''
    assert run(src) == ["onefewmany", "dflt", "0", "y"]


@pytest.mark.core
def test_strings_arrays_format():
    src = '''
    local s = "Hello World";
    print(s.len()); print(s.slice(0, 5)); print(s.slice(-5)); print(s.find("World")); print(s.find("zz") == null);
    print(s.tolower()); print("12".tointeger() + 1); print(format("%d-%s-%.2f-%03d", 5, "x", 1.5, 7));
    local a = [3, 1, 2]; a.sort(); print(a[0] + "" + a[1] + a[2]);
    a.sort(@(x, y) y <=> x); print(a[0]); a.push(9); print(a.len()); print(a.pop()); print(a.find(1));
    a.insert(0, 7); print(a.remove(0)); print(a.map(@(v) v * 2)[0]); print([1,2,3,4].filter(@(i, v) v % 2 == 0).len());
    print([1,2,3].reduce(@(p, c) p + c)); local b = clone a; b.push(1); print(a.len() != b.len());
    '''
    assert run(src) == ["11", "Hello", "World", "6", "true", "hello world", "13", "5-x-1.50-007",
                        "123", "3", "4", "9", "2", "7", "6", "2", "6", "true"]


@pytest.mark.core
def test_classes():
    src = '''
    class Animal { name = null; constructor(n) { this.name = n; } function speak() { return name + " makes a sound"; } }
    class Dog extends Animal { function speak() { return name + " barks"; } }
    local d = Dog("Rex"); print(d.speak()); print(d instanceof Animal); print(typeof d);
    ::Box <- class { v = 0; function _tostring() { return "Box(" + v + ")"; } };
    local b = ::Box(); b.v = 3; print("" + b);
    '''
    assert run(src) == ["Rex barks", "true", "instance", "Box(3)"]


@pytest.mark.core
def test_function_helpers_and_varargs():
    src = '''
    local function sum(...) { local t = 0; foreach (v in vargv) t += v; return t; }
    print(sum(1, 2, 3)); print(sum.call(this, 4, 5)); print(sum.acall([this, 1, 1]));
    local obj = { x = 7 }; local getx = function () { return this.x; }; print(getx.bindenv(obj)());
    local function dflt(a, b = 10) { return a + b; } print(dflt(1)); print(dflt(1, 2));
    '''
    assert run(src) == ["6", "9", "2", "7", "11", "3"]


@pytest.mark.edge
def test_tail_call_replaces_frame_for_getstackinfos():
    src = '''
    local function who() { return getstackinfos(2).func; }
    local function wrapper() { return who(); }      // tail call: wrapper's frame is gone
    local function outer() { local r = wrapper(); return "" + r; }
    print(outer());
    '''
    assert run(src) == ["outer"]


@pytest.mark.dirty
def test_errors_are_catchable():
    src = '''
    try { local t = {}; t.missing.x = 1; } catch (e) { print(e); }
    try { throw "boom"; } catch (e) { print(e); }
    try { local a = [1]; a[5]; } catch (e) { print(typeof e); }
    '''
    assert run(src) == ["the index 'missing' does not exist", "boom", "string"]


@pytest.mark.edge
def test_weird_assignment_in_condition_is_accepted():
    # Legends' hunter_building.nut has `else if (typeof _m = "integer")`.
    assert run('local m = 5; if (typeof m = "integer") print("ok");') == ["ok"]


# --- bug fixes after stage 2 (a player's 4.2.0 report) -------------------------------------------------------

@pytest.mark.edge
def test_call_arguments_may_omit_the_comma():
    # B-1: stdlib/packer.nut:103 calls `cset(op.mint op.integer)`; Squirrel 3.0 FunctionCallArgs takes the comma as optional.
    src = '''
    local function f(...) { local s = ""; foreach (v in vargv) s += v + ";"; return s; }
    local op = { mint = 1, integer = 2 };
    print(f(op.mint op.integer));
    print(f(op.mint, op.integer));
    print(f(1 2 3)); print(f(1, 2 3, 4)); print(f("a" "b")); print(f());
    local t = { g = function (a, b) { return a - b; } };
    print(t.g(10 3));
    '''
    assert run(src) == ["1;2;", "1;2;", "1;2;3;", "1;2;3;4;", "a;b;", "", "7"]


@pytest.mark.dirty
def test_call_arguments_with_a_trailing_comma_stay_an_error():
    # Squirrel: "expression expected, found ')'" for `f(1,)` (the array literals accept a trailing comma, calls do not)
    import pytest
    from bbseed.sq.lexer import SqSyntaxError
    for src in ("local f = function (...) {}; f(1,);", "local f = function (...) {}; f(1 2,);"):
        with pytest.raises(SqSyntaxError):
            run(src)
    assert run("local a = [1, 2,]; print(a.len());") == ["2"]


@pytest.mark.edge
def test_vargv_in_nested_functions():
    # B-2: Clever Recruiter does `vargv.insert(0, this)` and then `@() __original.acall(vargv)`; vargv is a local of the
    # vararg function in Squirrel 3.0, so a nested function sees it as an outer variable (the same list object).
    src = '''
    local function outer(...) {
        vargv.insert(0, "first");
        local lam = @() vargv.len();
        local fn = function () { return vargv[0] + vargv.len(); };
        vargv.append("later");
        return lam() + ";" + fn() + ";" + (function () { return (@() vargv.len())(); })();
    }
    print(outer(1, 2));
    local function acall_it(...) { vargv.insert(0, this); return (@() ::sum_all.acall(vargv))(); }
    ::sum_all <- function (a, b) { return a + b; };
    print(acall_it(3, 4));
    '''
    assert run(src) == ["4;first4;4", "7"]


@pytest.mark.edge
def test_vargv_assignment_and_scope():
    src = '''
    local function a(...) { vargv = [5, 6]; return vargv.len(); }
    local function b(...) { local g = function () { vargv = [9]; }; g(); return vargv[0]; }
    local function c(...) { local vargv = 3; return (@() vargv)(); }
    local function d(...) { local inner = function (...) { return vargv.len(); }; return inner(1, 2, 3); }
    local function e(x) { return (@() typeof vargv)(); }
    print(a(1)); print(b(1)); print(c(1)); print(d(1)); print(e(1));
    '''
    # a: assigning rebinds the local; b: a nested function assigns the outer local; c: a user local shadows;
    # d: a nested vararg function has its own vargv; e: a function without `...` has none,
    # so the name is the one of the script's main function (a vararg function too: an empty array)
    assert run(src) == ["2", "9", "3", "3", "array"]
