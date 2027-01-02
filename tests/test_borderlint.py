"""Smallest checks that fail if the core logic breaks (one per key spec scenario)."""

import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile

import pytest

from borderlint.detect import Detection, _scan_config_endpoints, _scan_js, _scan_py, _scan_text, _resolve_sovereignty
from borderlint.init import _InitArgs, run_init
from borderlint.kb import KB, load_kb
from borderlint.policy import evaluate, load_policy

kb = load_kb()

# A tiny fixture path that contains at least one detectable AI flow (OpenAI -> us).
_FIXTURE = os.path.join(tempfile.mkdtemp(), "app.py")
with open(_FIXTURE, "w", encoding="utf-8") as _fh:
    _fh.write('import openai\n')


def _write_input(scripted, walk_default="n"):
    """Build an injectable input_fn over a fixed scripted list, then a default for walk prompts."""
    idx = {"i": 0}
    def _fn(prompt):
        if idx["i"] < len(scripted):
            v = scripted[idx["i"]]; idx["i"] += 1; return v
        return walk_default
    return _fn


def test_init_interactive_writes_policy():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    a = _InitArgs(path=_FIXTURE, output=out)
    # home=sg, classes=customer-pii,non-pii; drop the observed 'us' for both classes.
    rc = run_init(a, input_fn=_write_input(["sg", "customer-pii,non-pii"]))
    assert rc == 0
    with open(out, encoding="utf-8") as fh:
        policy = json.load(fh)
    assert policy["home_location"] == "sg"
    assert set(policy["classifications"]) == {"customer-pii", "non-pii"}
    # home base is pre-seeded into every class allow-list.
    assert policy["classifications"]["customer-pii"] == ["sg"]
    assert policy["on_unknown"] == "warn"
    # fail_on is omitted so the policy inherits the engine default.
    assert "fail_on" not in policy
    # the written file must load via the existing policy loader.
    load_policy(out)


def test_init_refuses_overwrite_without_force():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write('{"home_location":"hk","classifications":{"non-pii":["hk"]}}')
    a = _InitArgs(path=_FIXTURE, output=out, force=False)
    rc = run_init(a, input_fn=_write_input(["hk", "non-pii"]))
    assert rc == 2  # non-zero, file untouched
    with open(out, encoding="utf-8") as fh:
        assert "home_location" in json.load(fh)


def test_init_overwrites_with_force():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write('{"home_location":"hk","classifications":{"non-pii":["hk"]}}')
    a = _InitArgs(path=_FIXTURE, output=out, force=True)
    rc = run_init(a, input_fn=_write_input(["sg", "non-pii"]))
    assert rc == 0
    with open(out, encoding="utf-8") as fh:
        assert json.load(fh)["home_location"] == "sg"


def test_init_non_interactive_no_prompts():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    a = _InitArgs(path=_FIXTURE, home="hk", classes="customer-pii,non-pii", output=out)
    # input_fn is never called in non-interactive mode; pass one that would fail if used.
    rc = run_init(a, input_fn=lambda p: (_ for _ in ()).throw(AssertionError("prompted in non-interactive mode")))
    assert rc == 0
    with open(out, encoding="utf-8") as fh:
        policy = json.load(fh)
    # home + every observed jurisdiction (us) seeded into each class.
    assert set(policy["classifications"]["customer-pii"]) == {"hk", "us"}
    load_policy(out)


def test_init_rejects_unsupported_home_seat():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    a = _InitArgs(path=_FIXTURE, home="zz", classes="non-pii", output=out)
    # non-interactive path must reject a two-letter code that is not a supported seat.
    rc = run_init(a, input_fn=lambda p: (_ for _ in ()).throw(AssertionError("prompted")))
    assert rc == 2


def test_init_interactive_rejects_unsupported_seat_then_accepts():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    a = _InitArgs(path=_FIXTURE, output=out)
    # first answer 'zz' (rejected, re-prompted), then 'sg'; classes default to all three.
    rc = run_init(a, input_fn=_write_input(["zz", "sg"]))
    assert rc == 0
    with open(out, encoding="utf-8") as fh:
        assert json.load(fh)["home_location"] == "sg"


def test_init_single_home_flag_honored_no_reprompt():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    a = _InitArgs(path=_FIXTURE, home="hk", output=out)
    # only --home given: home is honoured, classes are prompted (default all three).
    # input_fn is called once for classes; fail if home is re-prompted.
    calls = {"home_prompted": False}
    def _fn(prompt):
        if "Home base" in prompt:
            calls["home_prompted"] = True
        return ""  # empty -> default classes (all three)
    rc = run_init(a, input_fn=_fn)
    assert rc == 0
    assert calls["home_prompted"] is False
    with open(out, encoding="utf-8") as fh:
        assert set(json.load(fh)["classifications"]) == {"non-pii", "employee-pii", "customer-pii"}


def _kb_file(data):
    import json
    import tempfile
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(data, f)
    f.close()
    return f.name


def _scan_file(content, suffix=".py"):
    import os
    import tempfile
    from borderlint.detect import scan
    p = os.path.join(tempfile.mkdtemp(), "f" + suffix)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(content)
    return scan(p, kb)


def _src(content, suffix=".py"):
    """Write content to a temp file and return its path (for scan-into-kb2 flows)."""
    import os
    import tempfile
    p = os.path.join(tempfile.mkdtemp(), "f" + suffix)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(content)
    return p


def dets(src):
    return _resolve_sovereignty(_scan_py("x.py", src, kb), kb)


def test_detect_import_and_endpoint():
    by = {d.provider_id: d.jurisdiction for d in dets('import openai\nu = "https://api.deepseek.com/v1"\n')}
    assert by["openai"] == "us"
    assert by["deepseek"] == "cn"


def test_dashscope_intl_vs_mainland():
    js = sorted(d.jurisdiction for d in dets('a = "dashscope-intl.aliyuncs.com"\nb = "dashscope.aliyuncs.com"\n'))
    assert js == ["cn", "sg"]


def _pol(allow, **kw):
    return {"classifications": {"customer-pii": allow}, **kw}


def test_deny_by_default_sg_in_my_out():
    f = {x.detection.provider_id: x for x in evaluate(
        dets('import openai\nu = "https://api.deepseek.com"\n'), _pol(["hk", "CN-GBA", "sg"]), "customer-pii", kb)}
    assert f["openai"].severity == "fail"    # us not in allow-list
    assert f["deepseek"].severity == "fail"  # cn not in allow-list
    # sg IS in the allow-list -> a Singapore flow passes
    ok = evaluate(dets('u = "dashscope-intl.aliyuncs.com"\n'), _pol(["hk", "CN-GBA", "sg"]), "customer-pii", kb)
    assert ok[0].severity == "ok"


def test_gba_alias_permits_cn_gba():
    k = load_kb(_kb_file({"endpoints": {"x.local": "CN-GBA"}}))
    f = evaluate(_scan_py("x.py", 'u = "x.local"\n', k), {"classifications": {"c": ["GBA"]}}, "c", k)
    assert f[0].severity == "ok"


def test_unknown_warn_vs_fail():
    d = dets('u = "myresource.openai.azure.com"\n')  # azure -> unknown jurisdiction
    assert evaluate(d, {"classifications": {"c": ["hk"]}, "on_unknown": "warn"}, "c", kb)[0].severity == "warn"
    assert evaluate(d, {"classifications": {"c": ["hk"]}, "on_unknown": "fail"}, "c", kb)[0].severity == "fail"


def test_denied_provider():
    pol = _pol(["us"], providers={"deny": ["openai"]})
    assert evaluate(dets("import openai\n"), pol, "customer-pii", kb)[0].severity == "fail"


def test_bedrock_region_from_host():
    assert dets('u = "https://bedrock-runtime.ap-east-1.amazonaws.com/m"\n')[0].jurisdiction == "hk"
    assert dets('u = "bedrock-runtime.us-east-1.amazonaws.com"\n')[0].jurisdiction == "us"
    assert dets('u = "bedrock-runtime.cn-north-1.amazonaws.com.cn"\n')[0].jurisdiction == "cn"


def test_bedrock_dynamic_region_stays_unknown():
    # region interpolated at runtime -> not in the literal -> unknown
    assert dets('u = "https://bedrock-runtime."\n')[0].jurisdiction == "unknown"


def test_azure_standard_host_stays_unknown():
    assert dets('u = "myresource.openai.azure.com"\n')[0].jurisdiction == "unknown"


def test_azure_regional_host_resolves():
    assert dets('u = "https://eastasia.api.cognitive.microsoft.com/openai"\n')[0].jurisdiction == "hk"
    assert dets('u = "myresource.swedencentral.inference.ai.azure.com"\n')[0].jurisdiction == "se"


def js(src):
    return _resolve_sovereignty(_scan_js("x.ts", src, kb), kb)


def test_ts_import_detection():
    assert js('import OpenAI from "openai";\n')[0].provider_id == "openai"
    assert js('const a = require("@anthropic-ai/sdk");\n')[0].provider_id == "anthropic"
    assert js('const m = await import("openai");\n')[0].provider_id == "openai"


def test_ts_non_us_package():
    d = js('import { Mistral } from "@mistralai/mistralai";\n')[0]
    assert d.provider_id == "mistral" and d.jurisdiction == "eu"


def test_aggregator_unknown():
    assert dets("import litellm\n")[0].jurisdiction == "unknown"
    assert js('import { ChatOpenAI } from "@langchain/openai";\n')[0].jurisdiction == "unknown"


def test_ts_endpoint_literal_still_detected():
    d = _scan_text("x.ts", 'const u = "https://api.openai.com/v1";\n', kb)
    assert d[0].provider_id == "openai"


def test_vercel_ai_sdk():
    assert js('import { openai } from "@ai-sdk/openai";\n')[0].provider_id == "openai"
    assert js('import { generateText } from "ai";\n')[0].jurisdiction == "unknown"


def cfg(src, path="config.yaml"):
    return _resolve_sovereignty(_scan_config_endpoints(path, src, kb), kb)


def test_config_custom_host_unknown():
    assert cfg("base_url: https://llm.acme.cn/v1\n")[0].jurisdiction == "unknown"


def test_config_known_host():
    d = cfg('{"api_base": "https://api.deepseek.com"}', "config.json")
    assert d[0].provider_id == "deepseek" and d[0].jurisdiction == "cn"


def test_code_base_url_override():
    d = cfg('client = OpenAI(base_url="https://llm.acme.cn")\n', "app.py")
    assert d[0].jurisdiction == "unknown"


def test_loopback_is_local():
    assert cfg("base_url: http://localhost:8080\n")[0].jurisdiction == "local"


def test_non_ai_key_not_flagged():
    assert cfg("database_url: https://db.example.com\n") == []


def test_local_passes_strict_policy_and_not_unknown():
    loc = Detection("local", "config_endpoint", "localhost", "x", 1, "local")
    pol = {"classifications": {"c": ["hk"]}, "on_unknown": "fail"}
    assert evaluate([loc], pol, "c", kb)[0].severity == "ok"


def test_user_kb_merges_not_replaces():
    k = load_kb(_kb_file({"providers": [
        {"id": "acme", "name": "Acme", "endpoints": ["llm.acme.io"], "jurisdiction": "us"}]}))
    assert k.match_endpoint("api.deepseek.com")[2] == "cn"   # bundled still resolves
    assert k.match_endpoint("llm.acme.io")[2] == "us"        # user provider resolves


def test_endpoints_map_regions():
    k = load_kb(_kb_file({"endpoints": {"llm-cn.acme.com": "cn", "llm-sg.acme.com": "sg", "llm-hk.acme.com": "hk"}}))
    assert k.match_endpoint("llm-cn.acme.com")[2] == "cn"
    assert k.match_endpoint("llm-sg.acme.com")[2] == "sg"
    assert k.match_endpoint("llm-hk.acme.com")[2] == "hk"


def test_user_overrides_bundled_host():
    k = load_kb(_kb_file({"endpoints": {"api.openai.com": "hk"}}))
    assert k.match_endpoint("api.openai.com")[2] == "hk"


def test_invalid_token_rejected():
    try:
        load_kb(_kb_file({"endpoints": {"x.acme.com": "overseas"}}))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_wrong_endpoint_is_violation():
    k = load_kb(_kb_file({"endpoints": {"llm-cn.acme.com": "cn"}}))
    dets = _scan_config_endpoints("c.yaml", "base_url: https://llm-cn.acme.com\n", k)
    f = evaluate(dets, {"classifications": {"customer-pii": ["hk", "sg"]}}, "customer-pii", k)
    assert f[0].severity == "fail"


def test_kb_drift_diff():
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    known = kb_drift.known_providers({"providers": [{"id": "openai", "name": "OpenAI", "sdks": ["openai"]}]})
    gap = kb_drift.coverage_gap({"openai", "deepseek", "Mistral"}, known)
    assert gap == ["Mistral", "deepseek"]          # openai covered; sorted; names only
    assert all(isinstance(g, str) for g in gap)    # no jurisdiction/endpoint assigned


def _drift():
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    return kb_drift


def test_kb_drift_model_coverage():
    kd = _drift()
    k = load_kb()
    ids = [("gpt-4o", "openai"), ("bedrock/anthropic.claude-3-sonnet", "bedrock"),
           ("azure/eu/gpt-4o-2024-08-06", "azure"), ("totally-made-up-model-9x", "unknown_host")]
    gap = kd.model_coverage_gap(ids, k)
    assert gap == ["totally-made-up-model-9x"]     # qualifiers of any depth covered via suffix
    # provider context: ignored providers excluded; speech tiers covered; inference still surfaces
    supp = {"aliases": {"dg": "deepgram"}, "ignore": {"apiserpent": "search"}}
    ctx = [("apiserpent/search", "apiserpent"), ("deepgram/base", "deepgram"),
           ("dg/enhanced", "dg"), ("brand-new-family-1x", "openai")]
    assert kd.model_coverage_gap(ctx, k, supp) == ["brand-new-family-1x"]
    stems = kd.family_stems(["grok-4", "vendor/grok-4-fast", "zzz-solo"])
    assert stems == [("grok", 2, "grok-4"), ("zzz", 1, "zzz-solo")]  # aggregated, count-desc


def test_kb_drift_sovereignty_gaps():
    kd = _drift()
    gaps = kd.sovereignty_gaps(["a", "b", "c"], {"a": "us", "b": "overseas"})
    assert gaps == [("b", "overseas"), ("c", None)]  # invalid + missing; valid not reported
    # the bundled data itself must be complete — the live audit stays empty
    import json
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        ids = [p["id"] for p in json.load(fh)["providers"]]
    assert kd.sovereignty_gaps(ids, load_kb().sovereignty_map) == []


def test_kb_drift_suppression():
    kd = _drift()
    known = kd.known_providers({"providers": [{"id": "openai", "name": "OpenAI", "sdks": []}]})
    supp = {"aliases": {"chatgpt": "openai"}, "ignore": {"tavily": "web search"}}
    gap = kd.coverage_gap({"openai", "chatgpt", "tavily", "newvendor"}, known, supp)
    assert gap == ["newvendor"]                    # aliased + ignored excluded; unlisted surfaces
    # loud failures: rotten alias target, reasonless ignore
    for bad in ({"aliases": {"x": "nonexistent"}, "ignore": {}},
                {"aliases": {}, "ignore": {"y": "  "}}):
        try:
            kd.validate_suppression(bad, {"openai"})
            assert False, "expected ValueError"
        except ValueError as e:
            assert "x" in str(e) or "y" in str(e)
    # the shipped suppression file validates against the real KB
    import json
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        shipped = json.load(fh)
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        ids = {p["id"] for p in json.load(fh)["providers"]}
    kd.validate_suppression(shipped, ids)
    assert all(r.strip() for r in shipped["ignore"].values())
    # the scanner never reads the suppression list
    import pathlib
    for mod in pathlib.Path("borderlint").glob("*.py"):
        assert "kb_drift_aliases" not in mod.read_text(encoding="utf-8")


def test_kb_drift_residue():
    kd = _drift()
    residue = {"fireworks-ai-": "pricing bucket", "exact-junk-id": "reviewed: not actionable"}
    uncovered = ["fireworks-ai-1b-to-4b", "exact-junk-id", "exact-junk-id-v2", "new-family-1x"]
    actionable, classed = kd.split_residue(uncovered, residue)
    assert actionable == ["exact-junk-id-v2", "new-family-1x"]  # exact key ≠ its variants
    assert dict(classed) == {"pricing bucket": 1, "reviewed: not actionable": 1}
    # empty-reason residue entry fails loudly
    try:
        kd.validate_suppression({"aliases": {}, "ignore": {}, "residue": {"x-": ""}}, set())
        assert False, "expected ValueError"
    except ValueError as e:
        assert "x-" in str(e)
    # summary line + collapsed counts, no raw id lists
    r = kd.render_report(dt.date(2026, 7, 20), ["prov1"], [("fam", 2, "fam-1")], [], [],
                         residue=[("pricing bucket", 7)])
    assert r.startswith("**Actionable:** 1 providers · 1 model families")
    assert "acknowledged residue:** 7 ids" in r and "<details>" in r
    assert "pricing bucket — 7 ids" in r
    assert "checked 2026-07-20" in r                       # run date in the actionable head
    zero = kd.render_report(dt.date(2026, 7, 20), [], [], [], [], residue=[("reviewed", 3)])
    assert zero.startswith("**Nothing actionable.**")
    assert "checked 2026-07-20" in zero                    # run date in the residue-only head
    # shipped residue block validates and its reasons are non-empty
    import json
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        shipped = json.load(fh)
    assert shipped["residue"] and all(v.strip() for v in shipped["residue"].values())


def test_kb_drift_staleness():
    import datetime as dt
    kd = _drift()
    today = dt.date(2026, 7, 4)
    stale = kd.stale_kbs({"old.json": "2026-01-01", "fresh.json": "2026-07-01"}, today)
    assert stale == [("old.json", "2026-01-01", 184)]  # stale flagged with age; fresh not


def test_kb_drift_render_report():
    kd = _drift()
    today = dt.date(2026, 7, 20)
    assert kd.render_report(today, [], [], [], []) == ""  # empty report renders nothing
    r = kd.render_report(today, ["deepseek"], [("grok", 2, "grok-4")], [("x", None)],
                         [("old.json", "2026-01-01", 184)])
    assert all(h in r for h in ("### New providers", "### Uncovered model families",
                                "### Sovereignty gaps", "### Stale knowledge bases"))
    assert "- deepseek" in r and "by hand" in r    # gap record carries no assigned bloc
    assert "checked 2026-07-20" in r               # summary head states the run date
    # identical findings on different dates differ: the weekly issue update is never a no-op
    other = kd.render_report(dt.date(2026, 7, 27), ["deepseek"], [("grok", 2, "grok-4")],
                             [("x", None)], [("old.json", "2026-01-01", 184)])
    assert other != r and "checked 2026-07-27" in other
    only = kd.render_report(today, [], [("grok", 2, "grok-4")], [], [])
    assert "### New providers" not in only         # empty sections omitted
    many = [(f"fam{i:03d}", 1, f"fam{i:03d}-1b") for i in range(60)]
    capped = kd.render_report(today, [], many, [], [])
    assert "… and 10 more families" in capped      # cap disclosed


def test_kb_drift_sdk_coverage():
    kd = _drift()
    providers = [
        {"id": "multi", "sdks": ["multi"], "npm": ["multi"], "jvm": ["com.multi"], "dotnet": ["Multi"]},
        {"id": "pynpm", "sdks": ["pynpm"], "npm": ["pynpm"]},
        {"id": "pyonly", "sdks": ["pyonly"], "npm": []},
        {"id": "nosdk", "sdks": [], "npm": [], "endpoints": ["api.nosdk.example"]},
        {"id": "exempt", "sdks": ["exempt"], "npm": []},
    ]
    supp = {"sdk_exempt": {"exempt": "Python-only vendor"}}
    gaps = kd.sdk_coverage_gaps(providers, supp)
    # fully-keyed and key-less providers ignored; exempt suppressed; missing keys named, sorted
    assert gaps == [("pynpm", ["jvm", "dotnet"]), ("pyonly", ["jvm", "dotnet"])]
    # loud failures: exemption for an unknown id, exemption without a reason
    for bad in ({"sdk_exempt": {"ghost": "reason"}}, {"sdk_exempt": {"multi": "  "}}):
        try:
            kd.validate_suppression(bad, {"multi", "exempt"})
            assert False, "expected ValueError"
        except ValueError as e:
            assert "ghost" in str(e) or "multi" in str(e)
    # report: section renders missing keys, the count joins the summary head, and an
    # SDK-only report is NOT "nothing actionable"; empty section is omitted
    r = kd.render_report(dt.date(2026, 7, 20), [], [], [], [], sdk_gaps=[("pynpm", ["jvm", "dotnet"])])
    assert "### SDK coverage gaps" in r and "`pynpm` — missing `jvm`, `dotnet`" in r
    assert "1 SDK gaps" in r and not r.startswith("**Nothing actionable.**")
    assert "### SDK coverage gaps" not in kd.render_report(dt.date(2026, 7, 20), [], [], [], [])
    # the scanner never reads the exemption list: sdk_exempt lives only in the drift-only
    # suppression file (structural assertion in test_kb_drift_suppression covers the file)
    # shipped state: the curation pass leaves nothing flagged
    import json
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        doc = json.load(fh)
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        shipped = json.load(fh)
    kd.validate_suppression(shipped, {p["id"] for p in doc["providers"]})
    assert kd.sdk_coverage_gaps(doc["providers"], shipped) == []


def test_kb_drift_data_practices():
    kd = _drift()
    today = dt.date(2026, 8, 21)
    dp_doc = {"entries": {
        "fresh": {"training_default": "no", "reviewed": "2026-08-01"},
        "stale": {"training_default": "no", "reviewed": "2026-01-01"},
        "nodate": {"training_default": "no"},
    }}
    # stale entry flagged with age; fresh not; missing date reported loudly
    assert kd.data_practices_stale(dp_doc, today) == [("nodate", "missing date", -1),
                                                      ("stale", "2026-01-01", 232)]
    # gaps: ids only — no fact values ever leak into the report
    providers = ["fresh", "stale", "uncovered", "exempt"]
    supp = {"data_practices_exempt": {"exempt": "no public API terms"}}
    assert kd.data_practices_gaps(providers, dp_doc, supp) == ["uncovered"]
    assert kd.data_practices_gaps(providers, dp_doc) == ["exempt", "uncovered"]
    # loud failures: exemption for an unknown id, exemption without a reason
    for bad in ({"data_practices_exempt": {"ghost": "reason"}},
                {"data_practices_exempt": {"fresh": "  "}}):
        try:
            kd.validate_suppression(bad, {"fresh"})
            assert False, "expected ValueError"
        except ValueError as e:
            assert "ghost" in str(e) or "fresh" in str(e)
    # report: both sections render, counts join the summary head, gap carries no facts
    r = kd.render_report(dt.date(2026, 7, 20), [], [], [], [],
                         dp_stale=[("openai", "2026-01-01", 201)],
                         dp_gaps=["deepseek"])
    assert "### Stale data-practice entries" in r and "`openai` — reviewed 2026-01-01, 201 days ago" in r
    assert "### Data-practice gaps" in r and "- `deepseek`" in r
    assert "Never auto-fill" in r
    assert "1 stale data-practice entries · 1 data-practice gaps" in r
    # empty sections omitted; empty report still renders nothing
    empty = kd.render_report(dt.date(2026, 7, 20), [], [], [], [])
    assert "### Stale data-practice entries" not in empty and "### Data-practice gaps" not in empty
    # shipped state: seed entries are fresh and the flagship set is curated (gaps exist by
    # design for the long tail, but the five seeded providers must never be flagged stale)
    import json
    with open("borderlint/data/data_practices.json", encoding="utf-8") as fh:
        shipped_dp = json.load(fh)
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        ids = [p["id"] for p in json.load(fh)["providers"]]
    assert not kd.data_practices_stale(shipped_dp, dt.date.today())
    assert {"openai", "anthropic", "google_gemini", "azure_openai", "aws_bedrock"} <= set(shipped_dp["entries"])
    assert set(shipped_dp["entries"]) <= set(ids)


def test_kb_has_iso_date():
    import re
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", load_kb().updated or "")


def test_scanner_has_no_network_imports():
    import inspect
    import borderlint.cli
    import borderlint.detect
    import borderlint.kb
    import borderlint.policy
    import borderlint.report
    for m in (borderlint.kb, borderlint.detect, borderlint.policy, borderlint.cli, borderlint.report):
        src = inspect.getsource(m)
        for bad in ("urllib", "requests", "httpx", "socket"):
            assert bad not in src, f"{m.__name__} references {bad}"


def test_waiver_downgrades_to_waived():
    f = evaluate(_scan_file("import openai  # borderlint: allow reviewed, US ok per SEC-1\n"),
                 _pol(["hk"]), "customer-pii", kb)
    assert any(x.severity == "waived" for x in f)
    assert not any(x.severity == "fail" for x in f)


def test_unjustified_waiver_ignored():
    f = evaluate(_scan_file("import openai  # borderlint: allow\n"), _pol(["hk"]), "customer-pii", kb)
    assert any(x.severity == "fail" for x in f)


def test_waiver_does_not_clear_deny():
    f = evaluate(_scan_file("import openai  # borderlint: allow trust me\n"),
                 _pol(["us"], providers={"deny": ["openai"]}), "customer-pii", kb)
    assert f[0].severity == "fail"


def test_explain_flag_end_to_end(tmp_path, capsys):
    """--explain reaches the renderer through the CLI; exit code unchanged by the flag."""
    import json as _json
    from borderlint import cli
    (tmp_path / "app.py").write_text("import openai\n")
    polf = tmp_path / "pol.json"
    polf.write_text(_json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    args = ["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii"]
    assert cli.main(args + ["--explain"]) == cli.main(args) == 1
    with_explain, without = capsys.readouterr().out.split("Summary:")[0:2]
    assert "→" in with_explain and "→" not in without


def test_explain_text_output():
    from borderlint.report import text
    from borderlint.policy import Finding
    d = Detection("openai", "sdk_import", "openai", "x.py", 1, "us")
    f = Finding(d, "fail", ["residency", "sovereignty"])
    out = text([f], kb, {"classifications": {"customer-pii": ["hk"]}}, explain=True)
    assert "not allowed" in out
    # one explanation line per reason, each explaining only its own reason
    arrows = [ln for ln in out.splitlines() if "→" in ln]
    assert len(arrows) == 2
    assert "resolves to" in arrows[0] and "sovereignty" not in arrows[0]
    assert "sovereignty" in arrows[1] and "resolves to" not in arrows[1]


def test_explain_json_output():
    from borderlint.report import as_json
    from borderlint.policy import Finding
    d = Detection("openai", "sdk_import", "openai", "x.py", 1, "us")
    f = Finding(d, "fail", ["residency"])
    pol = {"classifications": {"customer-pii": ["hk"]}}
    out = json.loads(as_json([f], kb, pol, explain=True))
    assert out["findings"][0]["explanation"]
    # without --explain the field is absent, not null — schema unchanged for existing consumers
    plain = json.loads(as_json([f], kb, pol))
    assert "explanation" not in plain["findings"][0]


def _mcp_scan(config, name=".mcp.json", sub=""):
    from borderlint.detect import scan
    root = tempfile.mkdtemp()
    d = os.path.join(root, sub) if sub else root
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        fh.write(config)
    return scan(root, kb)


def _srv(entry):
    return json.dumps({"mcpServers": {"srv": entry}})


def test_mcp_url_resolution():
    d = _mcp_scan(_srv({"url": "https://api.deepseek.com/mcp"}))[0]
    assert (d.kind, d.provider_id, d.jurisdiction) == ("mcp_server", "deepseek", "cn")
    d = _mcp_scan(_srv({"url": "http://localhost:8931/sse"}))[0]
    assert (d.provider_id, d.jurisdiction) == ("local", "local")
    d = _mcp_scan(_srv({"url": "https://mcp.example.com/sse"}))[0]
    assert (d.provider_id, d.jurisdiction) == ("custom_endpoint", "unknown")
    d = _mcp_scan(_srv({"url": "${MCP_GATEWAY_URL}/sse"}))[0]
    assert d.jurisdiction == "unknown"


def test_mcp_stdio_resolution():
    d = _mcp_scan(_srv({"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"]}))[0]
    assert (d.kind, d.provider_id, d.jurisdiction, d.sovereignty) == ("mcp_server", "github", "us", "us")
    d = _mcp_scan(_srv({"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/data"]}))[0]
    assert (d.provider_id, d.jurisdiction) == ("local", "local")
    d = _mcp_scan(_srv({"command": "npx", "args": ["some-random-mcp"]}))[0]
    assert (d.provider_id, d.jurisdiction) == ("custom_endpoint", "unknown")
    # version suffix stripped; docker image path resolves; bare binary command resolves
    d = _mcp_scan(_srv({"command": "npx", "args": ["@sentry/mcp-server@latest"]}))[0]
    assert d.provider_id == "sentry"
    d = _mcp_scan(_srv({"command": "docker", "args": ["run", "-i", "--rm", "-e", "GITHUB_TOKEN", "ghcr.io/github/github-mcp-server"]}))[0]
    assert d.provider_id == "github"
    d = _mcp_scan(_srv({"command": "/usr/local/bin/github-mcp-server", "args": ["stdio"]}))[0]
    assert d.provider_id == "github"


def test_mcp_vscode_servers_key():
    cfg = json.dumps({"servers": {"gh": {"command": "npx", "args": ["@modelcontextprotocol/server-github"]}}})
    dets = _mcp_scan(cfg, name="mcp.json", sub=".vscode")
    assert len(dets) == 1 and dets[0].kind == "mcp_server" and dets[0].provider_id == "github"


def test_mcp_structural_parse_claims_file():
    dets = _mcp_scan(_srv({"url": "https://api.deepseek.com/mcp"}))
    assert len(dets) == 1 and dets[0].kind == "mcp_server"  # no endpoint_reference duplicate


def test_mcp_malformed_falls_back_to_line_scan():
    dets = _mcp_scan('{"mcpServers": {broken "x": {"url": "https://api.openai.com/v1"}}}')
    assert not any(d.kind == "mcp_server" for d in dets)
    assert any(d.provider_id == "openai" for d in dets)  # URL still surfaces via line scanning


def test_mcp_ignored_directory():
    assert _mcp_scan(_srv({"url": "https://api.deepseek.com/mcp"}), sub="node_modules") == []


def test_mcp_server_names_do_not_bind_models():
    cfg = json.dumps({"mcpServers": {"deepseek-tools": {"command": "npx", "args": ["@modelcontextprotocol/server-github"]}}})
    d = _mcp_scan(cfg)[0]
    assert d.provider_id == "github" and d.provenance == "unknown" and d.model is None


def test_mcp_e2e_policy_gate(tmp_path, capsys):
    from borderlint import cli
    (tmp_path / ".mcp.json").write_text(_srv({"url": "https://api.deepseek.com/mcp"}))
    polf = tmp_path / "pol.json"
    polf.write_text(json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    rc = cli.main(["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii", "-f", "json"])
    doc = json.loads(capsys.readouterr().out)
    f = doc["findings"][0]
    assert rc == 1 and f["kind"] == "mcp_server" and f["severity"] == "fail" and "residency" in f["reasons"]


def test_agent_tool_curated_key_forms():
    from borderlint.detect import _scan_agent_tool_endpoints
    for stem in ("mcp", "mcp_server", "mcp_gateway", "agent_tool"):
        for suffix in ("url", "endpoint", "base_url", "host"):
            snake = f"{stem}_{suffix}"
            parts = snake.split("_")
            camel = parts[0] + "".join(p.title() for p in parts[1:])
            for key in (snake, snake.upper(), camel):
                ds = _scan_agent_tool_endpoints(".env", f"{key}=https://mcp.example.com/sse\n", kb)
                assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint", key


def test_agent_tool_endpoint_resolution():
    d = _scan_file("MCP_SERVER_URL=https://mcp.example.com/sse\n", ".env")
    assert len(d) == 1
    assert (d[0].kind, d[0].provider_id, d[0].jurisdiction) == (
        "agent_tool_endpoint", "custom_endpoint", "unknown")
    assert d[0].evidence == "MCP_SERVER_URL -> mcp.example.com"

    d = _scan_file("MCP_SERVER_URL=https://mcp.sentry.dev/mcp\n", ".env")
    assert len(d) == 1  # the generic known-host detector is suppressed
    assert (d[0].kind, d[0].provider_id, d[0].jurisdiction, d[0].sovereignty) == (
        "agent_tool_endpoint", "sentry", "us", "us")

    d = _scan_file("MCP_SERVER_URL=https://mcp.sentry.dev/mcp(foo)\n", ".env")
    assert len(d) == 1 and d[0].kind == "agent_tool_endpoint"
    assert d[0].provider_id == "sentry" and d[0].evidence == "MCP_SERVER_URL -> mcp.sentry.dev"

    d = _scan_file("mcp_endpoint: http://localhost:8931/sse\n", ".yaml")
    assert (d[0].provider_id, d[0].jurisdiction, d[0].sovereignty) == ("local", "local", "local")

    d = _scan_file("MCP_SERVER_URL=${MCP_GATEWAY_URL}/sse\n", ".env")
    assert (d[0].provider_id, d[0].jurisdiction) == ("custom_endpoint", "unknown")
    assert d[0].evidence == "MCP_SERVER_URL -> runtime-resolved"


def test_agent_tool_unicode_host_uses_idna_evidence():
    ds = _scan_file("MCP_SERVER_URL=https://mcp.例え.テスト/sse\n", ".env")
    assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint"
    assert ds[0].provider_id == "custom_endpoint" and ds[0].jurisdiction == "unknown"
    assert ds[0].evidence == "MCP_SERVER_URL -> mcp.xn--r8jz45g.xn--zckzah"


def test_agent_tool_runtime_known_host_suppresses_only_its_generic_occurrence():
    ds = _scan_file("MCP_SERVER_URL=https://mcp.sentry.dev/${PATH}\n", ".env")
    assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint"
    assert ds[0].provider_id == "custom_endpoint" and ds[0].jurisdiction == "unknown"
    assert ds[0].evidence == "MCP_SERVER_URL -> runtime-resolved"

    src = ("MCP_SERVER_URL=https://mcp.sentry.dev/${PATH}\n"
           "OTHER_URL=https://api.openai.com/v1\n")
    ds = _scan_file(src, ".env")
    assert {(d.kind, d.provider_id) for d in ds} == {
        ("agent_tool_endpoint", "custom_endpoint"), ("endpoint_reference", "openai")}


def test_agent_tool_environment_access_is_runtime_resolved():
    cases = [
        ("mcpServerUrl: process.env.MCP_SERVER_URL\n", ".ts", "mcpServerUrl"),
        ('mcp_server_url = os.getenv("MCP_SERVER_URL")\n', ".py", "mcp_server_url"),
    ]
    for src, suffix, key in cases:
        ds = _scan_file(src, suffix)
        assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint", key
        assert ds[0].provider_id == "custom_endpoint" and ds[0].jurisdiction == "unknown"
        assert ds[0].evidence == f"{key} -> runtime-resolved"


def test_agent_tool_camel_case_in_settings_object():
    ds = _scan_file('const settings = {agentToolEndpoint: "https://tools.internal.example/mcp"};\n', ".ts")
    assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint"
    assert ds[0].provider_id == "custom_endpoint" and ds[0].jurisdiction == "unknown"


def test_agent_tool_evidence_is_sanitized():
    sources = [
        "MCP_SERVER_URL=https://user:secret@mcp.example.com/sse?token=query-secret#fragment "
        "Authorization: header-secret\n",
        *(f"MCP_SERVER_URL=https://mcp.example.com{sep}AUTHORIZATION=header-secret\n"
          for sep in (";", "&", "`")),
    ]
    for src in sources:
        ds = _scan_file(src, ".env")
        assert len(ds) == 1 and ds[0].evidence == "MCP_SERVER_URL -> mcp.example.com"
        for leaked in ("user", "secret", "/sse", "query", "fragment", "Authorization", "AUTHORIZATION"):
            assert leaked not in ds[0].evidence


def test_agent_tool_negative_declarations():
    cases = [
        ('fetch("https://example.com/data")\n', ".ts"),
        ("url=https://example.com/data\n", ".env"),
        ("tool_url=https://example.com/mcp\n", ".env"),
        ("MCP_AUTH_URL=https://auth.example.com/authorize\n", ".env"),
        ("# MCP_SERVER_URL=https://mcp.example.com/sse\n", ".env"),
        ('// agentToolEndpoint: "https://mcp.example.com/sse"\n', ".ts"),
        ("x=1;# MCP_SERVER_URL=https://mcp.example.com/sse\n", ".env"),
        ('/* comment\nmcpServerUrl: "https://mcp.example.com/sse"\n*/\n', ".ts"),
        ("MCP_SERVER_URL=not-a-host\n", ".env"),
        ("MCP_SERVER_URL=./relative/path\n", ".env"),
    ]
    for src, suffix in cases:
        assert not any(d.kind == "agent_tool_endpoint" for d in _scan_file(src, suffix)), src


def test_agent_tool_comments_do_not_hide_real_declarations():
    src = ("x=1; // MCP_SERVER_URL=https://comment.example.com/sse\n"
           "/* comment\nmcpServerUrl: \"https://comment.example.com/sse\"\n*/\n"
           "mcpServerUrl: process.env.REAL_MCP_URL\n")
    ds = _scan_file(src, ".ts")
    assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint"
    assert ds[0].line == 5 and ds[0].evidence == "mcpServerUrl -> runtime-resolved"

    src = ("description: don't stop\n"
           "# MCP_SERVER_URL=https://comment.example.com/sse\n"
           "MCP_SERVER_URL=https://mcp.example.com/sse\n")
    ds = _scan_file(src, ".yaml")
    assert len(ds) == 1 and ds[0].line == 3
    assert ds[0].evidence == "MCP_SERVER_URL -> mcp.example.com"


def test_agent_tool_hash_is_not_comment_in_js():
    cases = [
        'class C { #mcpServerUrl = "https://mcp.example.com/sse"; }\n',
        'const re = /#/; mcpServerUrl = "https://mcp.example.com/sse";\n',
    ]
    for src in cases:
        ds = _scan_file(src, ".ts")
        assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint"
        assert ds[0].evidence == "mcpServerUrl -> mcp.example.com"


def test_agent_tool_duplicate_precedence_is_declaration_scoped():
    src = ('mcpServerUrl: "https://mcp.sentry.dev/mcp"; '
           'agentToolEndpoint: "https://tools.internal.example/mcp";\n')
    ds = _scan_file(src, ".ts")
    assert len(ds) == 2 and all(d.kind == "agent_tool_endpoint" for d in ds)

    src = ('mcpServerUrl: "https://mcp.sentry.dev/mcp"; '
           'const other = "https://api.openai.com/v1";\n')
    ds = _scan_file(src, ".ts")
    assert {(d.kind, d.provider_id) for d in ds} == {
        ("agent_tool_endpoint", "sentry"), ("endpoint_reference", "openai")}

    for value in ("https://mcp.sentry.dev/mcp", "https://mcp.sentry.dev/${PATH}"):
        src = f'mcpServerUrl: "{value}"; const other = "https://mcp.sentry.dev/other";\n'
        ds = _scan_file(src, ".ts")
        assert len(ds) == 2 and {d.kind for d in ds} == {"agent_tool_endpoint", "endpoint_reference"}
        assert next(d for d in ds if d.kind == "endpoint_reference").provider_id == "sentry"

    src = ('"🐍" * 30; mcp_server_url = "https://api.openai.com/mcp"; '
           'other = "https://api.openai.com/v1"\n')
    ds = _scan_file(src)
    assert len(ds) == 2 and {d.kind for d in ds} == {"agent_tool_endpoint", "endpoint_reference"}
    assert all(d.provider_id == "openai" for d in ds)

    src = '\fmcp_server_url = "https://api.openai.com/mcp"; other = "https://api.deepseek.com/v1"\n'
    ds = _scan_file(src)
    assert len(ds) == 2 and {d.kind for d in ds} == {"agent_tool_endpoint", "endpoint_reference"}
    assert {d.provider_id for d in ds} == {"openai", "deepseek"}

    structural = json.dumps({"MCP_SERVER_URL": "https://mcp.example.com/sse",
                             "mcpServers": {"srv": {"url": "https://api.deepseek.com/mcp"}}})
    ds = _mcp_scan(structural)
    assert len(ds) == 1 and ds[0].kind == "mcp_server"

    ds = _mcp_scan('{"mcpServers": {broken, "MCP_SERVER_URL": "https://mcp.example.com/sse"}}')
    assert len(ds) == 1 and ds[0].kind == "agent_tool_endpoint"


def test_agent_tool_model_reference_binding_excluded():
    ds = _scan_file('MCP_SERVER_URL = "https://api.openai.com/mcp"\nMODEL = "gpt-4o"\n')
    tool = next(d for d in ds if d.kind == "agent_tool_endpoint")
    ref = next(d for d in ds if d.kind == "model_reference")
    assert tool.provider_id == "openai" and tool.provenance == "unknown" and tool.model is None
    assert ref.model == "gpt-4o" and ref.provenance == "us"

    ds = _scan_file('import openai\nMCP_SERVER_URL = "https://mcp.sentry.dev/mcp"\nMODEL = "gpt-4o"\n')
    provider = next(d for d in ds if d.kind == "sdk_import")
    tool = next(d for d in ds if d.kind == "agent_tool_endpoint")
    assert provider.model == "gpt-4o" and provider.provenance == "us"
    assert tool.model is None and tool.provenance == "unknown"
    assert not any(d.kind == "model_reference" for d in ds)


def test_agent_tool_policy_waivers_and_exit_codes(tmp_path, capsys):
    from borderlint import cli
    cases = [
        ("allowed", "MCP_SERVER_URL=https://mcp.sentry.dev/mcp\n", ["us"], "warn", "ok", 0),
        ("disallowed", "MCP_SERVER_URL=https://mcp.sentry.dev/mcp\n", ["hk"], "warn", "fail", 1),
        ("unknown-warn", "MCP_SERVER_URL=https://mcp.example.com/sse\n", ["hk"], "warn", "warn", 0),
        ("unknown-fail", "MCP_SERVER_URL=https://mcp.example.com/sse\n", ["hk"], "fail", "fail", 1),
        ("local", "mcp_endpoint=http://localhost:8931/sse\n", ["hk"], "fail", "ok", 0),
        ("waiver", "MCP_SERVER_URL=https://mcp.sentry.dev/mcp # borderlint: allow approved SEC-7\n",
         ["hk"], "warn", "waived", 0),
    ]
    for name, declaration, allow, on_unknown, severity, expected_rc in cases:
        root = tmp_path / name
        root.mkdir()
        (root / ".env").write_text(declaration)
        polf = root / "policy.json"
        polf.write_text(json.dumps({"classifications": {"customer-pii": allow}, "on_unknown": on_unknown}))
        rc = cli.main(["scan", str(root), "-p", str(polf), "-c", "customer-pii", "-f", "json"])
        findings = json.loads(capsys.readouterr().out)["findings"]
        assert rc == expected_rc and len(findings) == 1, name
        assert findings[0]["kind"] == "agent_tool_endpoint" and findings[0]["severity"] == severity, name
        if name in ("disallowed", "waiver"):
            assert "residency" in findings[0]["reasons"]
        if name.startswith("unknown"):
            assert "unknown" in findings[0]["reasons"]
        if name == "waiver":
            assert findings[0]["waiver"] == "approved SEC-7"


def test_agent_tool_existing_renderers_end_to_end(tmp_path, capsys):
    from borderlint import cli
    (tmp_path / ".env").write_text(
        "MCP_SERVER_URL=https://user:secret@mcp.example.com/sse?token=query-secret;"
        "AUTHORIZATION=header-secret\n")
    polf = tmp_path / "policy.json"
    polf.write_text(json.dumps({"classifications": {"customer-pii": ["hk"]}, "on_unknown": "warn"}))
    for fmt in ("text", "json", "sarif", "sbom", "evidence", "html", "mermaid", "badge"):
        rc = cli.main(["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii", "-f", fmt])
        out = capsys.readouterr().out
        assert rc == 0, fmt
        for leaked in ("user:secret", "query-secret", "header-secret", "fragment", "/sse"):
            assert leaked not in out, (fmt, leaked)
        if fmt in ("json", "sarif", "sbom", "badge"):
            json.loads(out)
        if fmt == "json":
            finding = json.loads(out)["findings"][0]
            assert finding["kind"] == "agent_tool_endpoint"
            assert finding["evidence"] == "MCP_SERVER_URL -> mcp.example.com"
        elif fmt == "sbom":
            assert json.loads(out)["components"][0]["sites"][0]["kind"] == "agent_tool_endpoint"
        elif fmt in ("text", "evidence"):
            assert "MCP_SERVER_URL -> mcp.example.com" in out
        elif fmt == "html":
            assert "MCP_SERVER_URL" in out and "mcp.example.com" in out


def test_mcp_map_unknown_provider_id_rejected():
    import pytest
    from borderlint import kb as kbmod
    bad = {"updated": "2026-08-13", "servers": {"x-server": "no-such-provider"}}
    real = kbmod.files
    class _P:
        def __init__(self, inner): self._inner = inner
        def joinpath(self, name):
            if name == "data/mcp_servers.json":
                class _F:
                    def read_text(self, enc): return json.dumps(bad)
                return _F()
            return self._inner.joinpath(name)
    try:
        kbmod.files = lambda pkg: _P(real(pkg))
        with pytest.raises(ValueError, match="no-such-provider"):
            kbmod.load_kb()
    finally:
        kbmod.files = real


def _sur(policy=None, classification=None):
    from borderlint.report import suricata
    return suricata([], kb, policy, classification)


def test_suricata_policy_selection():
    out = _sur({"classifications": {"c": ["sg", "uk"]}}, "c")
    assert 'content:"api.deepseek.com"' in out            # cn host: disallowed
    assert 'content:"api.openai.com"' in out              # us host: disallowed
    assert 'content:"dashscope-intl.aliyuncs.com"' not in out  # sg host of a mixed provider: allowed
    assert 'content:"dashscope.aliyuncs.com"' in out      # cn host of the same provider: disallowed
    assert 'content:"api.stability.ai"' not in out        # gb host allowed via the uk alias
    assert 'content:"openrouter.ai"' in out               # unknown jurisdiction alerts


def test_suricata_region_scheme_always_alerts():
    out = _sur({"classifications": {"c": ["cn"]}}, "c")
    assert "modelarts-maas.com" in out and "region-dependent" in out  # cn default, still alerts
    assert 'content:"bedrock-runtime"' in out


def test_suricata_inventory_and_determinism():
    a, b = _sur(), _sur()
    assert a == b  # byte-identical
    n_hosts = len({h for _p, h, _pid, _j in kb._eps})
    assert sum(ln.startswith("alert tls ") for ln in a.splitlines()) == n_hosts
    assert "sid:1900000;" in a and "rev:1;" in a
    assert 'metadata:borderlint_provider' in a and "classtype:policy-violation" in a


def test_suricata_export_does_not_gate(tmp_path, capsys):
    from borderlint import cli
    (tmp_path / "app.py").write_text("import openai\n")
    polf = tmp_path / "pol.json"
    polf.write_text(json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    rc = cli.main(["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii", "-f", "suricata"])
    out = capsys.readouterr().out
    assert rc == 0 and "alert tls" in out and "disallowed AI egress" in out


def test_sarif_output():
    import json as _json
    from borderlint.report import sarif
    f = evaluate(_scan_file("import openai\n"), _pol(["hk"]), "customer-pii", kb)
    doc = _json.loads(sarif(f, kb))
    assert doc["version"] == "2.1.0"
    assert doc["runs"][0]["tool"]["driver"]["name"] == "borderlint"
    assert len(doc["runs"][0]["results"]) == len(f)
    assert doc["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["region"]["startLine"] >= 1


def test_sarif_waived_suppressed():
    import json as _json
    from borderlint.report import sarif
    f = evaluate(_scan_file("import openai  # borderlint: allow ok per SEC-9\n"), _pol(["hk"]), "customer-pii", kb)
    doc = _json.loads(sarif(f, kb))
    waived = [r for r in doc["runs"][0]["results"] if r.get("suppressions")]
    assert waived and waived[0]["level"] == "note"


def test_badge_policy_mode_clean():
    import json as _json
    from borderlint.report import badge
    # No detections = clean
    f = evaluate([], _pol(["hk"]), "customer-pii", kb)
    doc = _json.loads(badge(f, kb, _pol(["hk"])))
    assert doc["schemaVersion"] == 1
    assert doc["label"] == "borderlint"
    assert doc["message"] == "clean"
    assert doc["color"] == "green"


def test_badge_policy_mode_violations():
    import json as _json
    from borderlint.report import badge
    # openai (us) with policy allowing only hk = failure
    f = evaluate(_scan_file("import openai\n"), _pol(["hk"]), "customer-pii", kb)
    doc = _json.loads(badge(f, kb, _pol(["hk"])))
    assert doc["schemaVersion"] == 1
    assert doc["label"] == "borderlint"
    assert "flagged" in doc["message"]
    assert doc["color"] == "red"


def test_badge_inventory_mode():
    import json as _json
    from borderlint.report import badge
    from borderlint.policy import Finding
    # No policy = inventory mode - create findings directly
    detections = _scan_file("import openai\n")
    f = [Finding(d, "ok", []) for d in detections]
    doc = _json.loads(badge(f, kb, None))
    assert doc["schemaVersion"] == 1
    assert doc["label"] == "borderlint"
    assert "flows" in doc["message"]
    assert doc["color"] == "blue"


def test_badge_warn_only_yellow():
    """Badge with warnings but no failures yields yellow."""
    import json as _json
    from borderlint.report import badge
    # azure -> unknown jurisdiction; on_unknown: warn produces warn severity
    d = dets('u = "myresource.openai.azure.com"\n')  # azure -> unknown
    f = evaluate(d, {"classifications": {"c": ["hk"]}, "on_unknown": "warn"}, "c", kb)
    assert all(x.severity == "warn" for x in f)
    doc = _json.loads(badge(f, kb, {"classifications": {"c": ["hk"]}, "on_unknown": "warn"}))
    assert doc["schemaVersion"] == 1
    assert doc["label"] == "borderlint"
    assert "flagged" in doc["message"]
    assert doc["color"] == "yellow"


def test_badge_zero_flows_inventory():
    """Badge in inventory mode with 0 detections emits '0 flows'."""
    import json as _json
    from borderlint.report import badge
    from borderlint.policy import Finding
    doc = _json.loads(badge([], kb, None))
    assert doc["schemaVersion"] == 1
    assert doc["label"] == "borderlint"
    assert doc["message"] == "0 flows"
    assert doc["color"] == "blue"


def test_badge_exit_code_non_gating(tmp_path):
    """Badge format exits 0 regardless of violations (non-gating export)."""
    import json as _json
    from borderlint import cli
    src = tmp_path / "app.py"
    src.write_text("import openai\n")
    polf = tmp_path / "pol.json"
    polf.write_text(_json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    # badge format should exit 0 even with violations
    assert cli.main(["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii", "-f", "badge"]) == 0


def test_drift26_new_providers_resolve():
    def res(host):
        m = kb.match_endpoint(host)
        return (m[2], kb.category(m[0])) if m else None
    assert res("api.ai21.com") == ("il", "inference")
    assert res("api.stability.ai")[0] == "gb" and res("api.nlpcloud.io")[0] == "fr"
    assert res("api.bfl.ai")[0] == "de"                 # global endpoint -> company seat
    assert res("api.us.bfl.ai")[0] == "us" and res("api.eu.bfl.ai")[0] == "eu"  # regional split
    assert res("api.deepgram.com") == ("us", "speech")  # speech category
    assert res("polly.ap-east-1.amazonaws.com") == ("hk", "speech")  # aws region scheme
    assert res("us.inference.heroku.com")[0] == "us" and res("inference.heroku.com")[0] == "unknown"
    assert res("api.aimlapi.com") == ("unknown", "aggregator")
    assert res("ml.cloud.ibm.com")[0] == "unknown" and res("api.libertai.io")[0] == "unknown"
    assert kb.match_sdk("voyageai") == "voyage" and kb.match_sdk("elevenlabs") == "elevenlabs"


def _ctx(juris, **polkw):
    """A single flagged flow to `juris` -> (findings, parsed JSON report)."""
    import json as _json
    from borderlint.report import as_json
    pol = _pol(["xx"], **polkw)
    f = evaluate([Detection("openai", "sdk_import", "openai", "f.py", 1, juris)], pol, "customer-pii", kb)
    return f, _json.loads(as_json(f, kb, pol))


def test_gba_ref_for_cn_gba_only():
    _, gba = _ctx("CN-GBA", home_regime="pdpo")
    assert any("GBA Standard Contract" in r for r in gba["references"])
    _, cn = _ctx("cn", home_regime="pdpo")  # Beijing is outside the GBA -> PIPL, not the GBA contract
    assert not any("GBA Standard Contract" in r for r in cn["references"])
    assert any("PIPL" in r for r in cn["references"])


def test_gdpr_ref_for_eu_code():
    _, doc = _ctx("de", home_regime="pdpo")
    assert any("GDPR" in r for r in doc["references"])


def test_regime_tags_pdpo_pipl():
    _, doc = _ctx("cn", home_regime="pdpo")
    assert set(doc["regimes"]) == {"PDPO", "PIPL"}


def test_context_does_not_change_verdict():
    import json as _json
    from borderlint.report import sarif
    f = evaluate([Detection("openai", "sdk_import", "openai", "f.py", 1, "cn")],
                 _pol(["xx"], home_regime="pdpo"), "customer-pii", kb)
    assert f[0].severity == "fail"  # tags/refs never alter severity
    doc = _json.loads(sarif(f, kb))
    res = doc["runs"][0]["results"]
    assert len(res) == 1 and res[0]["level"] == "error"
    blob = _json.dumps(doc)
    assert "GBA" not in blob and "PIPL" not in blob and "regimes" not in blob  # SARIF carries no context


def _ctx2(jurs, **polkw):
    """(arrangement refs, regime tags) for flagged flows to `jurs` under a policy."""
    from borderlint.report import _arrangements, _regimes
    dets = [Detection(f"p{i}", "sdk_import", "p", "a.py", i + 1, j) for i, j in enumerate(jurs)]
    pol = _pol(["xx"], **polkw)
    f = evaluate(dets, pol, "customer-pii", kb)
    return _arrangements(f, pol), _regimes(f, pol)


def test_macao_home_gba_contract_and_tags():
    arr, reg = _ctx2(["CN-GBA"], home_location="mo")
    assert any("Mainland, Macao" in a for a in arr)
    assert set(reg) == {"Macao PDPA", "PIPL"}


def test_hk_home_location_contract_and_tags():
    arr, reg = _ctx2(["CN-GBA"], home_location="hk")
    assert any("Mainland, Hong Kong" in a for a in arr)
    assert set(reg) == {"PDPO", "PIPL"}


def test_both_sars_surface_both_contracts():
    arr, _ = _ctx2(["hk", "mo"], home_location="CN-GBA")
    assert any("Mainland, Hong Kong" in a for a in arr) and any("Mainland, Macao" in a for a in arr)


def test_macao_destination_implies_macao_tag():
    _, reg = _ctx2(["mo"], home_location="hk")
    assert set(reg) == {"PDPO", "Macao PDPA"}


def test_plain_cn_surfaces_no_gba_contract():
    arr, _ = _ctx2(["cn"], home_location="hk")
    assert not any("Mainland, Hong Kong" in a or "Mainland, Macao" in a for a in arr)
    assert any("PIPL cross-border" in a for a in arr)


def test_home_regime_pdpo_back_compat():
    arr, reg = _ctx2(["CN-GBA"], home_regime="pdpo")
    assert any("GBA Standard Contract" in a for a in arr) and set(reg) == {"PDPO", "PIPL"}


def test_home_regime_pipl_back_compat():
    arr, reg = _ctx2(["CN-GBA"], home_regime="pipl")
    assert any("GBA Standard Contract" in a for a in arr) and "PIPL" in reg


def test_mo_destination_no_macao_tag_under_home_regime():
    _, reg = _ctx2(["mo"], home_regime="pdpo")  # back-compat: Macao tag is home_location-only
    assert "Macao PDPA" not in reg


def test_uk_allowlist_permits_gb_flow():  # uk is an alias for gb
    f = evaluate([Detection("openai", "sdk_import", "openai", "f.py", 1, "gb")],
                 _pol(["uk", "sg"]), "customer-pii", kb)
    assert f[0].severity == "ok"


def test_uk_home_location_normalises_to_gb():
    import json, os, tempfile
    from borderlint.policy import load_policy
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"classifications": {"customer-pii": ["hk"]}, "home_location": "uk"}, fh)
    assert load_policy(p)["home_location"] == "gb"


def test_unmapped_home_location_degrades_gracefully():
    arr, reg = _ctx2(["us"], home_location="br")  # br (Brazil) has no entry in the regime map
    assert arr == [] and reg == []


def test_apac_emea_home_locations():
    arr, reg = _ctx2(["us"], home_location="jp")
    assert reg == ["APPI"] and any("APPI cross-border" in a for a in arr)
    arr, reg = _ctx2(["us"], home_location="uk")  # alias -> gb
    assert reg == ["UK GDPR / DPA 2018"] and any("IDTA" in a for a in arr)
    _, reg = _ctx2(["us"], home_location="kr")
    assert reg == ["PIPA"]
    arr, reg = _ctx2(["us"], home_location="au")
    assert reg == ["Privacy Act / APPs"] and any("Australian Privacy Principle 8" in a for a in arr)
    arr, reg = _ctx2(["sg"], home_location="my")
    assert "PDPA (MY)" in reg and any("s.129" in a for a in arr)


def test_eu_home_surfaces_gdpr_reference_not_tag():
    arr, reg = _ctx2(["us"], home_location="eu")     # GDPR is a reference, never a regime tag
    assert reg == [] and any("GDPR" in a for a in arr)
    arr2, reg2 = _ctx2(["de"], home_location="eu")   # eu home + eu dest: GDPR ref once, still no tag
    assert reg2 == [] and sum("GDPR" in a for a in arr2) == 1


def test_home_location_does_not_change_verdict():
    d = [Detection("openai", "sdk_import", "openai", "f.py", 1, "us")]
    base = evaluate(d, _pol(["hk"]), "customer-pii", kb)
    homed = evaluate(d, _pol(["hk"], home_location="jp"), "customer-pii", kb)
    assert base[0].severity == homed[0].severity == "fail"  # home_location is context only


def test_malformed_home_location_warns_not_fails(capsys):
    import json, os, tempfile
    from borderlint.policy import load_policy
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"classifications": {"customer-pii": ["hk"]}, "home_location": "United Kingdom"}, fh)
    data = load_policy(p)  # must not raise
    assert data["home_location"] == "United Kingdom"
    assert "warning" in capsys.readouterr().err.lower()


def test_unmapped_destination_no_regime_tag():
    _, reg = _ctx2(["us"], home_location="hk")  # hk -> PDPO; us maps to no regime -> no tag
    assert reg == ["PDPO"]


def _two_flows():
    return evaluate([Detection("openai", "sdk_import", "openai", "a.py", 3, "us"),
                     Detection("deepseek", "sdk_import", "deepseek", "b.py", 1, "cn")],
                    _pol(["hk"]), "customer-pii", kb)


def test_sbom_envelope_and_flows():
    import json as _json
    from borderlint.report import sbom
    doc = _json.loads(sbom(_two_flows(), kb))
    assert doc["schema"] == "borderlint.ai-dataflow-sbom/1"
    assert doc["kb_updated"] == kb.updated and "borderlint" in doc
    pids = [c["provider"] for c in doc["components"]]
    assert pids == sorted(pids) == ["deepseek", "openai"]
    oa = next(c for c in doc["components"] if c["provider"] == "openai")
    assert oa["jurisdictions"] == ["us"] and oa["sites"][0]["file"] == "a.py"


def test_sbom_is_severity_free():
    from borderlint.report import sbom
    f = evaluate([Detection("openai", "sdk_import", "openai", "a.py", 1, "us")], _pol(["hk"]), "customer-pii", kb)
    assert f[0].severity == "fail"  # would gate under a normal format
    blob = sbom(f, kb)
    assert "severity" not in blob and "level" not in blob and "fail" not in blob


def test_sbom_deterministic_regardless_of_input_order():
    from borderlint.report import sbom
    f = _two_flows()
    assert sbom(f, kb) == sbom(list(reversed(f)), kb)  # input order must not change bytes


def test_sbom_does_not_gate():
    import json as _json
    import os
    import tempfile
    import borderlint.cli as cli
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "app.py"), "w") as fh:
        fh.write("import openai\n")  # us, would fail an hk-only policy
    polf = os.path.join(d, "pol.json")
    with open(polf, "w") as fh:
        fh.write(_json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    assert cli.main(["scan", d, "--policy", polf, "--classification", "customer-pii", "--format", "sbom"]) == 0
    assert cli.main(["scan", d, "--format", "sbom"]) == 0  # inventory, no policy


def _comp(pid, name, jurs):
    return {"provider": pid, "name": name, "jurisdictions": jurs, "sites": []}


def _diff_exit(old_comps, new_comps):
    import json as _json
    import os
    import tempfile
    import borderlint.cli as cli
    d = tempfile.mkdtemp()
    paths = []
    for i, comps in enumerate((old_comps, new_comps)):
        p = os.path.join(d, f"{i}.json")
        with open(p, "w") as fh:
            _json.dump({"schema": "borderlint.ai-dataflow-sbom/1", "components": comps}, fh)
        paths.append(p)
    return cli.main(["diff", paths[0], paths[1]])


def test_diff_flows_added_removed_and_swap():
    from borderlint.report import diff_flows
    old = {"components": [_comp("openai", "OpenAI", ["us"])]}
    new = {"components": [_comp("deepseek", "DeepSeek", ["cn"])]}
    d = diff_flows(old, new)
    assert [(f["provider"], f["jurisdiction"]) for f in d["added"]] == [("deepseek", "cn")]
    assert [(f["provider"], f["jurisdiction"]) for f in d["removed"]] == [("openai", "us")]
    ds = diff_flows(new, old)  # swap inverts added/removed
    assert [(f["provider"], f["jurisdiction"]) for f in ds["added"]] == [("openai", "us")]
    assert [(f["provider"], f["jurisdiction"]) for f in ds["removed"]] == [("deepseek", "cn")]


def test_diff_new_nonlocal_egress_gates():
    assert _diff_exit([], [_comp("openai", "OpenAI", ["us"])]) == 1


def test_diff_new_unknown_gates():
    assert _diff_exit([], [_comp("custom_endpoint", "Custom", ["unknown"])]) == 1


def test_diff_local_only_does_not_gate():
    assert _diff_exit([], [_comp("local", "Local inference", ["local"])]) == 0


def test_diff_removed_only_does_not_gate():
    assert _diff_exit([_comp("openai", "OpenAI", ["us"])], []) == 0


def test_diff_rejects_non_sbom_input():
    import json as _json
    import os
    import tempfile
    import borderlint.cli as cli
    d = tempfile.mkdtemp()
    bad = os.path.join(d, "bad.json")
    with open(bad, "w") as fh:
        _json.dump({"hello": "world"}, fh)
    good = os.path.join(d, "good.json")
    with open(good, "w") as fh:
        _json.dump({"schema": "borderlint.ai-dataflow-sbom/1", "components": []}, fh)
    assert cli.main(["diff", good, bad]) == 2
    assert cli.main(["diff", bad, good]) == 2


def _api(content, suffix=".ts"):
    return [d for d in _scan_file(content, suffix) if d.kind == "api_call"]


def test_openai_compat_runtime_host_unknown():
    d = _api("const u = `${LLAMA_URL}/v1/chat/completions`;\nfetch(u);\n")
    assert len(d) == 1 and d[0].provider_id == "custom_endpoint" and d[0].jurisdiction == "unknown"


def test_openai_compat_host_outside_literal_unknown():
    d = _api('r = base + "/v1/chat/completions"\n', ".py")
    assert len(d) == 1 and d[0].jurisdiction == "unknown"


def test_openai_compat_loopback_local():
    d = _api('fetch("http://localhost:8080/v1/chat/completions")\n')
    assert len(d) == 1 and d[0].provider_id == "local" and d[0].jurisdiction == "local"


def test_openai_compat_known_host_identified_once():
    ds = _scan_file('fetch("https://api.openai.com/v1/chat/completions")\n', ".ts")
    oa = [x for x in ds if x.provider_id == "openai"]
    assert len(oa) == 1 and oa[0].jurisdiction == "us"  # not double-counted by the api_call detector


def test_openai_compat_known_host_cn():
    ds = _scan_file('r = requests.post("https://api.deepseek.com/v1/chat/completions")\n', ".py")
    dk = [x for x in ds if x.provider_id == "deepseek"]
    assert len(dk) == 1 and dk[0].jurisdiction == "cn"


def test_openai_compat_non_ai_v1_not_flagged():
    assert _api('fetch("https://internal.example/v1/users")\nx = "/api/v1/health"\n') == []


def test_mlabel_entity_escape():
    from borderlint.report import _mlabel
    assert _mlabel("a#b") == '"a#35;b"'
    assert _mlabel('a"b') == '"a#quot;b"'
    assert _mlabel('a#"b') == '"a#35;#quot;b"'  # # escaped first; the quote-escape's # is not re-escaped


def test_mermaid_labels_are_quoted():
    from borderlint.report import mermaid
    f = evaluate([Detection("custom_endpoint", "api_call", "/v1/chat/completions", "a.ts", 1, "unknown")],
                 _pol(["hk"]), "customer-pii", kb)
    out = mermaid(f, kb)
    assert 'app(["Your application"])' in out
    assert '["Custom / OpenAI-compatible endpoint (Unknown)"]' in out  # provider label + sovereignty bloc
    assert 'subgraph j_unknown["unknown"]' in out             # zone titled by the jurisdiction code
    assert "custom_endpoint__unknown[" in out                 # node id is per (provider, jurisdiction)


def _tmp_with(files):
    import os
    import tempfile
    d = tempfile.mkdtemp()
    for name, content in files.items():
        with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
            fh.write(content)
    return d


def test_project_label_package_json():
    import json as _json
    from borderlint.report import project_label
    d = _tmp_with({"package.json": _json.dumps({"name": "acme-bot", "version": "1.2.3"})})
    assert project_label(d) == "acme-bot@1.2.3"


def test_project_label_pyproject():
    from borderlint.report import project_label
    d = _tmp_with({"pyproject.toml": '[project]\nname = "acme"\nversion = "0.4.0"\n'})
    assert project_label(d) == "acme@0.4.0"


def test_project_label_name_only():
    from borderlint.report import project_label
    d = _tmp_with({"package.json": '{"name": "nameonly"}'})
    assert project_label(d) == "nameonly"


def test_project_label_dir_fallback():
    import os
    from borderlint.report import project_label
    d = _tmp_with({"README.md": "hi"})  # no manifest, no git
    assert project_label(d) == os.path.basename(d)


def test_project_label_sanitizes_and_escapes():
    import json as _json
    from borderlint.report import project_label, mermaid
    d = _tmp_with({"package.json": _json.dumps({"name": 'a"b#c\nd', "version": "1"})})
    lab = project_label(d)
    assert "\n" not in lab and lab.endswith("@1")  # collapsed to a single line, version kept
    out = mermaid(evaluate([Detection("openai", "sdk_import", "openai", "a.py", 1, "us")],
                           _pol(["hk"]), "customer-pii", kb), kb, None, lab)
    assert "#quot;" in out and "#35;" in out       # the " and # are escaped in the root node


def test_project_label_git_tag_wins():
    import os
    import shutil
    import subprocess
    from borderlint.report import project_label
    if not shutil.which("git"):
        return  # skip when git is unavailable
    d = _tmp_with({"pyproject.toml": '[project]\nname = "gitproj"\nversion = "9.9.9"\n'})
    g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, check=True)
    g("init", "-q")
    g("-c", "user.name=t", "-c", "user.email=t@t", "commit", "--allow-empty", "-q", "-m", "x")
    g("tag", "v2.0.0")
    assert project_label(d) == "gitproj@v2.0.0"  # git tag preferred over the manifest's 9.9.9


def test_mermaid_multi_jurisdiction_provider():
    from borderlint.report import mermaid
    f = evaluate([Detection("aws_bedrock", "endpoint_reference", "x", "a.py", 1, "us"),
                  Detection("aws_bedrock", "endpoint_reference", "y", "a.py", 2, "de")],
                 _pol(["hk"]), "customer-pii", kb)
    out = mermaid(f, kb)
    assert 'subgraph j_us["us"]' in out and 'subgraph j_de["de"]' in out   # zones titled by code
    assert "aws_bedrock__us[" in out and "aws_bedrock__de[" in out          # distinct node per zone
    assert "app --> aws_bedrock__us" in out and "app --> aws_bedrock__de" in out  # an edge to each


def test_precommit_hook_definition():
    # The hook wraps `borderlint scan` and must NOT pass pre-commit's staged-file list — borderlint
    # resolves/de-dups at directory granularity (ci-integration spec: "scans the path, not the list").
    import os
    txt = open(os.path.join(os.path.dirname(__file__), "..", ".pre-commit-hooks.yaml"), encoding="utf-8").read()
    assert "id: borderlint" in txt
    assert "entry: borderlint scan" in txt
    assert "pass_filenames: false" in txt


def test_gitlab_ci_recipe():
    import os
    txt = open(os.path.join(os.path.dirname(__file__), "..", "examples", "ci", "gitlab-ci.yml"),
               encoding="utf-8").read()
    assert "image: python:3.12-slim" in txt
    assert "python -m pip install --no-cache-dir borderlint" in txt
    assert "borderlint scan . --policy residency.json --classification customer-pii" in txt
    assert "'$CI_PIPELINE_SOURCE == \"merge_request_event\"'" in txt
    assert "'$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH'" in txt
    assert "allow_failure" not in txt
    assert "|| true" not in txt


def test_vector_store_detection():
    # A managed vector DBaaS import is detected as a data sink: category vector_store, jurisdiction unknown.
    d = {x.provider_id: x for x in dets('import pinecone\nimport qdrant_client\n')}
    assert d["pinecone"].jurisdiction == "unknown" and kb.category("pinecone") == "vector_store"
    assert d["qdrant"].jurisdiction == "unknown" and kb.category("qdrant") == "vector_store"
    assert kb.category("openai") == "inference"  # default for an inference provider


def test_new_inference_providers_resolve():
    by = {d.provider_id: d.jurisdiction for d in dets(
        'import cerebras\nimport baseten\na = "https://api.fireworks.ai/inference/v1"\n')}
    assert by["cerebras"] == "us"
    assert by["baseten"] == "us"
    assert by["fireworks_ai"] == "us"


def test_category_in_output_does_not_change_verdict():
    from borderlint.report import as_json, sbom, text
    import json as _json
    # Same flow scanned with on_unknown warn -> a vector store resolves unknown but must not fail.
    f = evaluate(dets('import pinecone\n'), _pol(["hk"], on_unknown="warn"), "customer-pii", kb)
    assert all(x.severity != "fail" for x in f)              # category doesn't gate; unknown+warn -> warn
    assert "(vector store)" in text(f, kb)                   # text annotates the sink
    assert _json.loads(as_json(f, kb))["findings"][0]["category"] == "vector_store"
    assert _json.loads(sbom(f, kb))["components"][0]["category"] == "vector_store"


def test_oversized_file_is_skipped():
    # A file over the cap is excluded (memory-exhaustion guard); a normal file is still scanned.
    from borderlint.detect import MAX_FILE_BYTES
    big = 'import openai\n' + ('# ' + 'x' * 80 + '\n') * ((MAX_FILE_BYTES // 82) + 1)
    assert len(big.encode()) > MAX_FILE_BYTES
    assert _scan_file(big, ".py") == []                       # skipped: nothing detected
    assert {d.provider_id for d in _scan_file('import openai\n', ".py")} == {"openai"}  # normal still scans


def test_vertex_ai_gcp_region_resolution():
    # Vertex region lives in the host (like Bedrock/Azure); the global endpoint carries none.
    r = {h: kb.match_endpoint(h) for h in [
        "asia-east2-aiplatform.googleapis.com", "europe-west4-aiplatform.googleapis.com",
        "us-central1-aiplatform.googleapis.com", "aiplatform.googleapis.com",
        "aiplatform.eu.rep.googleapis.com"]}
    assert r["asia-east2-aiplatform.googleapis.com"] == ("vertex_ai", "aiplatform.googleapis.com", "hk")
    assert r["europe-west4-aiplatform.googleapis.com"][2] == "nl"
    assert r["us-central1-aiplatform.googleapis.com"][2] == "us"
    assert r["aiplatform.googleapis.com"][2] == "unknown"            # global endpoint -> unknown
    assert r["aiplatform.eu.rep.googleapis.com"][2] == "eu"          # multi-region rep host


def test_drift_providers_resolve():
    assert kb.match_endpoint("gigachat.devices.sberbank.ru")[2] == "ru"
    assert kb.match_endpoint("api.sarvam.ai")[2] == "in"
    assert kb.match_endpoint("api.scaleway.ai")[2] == "fr"
    assert kb.match_endpoint("ark.cn-beijing.volces.com")[0:1] + (kb.match_endpoint("ark.cn-beijing.volces.com")[2],) == ("volcengine", "cn")
    assert kb.match_sdk("ollama") == "ollama" and kb.default_jurisdiction("ollama") == "local"
    assert kb.match_endpoint("https://max.ai/v1") is None            # x.ai host must not false-match


def test_minimax_split_endpoints():
    assert kb.match_endpoint("api.minimaxi.com")[2] == "cn"          # China endpoint
    assert kb.match_endpoint("api.minimax.io")[2] == "unknown"       # intl endpoint, DC undocumented


# --- Sovereignty dimension ---------------------------------------------------

def _det(pid="openai", juris="us", evidence="openai"):
    sov = kb.resolve_sovereignty(pid, evidence, juris)
    return Detection(pid, "sdk_import", evidence, "f.py", 1, juris, sovereignty=sov)


def _sov_pol(allow, **kw):
    """A policy with a sovereignty allow-list for customer-pii."""
    return {"classifications": {"customer-pii": ["hk", "CN-GBA", "sg", "us", "gb", "eu", "uk"]},
            "sovereignty": {"classifications": {"customer-pii": allow}}, **kw}


def test_sovereignty_resolution():
    # Bedrock ap-east-1 -> residency hk, sovereignty us (provider's home sovereign, not the region's)
    d = dets('u = "https://bedrock-runtime.ap-east-1.amazonaws.com/m"\n')[0]
    assert d.jurisdiction == "hk" and d.sovereignty == "us"
    # Provider sovereignty matches residency for home-sovereign providers
    assert dets('a = "https://api.deepseek.com"\n')[0].sovereignty == "cn"
    assert dets('a = "https://api.stability.ai"\n')[0].sovereignty == "uk"
    assert dets('a = "https://gigachat.devices.sberbank.ru"\n')[0].sovereignty == "ru"
    assert dets('a = "https://api.sarvam.ai"\n')[0].sovereignty == "in"
    assert dets('a = "https://api.ai21.com"\n')[0].sovereignty == "il"
    assert dets('import mistralai\n')[0].sovereignty == "eu"
    # Cohere: US endpoint (residency us) but Canadian-headquartered → sovereignty ca (orthogonal)
    c = dets('import cohere\n')[0]
    assert c.jurisdiction == "us" and c.sovereignty == "ca"
    # Loopback / self-hosted -> local sovereignty (no external sovereign)
    assert cfg("base_url: http://localhost:8080\n")[0].sovereignty == "local"
    assert dets('import ollama\n')[0].sovereignty == "local"
    # Aggregators and custom endpoints -> unknown sovereignty
    assert dets('import litellm\n')[0].sovereignty == "unknown"
    assert cfg("base_url: https://llm.acme.cn/v1\n")[0].sovereignty == "unknown"


def test_sovereignty_host_override():
    # AWS China regions (Sinnet/NWCD) override the provider sovereignty us -> cn
    d = dets('u = "https://bedrock-runtime.cn-north-1.amazonaws.com.cn/m"\n')[0]
    assert d.jurisdiction == "cn" and d.sovereignty == "cn"
    d2 = dets('u = "bedrock-runtime.cn-northwest-1.amazonaws.com.cn"\n')[0]
    assert d2.sovereignty == "cn"


def test_sovereignty_unknown_fail():
    # sovereignty.on_unknown: "fail" fails an unknown-sovereignty flow on its own — symmetric with
    # residency on_unknown, and no longer requires "sovereignty" in fail_on as a second gate.
    pol = {"classifications": {"customer-pii": ["hk", "CN-GBA", "sg", "us", "gb", "eu", "uk"]},
           "sovereignty": {"on_unknown": "fail", "classifications": {"customer-pii": ["eu"]}}}
    f = evaluate([_det("litellm", "unknown", "litellm")], pol, "customer-pii", kb)
    assert "sovereignty_unknown" in f[0].reasons and f[0].severity == "fail"


def test_sovereignty_policy_absent():
    # No sovereignty block -> no sovereignty reason, exit behaviour unchanged (regression guard)
    pol = {"classifications": {"customer-pii": ["hk"]}}
    f = evaluate([_det("openai", "us")], pol, "customer-pii", kb)
    assert f[0].severity == "fail"
    assert "sovereignty" not in f[0].reasons and "sovereignty_unknown" not in f[0].reasons


def test_sovereignty_evaluation():
    allow = ["eu", "uk", "local"]
    # us-sovereignty flow -> sovereignty reason (mismatch)
    f = evaluate([_det("openai", "us")], _sov_pol(allow), "customer-pii", kb)
    assert "sovereignty" in f[0].reasons
    # eu-sovereignty flow -> passes sovereignty check
    f = evaluate([_det("mistral", "eu", "mistralai")], _sov_pol(allow), "customer-pii", kb)
    assert "sovereignty" not in f[0].reasons and f[0].severity == "ok"
    # local-sovereignty flow -> exempt regardless of allow-list
    f = evaluate([Detection("ollama", "sdk_import", "ollama", "f.py", 1, "local")],
                 _sov_pol(allow), "customer-pii", kb)
    assert "sovereignty" not in f[0].reasons
    # unknown-sovereignty flow -> warns under on_unknown: warn
    f = evaluate([_det("litellm", "unknown", "litellm")], _sov_pol(allow, **{"on_unknown": "warn"}),
                 "customer-pii", kb)
    assert "sovereignty_unknown" in f[0].reasons and f[0].severity == "warn"


def test_sovereignty_fail_on():
    allow = ["eu", "uk", "local"]
    # With fail_on including sovereignty -> a mismatch fails
    pol_fail = _sov_pol(allow, fail_on=["residency", "denied_provider", "sovereignty"])
    f = evaluate([_det("openai", "us")], pol_fail, "customer-pii", kb)
    assert f[0].severity == "fail"
    # Without sovereignty in fail_on -> the same mismatch only warns
    pol_warn = _sov_pol(allow, fail_on=["residency", "denied_provider"])
    f = evaluate([_det("openai", "us")], pol_warn, "customer-pii", kb)
    assert f[0].severity == "warn"


def test_sovereignty_waiver():
    allow = ["eu", "uk", "local"]
    pol = _sov_pol(allow, fail_on=["residency", "denied_provider", "sovereignty"])
    d = Detection("openai", "sdk_import", "openai", "f.py", 1, "us",
                  waiver="CLOUD Act review done", sovereignty="us")
    f = evaluate([d], pol, "customer-pii", kb)
    assert f[0].severity == "waived"  # justified waiver downgrades the sovereignty failure
    # A provider deny-list entry is NOT waived
    pol_deny = _sov_pol(allow, fail_on=["residency", "denied_provider", "sovereignty"],
                        providers={"deny": ["openai"]})
    f = evaluate([d], pol_deny, "customer-pii", kb)
    assert f[0].severity == "fail"


def test_sovereignty_reporting():
    import json as _json
    from borderlint.report import as_json, text, mermaid
    allow = ["eu", "uk", "local"]
    pol = _sov_pol(allow, fail_on=["sovereignty"])
    f = evaluate([_det("openai", "us")], pol, "customer-pii", kb)
    # Text report: sovereignty column present
    txt = text(f, kb, pol)
    assert "sovereignty:" in txt.lower() and "United States" in txt
    # JSON report: sovereignty field per finding
    doc = _json.loads(as_json(f, kb, pol))
    assert doc["findings"][0]["sovereignty"] == "us"
    # Mermaid: node label includes the sovereignty bloc
    mm = mermaid(f, kb, pol)
    assert "(United States)" in mm


def test_sovereignty_invalid_token():
    # A user-supplied sovereignty map with an unrecognised bloc is rejected
    try:
        load_kb(_kb_file({"sovereignty": {"openai": "overseas"}}))
        assert False, "expected ValueError"
    except ValueError:
        pass
    # And an invalid bloc in a policy sovereignty block is rejected at load time
    import json, os, tempfile
    from borderlint.policy import load_policy
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"classifications": {"customer-pii": ["hk"]},
                   "sovereignty": {"classifications": {"customer-pii": ["mars"]}}}, fh)
    try:
        load_policy(p)
        assert False, "expected ValueError"
    except ValueError:
        pass


# --- Provenance dimension ----------------------------------------------------

def _mprov_pol(allow, **kw):
    """A policy with a provenance allow-list for customer-pii."""
    return {"classifications": {"customer-pii": ["hk", "CN-GBA", "sg", "us", "gb", "eu", "uk"]},
            "provenance": {"classifications": {"customer-pii": allow}}, **kw}


def test_provenance_resolution():
    # Tier 1 — one per ID form: managed-platform, bare API name, aggregator-qualified, hub repo
    assert kb.match_model("anthropic.claude-sonnet-4-6")[1] == "us"
    assert kb.match_model("deepseek.r1-v1:0")[1] == "cn"
    assert kb.match_model("claude-sonnet-4-6")[1] == "us"
    assert kb.match_model("qwen2.5-72b-instruct")[1] == "cn"
    assert kb.match_model("mixtral-8x22b")[1] == "eu"
    assert kb.match_model("deepseek/deepseek-r1")[1] == "cn"
    assert kb.match_model("Qwen/Qwen2.5-72B-Instruct")[1] == "cn"  # case-insensitive hub id
    assert kb.match_model("stabilityai/stable-diffusion-3.5")[1] == "uk"
    # Anchoring: prose and non-model strings never match
    assert kb.match_model("gpt-4 is great for this") is None
    assert kb.match_model("unrelated-string") is None
    # Tier 2 — first-party default vs multi-model host
    assert kb.default_provenance("openai") == "us"
    assert kb.default_provenance("deepseek") == "cn"
    assert kb.default_provenance("aws_bedrock") == "unknown"
    assert kb.default_provenance("litellm") == "unknown"
    # Longest prefix wins: a longer user pattern overrides the bundled shorter one
    k = load_kb(_kb_file({"provenance": {"qwen-inhouse-": "eu"}}))
    assert k.match_model("qwen-inhouse-7b")[1] == "eu"   # longer user prefix
    assert k.match_model("qwen2.5-72b")[1] == "cn"       # bundled prefix still applies
    # User precedence beats bundled length: a shorter user prefix wins over a longer bundled one
    k2 = load_kb(_kb_file({"provenance": {"deepseek": "eu"}}))
    assert k2.match_model("deepseek-r1")[1] == "eu"      # user prefix beats bundled "deepseek-"


def test_provenance_exact_patterns():
    k = KB([])
    k.set_provenance_patterns(
        {"stt-translate$": ("us", "Bundled")},
        {"stt-translate$": ("eu", None)},
    )
    assert k.match_model("stt-translate") == ("stt-translate", "eu", None)
    assert k.match_model("stt-translate@latest") == ("stt-translate@latest", "eu", None)
    assert k.match_model("stt-translate-v2") is None
    assert k.match_model("stt-translate$") is None

    k.set_provenance_patterns({
        "stt-": ("us", "Short prefix"),
        "stt-translate-": ("eu", "Long prefix"),
    })
    assert k.match_model("stt-translate-v2") == (
        "stt-translate-v2", "eu", "Long prefix")


def test_provenance_binding():
    # Same-file binding: provider flow carries the model reference's provenance + identifier
    ds = _scan_file('import openai\nm = "gpt-4o"\n')
    assert len(ds) == 1 and ds[0].kind == "sdk_import"
    assert ds[0].provenance == "us" and ds[0].model == "gpt-4o"
    # The headline divergence: Bedrock ap-east-1 serving DeepSeek -> hk / us / cn
    ds = _scan_file('u = "https://bedrock-runtime.ap-east-1.amazonaws.com/m"\nm = "deepseek.r1-v1:0"\n')
    d = [x for x in ds if x.kind != "model_reference"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("hk", "us", "cn")
    # Self-hosted weights: local flow + qwen model -> local / local / cn
    ds = _scan_file('base_url: "http://localhost:11434"\nmodel: "qwen2.5"\n', suffix=".yaml")
    d = [x for x in ds if x.kind == "config_endpoint"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("local", "local", "cn")
    # Standalone: a model reference with no provider in the file stands alone
    ds = _scan_file('MODEL = "deepseek/deepseek-r1"\n')
    assert len(ds) == 1 and ds[0].kind == "model_reference"
    assert ds[0].provider_id == "model_reference" and ds[0].provenance == "cn"
    assert ds[0].jurisdiction == "unknown" and ds[0].model == "deepseek/deepseek-r1"
    # Ambiguous blocs: providers stay unbound (tier-2), refs fall back to standalone rows
    ds = _scan_file('import openai\na = "gpt-4o"\nb = "deepseek-r1"\n')
    prov_det = [x for x in ds if x.kind == "sdk_import"][0]
    assert prov_det.model is None and prov_det.provenance == "us"  # tier-2 first-party default
    assert len([x for x in ds if x.kind == "model_reference"]) == 2
    # No false positive on prose
    assert _scan_file('note = "gpt-4 is great for this"\n') == []


def test_provenance_policy_absent():
    # No provenance block -> no provenance reason, exit behaviour unchanged (regression guard)
    pol = {"classifications": {"customer-pii": ["hk"]}}
    f = evaluate([_det("openai", "us")], pol, "customer-pii", kb)
    assert "provenance" not in f[0].reasons and "provenance_unknown" not in f[0].reasons
    # A standalone model reference is a weights signal, not a flow: no residency reasons either
    d = Detection("model_reference", "model_reference", "deepseek-r1", "f.py", 1, "unknown",
                  provenance="cn", model="deepseek-r1")
    f = evaluate([d], pol, "customer-pii", kb)
    assert f[0].severity == "ok" and f[0].reasons == []


def test_provenance_evaluation():
    allow = ["us", "eu"]
    mk = lambda prov: Detection("openai", "sdk_import", "openai", "f.py", 1, "us",
                                sovereignty="us", provenance=prov)
    # cn-provenance flow -> provenance reason (mismatch)
    f = evaluate([mk("cn")], _mprov_pol(allow), "customer-pii", kb)
    assert "provenance" in f[0].reasons
    # eu-provenance flow -> passes
    f = evaluate([mk("eu")], _mprov_pol(allow), "customer-pii", kb)
    assert "provenance" not in f[0].reasons and f[0].severity == "ok"
    # unknown-provenance flow -> warns under on_unknown: warn (default)
    f = evaluate([mk("unknown")], _mprov_pol(allow), "customer-pii", kb)
    assert "provenance_unknown" in f[0].reasons and f[0].severity == "warn"
    # A standalone model reference IS provenance-evaluated
    d = Detection("model_reference", "model_reference", "deepseek-r1", "f.py", 1, "unknown",
                  provenance="cn", model="deepseek-r1")
    f = evaluate([d], _mprov_pol(allow), "customer-pii", kb)
    assert "provenance" in f[0].reasons and "unknown" not in f[0].reasons


def test_provenance_fail_on():
    allow = ["us", "eu"]
    d = Detection("openai", "sdk_import", "openai", "f.py", 1, "us", sovereignty="us", provenance="cn")
    # With fail_on including provenance -> a mismatch fails
    f = evaluate([d], _mprov_pol(allow, fail_on=["residency", "denied_provider", "provenance"]),
                 "customer-pii", kb)
    assert f[0].severity == "fail"
    # Without provenance in fail_on -> the same mismatch only warns
    f = evaluate([d], _mprov_pol(allow, fail_on=["residency", "denied_provider"]), "customer-pii", kb)
    assert f[0].severity == "warn"
    # Symmetric unknown gate: on_unknown fail gates on its own, no second fail_on gate needed
    du = Detection("litellm", "sdk_import", "litellm", "f.py", 1, "unknown", provenance="unknown")
    pol = {"classifications": {"customer-pii": ["hk", "CN-GBA", "sg", "us", "gb", "eu", "uk"]},
           "provenance": {"on_unknown": "fail", "classifications": {"customer-pii": allow}}}
    f = evaluate([du], pol, "customer-pii", kb)
    assert "provenance_unknown" in f[0].reasons and f[0].severity == "fail"


def test_provenance_waiver():
    allow = ["us", "eu"]
    pol = _mprov_pol(allow, fail_on=["residency", "denied_provider", "provenance"])
    d = Detection("openai", "sdk_import", "openai", "f.py", 1, "us",
                  waiver="weights origin reviewed", sovereignty="us", provenance="cn")
    f = evaluate([d], pol, "customer-pii", kb)
    assert f[0].severity == "waived"  # justified waiver downgrades the provenance failure
    # A provider deny-list entry is NOT waived
    pol_deny = _mprov_pol(allow, fail_on=["residency", "denied_provider", "provenance"],
                          providers={"deny": ["openai"]})
    f = evaluate([d], pol_deny, "customer-pii", kb)
    assert f[0].severity == "fail"


def test_provenance_reporting():
    import json as _json
    from borderlint.report import as_json, text, mermaid, sarif, sbom
    allow = ["us", "eu"]
    pol = _mprov_pol(allow, fail_on=["provenance"])
    d = Detection("aws_bedrock", "endpoint_reference", "bedrock-runtime.ap-east-1.amazonaws.com",
                  "f.py", 1, "hk", sovereignty="us", provenance="cn", model="deepseek.r1-v1:0")
    f = evaluate([d], pol, "customer-pii", kb)
    # Text: weights segment + model on the site line
    txt = text(f, kb, pol)
    assert "weights:" in txt and "Mainland China" in txt and "[model: deepseek.r1-v1:0]" in txt
    # JSON: provenance + model fields
    doc = _json.loads(as_json(f, kb, pol))
    assert doc["findings"][0]["provenance"] == "cn" and doc["findings"][0]["model"] == "deepseek.r1-v1:0"
    # Mermaid: provenance appended only when it diverges from sovereignty
    assert "(United States, weights Mainland China)" in mermaid(f, kb, pol)
    same = evaluate([Detection("openai", "sdk_import", "openai", "f.py", 1, "us",
                               sovereignty="us", provenance="us")], pol, "customer-pii", kb)
    assert "weights" not in mermaid(same, kb, pol)
    # SARIF: provenance in the message
    assert "weights Mainland China" in sarif(f, kb, pol)
    # SBOM: provenances aggregated per component
    bom = _json.loads(sbom(f, kb, pol))
    assert bom["components"][0]["provenances"] == ["cn"]


def test_provenance_invalid_token():
    # A user-supplied provenance map with an unrecognised bloc is rejected
    try:
        load_kb(_kb_file({"provenance": {"gpt-": "overseas"}}))
        assert False, "expected ValueError"
    except ValueError:
        pass
    # `local` is not a provenance bloc (weights always have a developer)
    import json, os, tempfile
    from borderlint.policy import load_policy
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"classifications": {"customer-pii": ["hk"]},
                   "provenance": {"classifications": {"customer-pii": ["local"]}}}, fh)
    try:
        load_policy(p)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_provenance_local_models():
    # Redistributor-qualified (GGUF/MLX hubs): org stripped, family name carries provenance
    assert kb.match_model("mlx-community/Qwen2.5-7B-Instruct-4bit")[1] == "cn"
    assert kb.match_model("TheBloke/Llama-2-7B-GGUF")[1] == "us"
    assert kb.match_model("bartowski/Meta-Llama-3.1-8B-Instruct-GGUF")[1] == "us"
    assert kb.match_model("unsloth/DeepSeek-R1-GGUF")[1] == "cn"
    # GGUF file paths match by basename
    assert kb.match_model("models/qwen2.5-7b-instruct-q4_k_m.gguf")[1] == "cn"
    assert kb.match_model("/opt/llm/Meta-Llama-3.1-8B-Q5_K_S.gguf")[1] == "us"
    # Ollama-style bare tags
    assert kb.match_model("llama3.2")[1] == "us"
    assert kb.match_model("phi4")[1] == "us"
    assert kb.match_model("gemma2:9b")[1] == "us"
    assert kb.match_model("qwq:32b")[1] == "cn"
    assert kb.match_model("mistral:7b")[1] == "eu"
    # Tool names that resemble a family prefix are not models
    assert kb.match_model("llama_index") is None
    assert kb.match_model("llama-cpp-python") is None
    assert kb.match_model("llamafile") is None
    # Formerly out-of-vocabulary families resolve since bloc-vocabulary-completion
    assert kb.match_model("falcon-180b")[1] == "ae"
    # e2e: ollama + a bound tag -> residency local, sovereignty local, provenance us
    ds = _scan_file('import ollama\nm = "llama3.2"\n')
    d = [x for x in ds if x.kind == "sdk_import"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("local", "local", "us")
    assert d.model == "llama3.2"


def test_provenance_namespace_resolution():
    # Curated local-runtime launcher namespaces resolve by the model name they wrap
    assert kb.match_model("ollama/deepseek-r1")[1] == "cn"
    assert kb.match_model("vllm/deepseek-r1")[1] == "cn"
    assert kb.match_model("lmstudio/qwen2.5-7b-instruct")[1] == "cn"
    # Host-like leading segments (registry / mirror) are recognised structurally, not curated
    assert kb.match_model("mirror.internal/deepseek-r1")[1] == "cn"
    assert kb.match_model("ghcr.io/acme/deepseek-r1-distill")[1] == "cn"
    # A redistributor sitting under a host still reaches its family (host, then org, stripped)
    assert kb.match_model("huggingface.co/TheBloke/deepseek-coder-33B-AWQ")[1] == "cn"
    # Once a host segment is dropped the literal is an image reference: try the final segment
    assert kb.match_model("docker.io/library/llama3:8b")[1] == "us"
    assert kb.match_model("registry.ollama.ai/library/qwen2.5")[1] == "cn"
    # The developer org survives every stripping path
    assert kb.match_model("ollama/deepseek-r1")[2] == "DeepSeek"
    assert kb.match_model("docker.io/library/llama3:8b")[2] == "Meta"
    # A leading segment that is neither host-like nor a curated launcher is NOT disregarded —
    # these are the false-positive guards that keep anchored matching honest
    assert kb.match_model("src/deepseek/client.py") is None
    assert kb.match_model("myorg/mystery-model") is None
    assert kb.match_model("solarwinds-agent") is None
    assert kb.match_model("dir/qwen2.5.zip") is None  # unlisted extension: no basename treatment
    assert kb.match_model("ollama/llama-cpp-python") is None  # stoplist applies to candidates too
    # The evidence kept on the finding is always the original literal, not a stripped form
    d = [x for x in _scan_file('import openai\nm = "ollama/deepseek-r1"\n') if x.model][0]
    assert d.model == "ollama/deepseek-r1" and d.provenance == "cn"


def test_provenance_final_segment_boundary():
    # Boundary of the final-segment fallback (design R1), pinned in both directions.
    # Near misses: a host was dropped, but what remains is not a model family.
    for near_miss in ("docker.io/library/sonarqube", "registry.corp/ml/internal-router",
                      "gcr.io/my-project/deploy-tool", "quay.io/prometheus/node-exporter",
                      "registry.internal/build-kit", "ghcr.io/acme/secrets-scanner"):
        assert kb.match_model(near_miss) is None, near_miss
    # Accepted over-attribution: an internal name whose final segment starts with a family prefix does
    # acquire that provenance. Asserted so the trade-off cannot drift silently with the next refactor.
    assert kb.match_model("registry.corp/ml/mistral-serving")[1:] == ("eu", "Mistral AI")
    assert kb.match_model("docker.io/library/whisper-transcribe")[1:] == ("us", "OpenAI")
    assert kb.match_model("internal.registry/ml/falcon-sandbox")[1:] == ("ae", "TII")


def test_provenance_region_prefix_under_registry_host():
    # Composition with the wave-5 drift change: `in.` is a passthrough region prefix, and a registry
    # host above it must not stop the walk from reaching the family. This only works because
    # passthrough stripping is re-applied at every candidate step, not once up front.
    assert kb.match_model("mirror.internal/in.moonshotai.kimi-k3")[1:] == ("cn", "Moonshot AI")
    assert kb.match_model("registry.corp/in.deepseek-r1")[1:] == ("cn", "DeepSeek")
    # ...and the two rules composed must not invent provenance for a non-family remainder
    assert kb.match_model("mirror.internal/in.something-else") is None
    # wave-5 guarantees hold under the final-segment fallback too
    assert kb.match_model("in.inhouse-7b") is None
    assert kb.match_model("whispering-pines") is None
    assert kb.match_model("azure/whisper")[1:] == ("us", "OpenAI")


def test_provenance_scheme_prefixed_url_not_resolved():
    # Documented limit (design R2): a URL keeps its scheme segment, which is not host-like, so the walk
    # never starts. The scheme-less host form — what the README documents — does resolve.
    assert kb.match_model("https://huggingface.co/TheBloke/deepseek-coder-33B-AWQ") is None
    assert kb.match_model("http://mirror.internal/deepseek-r1") is None
    assert kb.match_model("huggingface.co/TheBloke/deepseek-coder-33B-AWQ")[1] == "cn"


def test_provenance_namespace_denied():
    # Registry / mirror / runtime namespaces must not dodge a deny_models family ban
    import json as _json, os, tempfile
    from borderlint.policy import load_policy
    k = load_kb()
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        _json.dump({"classifications": {"customer-pii": ["hk", "us", "cn"]},
                    "provenance": {"classifications": {"customer-pii": ["us", "eu", "uk"]},
                                   "deny_models": ["deepseek"]}}, fh)
    pol = load_policy(p)
    for dodge in ("ollama/deepseek-r1", "vllm/deepseek-r1", "mirror.internal/deepseek-r1",
                  "huggingface.co/TheBloke/deepseek-coder-33B-AWQ",
                  "docker.io/library/deepseek-r1:latest"):
        ds = _scan_file(f'import openai\nm = "{dodge}"\n')
        fs = evaluate(ds, pol, "customer-pii", k)
        assert any("model_denied" in f.reasons for f in fs), dodge
        # provenance resolves to the developer's bloc, not the serving provider's
        bound = [f for f in fs if getattr(f.detection, "model", None) == dodge]
        assert bound and bound[0].detection.provenance == "cn", dodge
        assert any(f.severity == "fail" for f in fs), dodge


def test_provenance_deny_overreach_is_fail_closed_and_scopable():
    # design R1: an internal tool image under a denied family is denied too (fail-closed, evidence kept),
    # and the operator scopes it by narrowing the deny entry rather than by weakening the matcher.
    import json as _json, os, tempfile
    from borderlint.policy import load_policy
    k = load_kb()
    d = tempfile.mkdtemp()

    def pol(denies):
        p = os.path.join(d, f"pol-{len(denies)}.json")
        with open(p, "w", encoding="utf-8") as fh:
            _json.dump({"classifications": {"customer-pii": ["hk", "us", "cn"]},
                        "provenance": {"classifications": {"customer-pii": ["us", "eu", "uk"]},
                                       "deny_models": denies}}, fh)
        return load_policy(p)

    src = 'import openai\nm = "ghcr.io/acme/deepseek-config-migrator"\n'
    fs = evaluate(_scan_file(src), pol(["deepseek"]), "customer-pii", k)
    denied = [f for f in fs if "model_denied" in f.reasons]
    assert denied and denied[0].detection.model == "ghcr.io/acme/deepseek-config-migrator"
    # A narrower entry exempts the tool without exempting the family itself
    assert not any("model_denied" in f.reasons
                   for f in evaluate(_scan_file(src), pol(["deepseek-r1"]), "customer-pii", k))
    assert any("model_denied" in f.reasons for f in evaluate(
        _scan_file('import openai\nm = "deepseek-r1"\n'), pol(["deepseek-r1"]), "customer-pii", k))


def test_bloc_vocabulary_completion():
    k = load_kb()
    # resolution per new bloc; org-anchored and pinned-stem forms
    assert k.match_model("tiiuae/falcon-180B")[1] == "ae"
    assert k.match_model("falcon-40b-instruct")[1] == "ae"
    assert k.match_model("exaone-3.5-7.8b-instruct")[1] == "kr"
    assert k.match_model("upstage/SOLAR-10.7B-v1.0")[1] == "kr"
    assert k.match_model("aisingapore/gemma-sea-lion-v4-27b-it")[1] == "sg"
    assert k.match_model("pfnet/plamo-2-8b")[1] == "jp"
    assert k.match_model("sakana/tinyswallow-1.5b")[1] == "jp"
    # anchoring holds: collision-prone stems stay pinned, bare words don't match
    assert k.match_model("solarwinds-agent") is None
    assert k.match_model("falcon") is None
    # user KB accepts the new tokens
    k2 = load_kb(_kb_file({"provenance": {"acme-model": "sg"}}))
    assert k2.match_model("acme-model-v1")[1] == "sg"
    # policy blocks accept the new tokens for both dimensions
    import json, os, tempfile
    from borderlint.policy import load_policy
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"classifications": {"customer-pii": ["hk"]},
                   "sovereignty": {"classifications": {"customer-pii": ["jp", "au"]}},
                   "provenance": {"classifications": {"customer-pii": ["kr", "ae"]}}}, fh)
    pol = load_policy(p)
    # a flow with sovereignty jp passes the check (not just load-time acceptance)
    from borderlint.detect import Detection
    from borderlint.policy import evaluate
    d = Detection("openai", "sdk_import", "import openai", "a.py", 1,
                  jurisdiction="hk", sovereignty="jp")
    f = evaluate([d], pol, "customer-pii", k)[0]
    assert "sovereignty" not in f.reasons
    # user-KB sovereignty override accepts a new token
    k3 = load_kb(_kb_file({"sovereignty": {"openai": "jp"}}))
    assert k3.sovereignty_map["openai"] == "jp"
    # invalid tokens still reject
    try:
        load_kb(_kb_file({"provenance": {"gpt-": "nz"}}))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bloc_vocabulary_sources_and_display():
    import json
    from borderlint.kb import _SOVEREIGNTY_BLOCS
    from borderlint.report import SOVEREIGNTY
    with open("borderlint/data/sovereignty.json", encoding="utf-8") as fh:
        sources = json.load(fh)["sources"]
    for bloc in _SOVEREIGNTY_BLOCS:
        assert bloc in sources, f"no source note for {bloc}"
        assert bloc in SOVEREIGNTY, f"no display name for {bloc}"
    # bundled patterns are trusted at load time: guard that every bloc is in-vocabulary
    from borderlint.kb import _PROVENANCE_BLOCS
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        for pat, entry in json.load(fh)["patterns"].items():
            assert entry["bloc"] in _PROVENANCE_BLOCS, f"{pat}: {entry['bloc']}"
    # covered families leave the drift report
    kd = _drift()
    assert kd.model_coverage_gap(
        [("tiiuae/falcon-180B", "x"), ("bedrock/exaone-3.5", "x"), ("made-up-model-7x", "x")],
        load_kb()) == ["made-up-model-7x"]


def test_kb_curation_2026_07():
    k = load_kb()
    # Bedrock cross-region inference profiles strip their region prefix
    assert k.match_model("us.anthropic.claude-3-5-haiku-20241022-v1:0")[1] == "us"
    assert k.match_model("eu.amazon.nova-2-lite-v1:0")[1] == "us"
    assert k.match_model("apac.anthropic.claude-haiku-4-5-20251001-v1:0")[1] == "us"
    # curated families from freshness issue #39
    assert k.match_model("o1-2024-12-17")[1] == "us"
    assert k.match_model("databricks/databricks-bge-large-en")[1] == "us"
    assert k.match_model("flux-pro")[1] == "eu"
    assert k.match_model("rerank-english-v2.0")[1] == "ca"
    assert k.match_model("sd3")[1] == "uk"
    assert k.match_model("kat-coder")[1] == "cn"
    assert k.match_model("ft:babbage-002")[1] == "us"
    # anchoring still holds: lookalike tool/infra names do not match
    assert k.match_model("sonar-scanner") is None
    assert k.match_model("nova-compute") is None
    assert k.match_model("flux-system") is None
    # issue #39 close-out batch (2026-07-05): new-bloc and vendor-prefixed families
    assert k.match_model("jais-30b-chat")[1] == "ae"
    assert k.match_model("GigaChat-2-Lite")[1] == "ru"
    assert k.match_model("j2-light")[1] == "il"
    assert k.match_model("us.twelvelabs.marengo-embed-2-7-v1:0")[1] == "us"
    assert k.match_model("anthropic-claude-3-opus")[1] == "us"
    # new providers resolve: SageMaker region from host, Snowflake host, Lemonade local
    assert k.match_endpoint("runtime.sagemaker.ap-east-1.amazonaws.com")[2] == "hk"
    assert k.match_endpoint("myacct.snowflakecomputing.com")[2] == "unknown"


def test_versioned_model_identifiers():
    k = load_kb()
    # digit-led @-version pins resolve by their base identifier
    m = k.match_model("claude-3-5-haiku@20241022")
    assert m[:2] == ("claude-3-5-haiku@20241022", "us")   # evidence keeps the suffix
    assert k.match_model("anthropic.claude-haiku-4-5@20251001")[1] == "us"
    assert k.match_model("mistral-large@2407")[1] == "eu"
    assert k.match_model("mistral-large@2411-001")[1] == "eu"  # hyphenated version token
    assert k.match_model("jamba-1.5-large@001")[1] == "il"
    assert k.match_model("codestral@2405")[1] == "eu"
    # the version never changes the bloc
    assert k.match_model("mistral-large")[1] == k.match_model("mistral-large@2407")[1]
    # meta-version pins resolve; other letter-led @ segments stay invisible
    assert k.match_model("codestral@latest")[1] == "eu"
    assert k.match_model("mistral-large@latest")[1] == "eu"
    assert k.match_model("claude-fable-5@default")[1] == "us"
    assert k.match_model("gemini-team@google.com") is None
    assert k.match_model("model@stable") is None
    assert k.match_model("a@b@1") is None
    # drift inherits the fix through the same matcher
    kd = _drift()
    assert kd.model_coverage_gap([("vertex_ai/claude-3-5-haiku@20241022", "vertex_ai")], k) == []


def test_drift_aug17_resolutions():
    """Aug-17 drift items: FW-* (Fireworks on Azure Foundry), Orpheus (Canopy Labs), Nimbleway."""
    assert kb.match_model("FW-DeepSeek-V3.2")[1:] == ("cn", "DeepSeek")
    assert kb.match_model("FW-GLM-5.2-Fast")[1] == "cn"
    assert kb.match_model("FW-Kimi-K3")[1] == "cn"
    assert kb.match_model("FW-MiniMax-M3")[1] == "cn"
    assert kb.match_model("FW-Nemotron-3-Ultra-NVFP4")[1:] == ("us", "NVIDIA")
    assert kb.match_model("FW-Inkling")[1:] == ("us", "Fireworks AI")
    assert kb.match_model("orpheus-v1-english")[1:] == ("us", "Canopy Labs")
    m = kb.match_endpoint("sdk.nimbleway.com")
    assert m[0] == "nimble" and m[2] == "il"
    assert kb.default_sovereignty("nimble") == "il"
    # Aug-21 follow-on drift: OpenAI daybreak/chat-latest, Cognition SWE, Bedrock AgentCore
    assert kb.match_model("daybreak-blue-latest")[1:] == ("us", "OpenAI")
    assert kb.match_model("chat-latest")[2] == "OpenAI"
    assert kb.match_model("swe-1.7")[1:] == ("us", "Cognition AI")
    assert kb.match_endpoint("api.cognition.ai")[0] == "cognition"
    m = kb.match_endpoint("bedrock-agentcore-runtime.ap-east-1.amazonaws.com")
    assert m[0] == "aws_bedrock" and m[2] == "hk"  # AgentCore host resolves with the aws region scheme


def test_ch_bloc_apertus():
    k = load_kb()
    assert k.match_model("swiss-ai/Apertus-70B-Instruct")[1] == "ch"
    assert k.match_model("apertus-70b-instruct")[1] == "ch"
    # ch accepted in a user KB and policy blocks; rejection error names it
    k2 = load_kb(_kb_file({"provenance": {"acme-alpine": "ch"}}))
    assert k2.match_model("acme-alpine-1")[1] == "ch"
    try:
        load_kb(_kb_file({"provenance": {"x-": "zz"}}))
        assert False, "expected ValueError"
    except ValueError as e:
        assert "ch" in str(e)  # the error's vocabulary list includes the new bloc
    import json, os, tempfile
    from borderlint.policy import load_policy
    p = os.path.join(tempfile.mkdtemp(), "pol.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"classifications": {"customer-pii": ["hk"]},
                   "sovereignty": {"classifications": {"customer-pii": ["ch"]}},
                   "provenance": {"classifications": {"customer-pii": ["ch"]}}}, fh)
    load_policy(p)  # must not raise


def test_provenance_model_deny():
    import json as _json, os, tempfile
    from dataclasses import replace
    from borderlint.policy import load_policy
    from borderlint.report import as_json, text
    k = load_kb()

    def pol(**prov):
        p = os.path.join(tempfile.mkdtemp(), "pol.json")
        with open(p, "w", encoding="utf-8") as fh:
            _json.dump({"classifications": {"customer-pii": ["hk", "us", "cn"]},
                        "provenance": {"classifications": {"customer-pii": ["us", "cn"]},
                                       **prov}}, fh)
        return load_policy(p)

    deny = pol(deny_models=["deepseek"])
    d = Detection("aws_bedrock", "endpoint_reference", "bedrock-runtime.us-east-1.amazonaws.com",
                  "a.py", 1, "us", sovereignty="us", provenance="cn", model="deepseek.r1-v1:0")
    f = evaluate([d], deny, "customer-pii", k)[0]
    assert "model_denied" in f.reasons and f.severity == "fail"  # allowed bloc, denied family
    # redistributor path and version pin do not dodge the deny
    for dodge in ("TheBloke/deepseek-llm-7B-GGUF", "deepseek-v3@2412"):
        f = evaluate([replace(d, model=dodge)], deny, "customer-pii", k)[0]
        assert "model_denied" in f.reasons, dodge
    # standalone model reference is denied too
    sa = Detection("model_reference", "model_reference", "deepseek-r1", "b.py", 2, "unknown",
                   provenance="cn", model="deepseek-r1")
    f = evaluate([sa], deny, "customer-pii", k)[0]
    assert "model_denied" in f.reasons and f.severity == "fail"
    # no bound model -> no deny (the bloc allow-list still governs)
    bare = Detection("openai", "sdk_import", "import openai", "c.py", 1, "us",
                     sovereignty="us", provenance="us")
    assert "model_denied" not in evaluate([bare], deny, "customer-pii", k)[0].reasons
    # a waiver cannot override the deny
    f = evaluate([replace(d, waiver="approved")], deny, "customer-pii", k)[0]
    assert f.severity == "fail"
    # lifting is an explicit fail_on edit, mirroring denied_provider
    lifted = dict(deny, fail_on=["residency", "denied_provider"])
    assert evaluate([d], lifted, "customer-pii", k)[0].severity == "warn"
    # load-time rejection of short entries
    try:
        pol(deny_models=["ds"])
        assert False, "expected ValueError"
    except ValueError as e:
        assert "ds" in str(e)
    # org threading: bundled patterns carry the developer org; user patterns do not
    assert k.match_model("exaone-3.5-7.8b")[2] == "LG AI Research"
    k2 = load_kb(_kb_file({"provenance": {"acme-x": "eu"}}))
    assert k2.match_model("acme-x-1")[2] is None
    # reporting: JSON model_org, text names the org, reason description exists
    fs = evaluate([replace(d, model_org="DeepSeek")], deny, "customer-pii", k)
    j = _json.loads(as_json(fs, k))
    assert j["findings"][0]["model_org"] == "DeepSeek"
    assert "deepseek.r1-v1:0 — DeepSeek" in text(fs, k)
    assert "deny list" in text(fs, k)
    # no org -> renders as before, no empty annotation
    fs2 = evaluate([d], deny, "customer-pii", k)
    assert "[model: deepseek.r1-v1:0]" in text(fs2, k)


def test_evidence_pack(tmp_path, monkeypatch, capsys):
    import json as _json, os
    from dataclasses import replace
    from borderlint.policy import Finding
    from borderlint.report import evidence
    k = load_kb()
    d = Detection("aws_bedrock", "endpoint_reference", "bedrock-runtime.ap-east-1.amazonaws.com",
                  "src/app.py", 3, "hk", sovereignty="us", provenance="cn",
                  model="deepseek.r1-v1:0", model_org="DeepSeek")
    pol = {"home_location": "hk", "classifications": {"customer-pii": ["hk"]}}
    fs = [Finding(d, "fail", ["sovereignty"]), Finding(replace(d, waiver="ok'd"), "waived", ["sovereignty"])]
    env = {"version": "x", "kb_providers": "2026-07-05", "timestamp": "T", "path": "p",
           "commit": None, "policy_digest": "abc", "classification": "customer-pii"}
    doc = evidence(fs, k, pol, env)
    # envelope: unresolved fields say so; resolved ones render
    assert "- Git commit: unavailable" in doc and "- Policy SHA-256: abc" in doc
    # inventory row carries the axes, the model, and the org
    assert "| Hong Kong | United States | Mainland China | deepseek.r1-v1:0 (DeepSeek) | fail |" in doc
    # waiver register + summary
    assert "## Waiver register" in doc and "ok'd" in doc and "1 waived" in doc
    # hk home -> PDPO annex: citations, static fill, org blanks, data date
    assert "Regime annex — PDPO" in doc and "PCPD Guidance" in doc
    assert "data classification (as class of personal data): customer-pii" in doc
    assert "- [ ] purpose of each transfer: ________" in doc
    assert "Expectations data last reviewed" in doc
    # cn / mo / sg homes reach their annexes through regime_of
    for loc, marker in (("cn", "PIPL (Mainland China)"), ("CN-GBA", "PIPL (Mainland China)"),
                        ("mo", "Macao PDPA"), ("sg", "PDPA (Singapore)")):
        assert marker in evidence(fs, k, dict(pol, home_location=loc), env), loc
    # uncovered home location: explicit no-annex statement; home_regime-only: no annex section
    assert "No annex is available" in evidence(fs, k, dict(pol, home_location="uk"), env)
    hr = evidence(fs, k, {"home_regime": "pdpo", "classifications": {"c": ["hk"]}}, env)
    assert "Regime annex" not in hr
    # no policy: inventory framing without verdicts, no annex
    inv = evidence([Finding(d, "ok", [])], k, None, env)
    assert "| fail |" not in inv and "Regime annex" not in inv
    # CLI: artifact exit 0 despite failures; SOURCE_DATE_EPOCH determinism
    from borderlint import cli
    src = tmp_path / "app.py"; src.write_text('import openai\nu = "api.deepseek.com"\n')
    polf = tmp_path / "pol.json"
    polf.write_text(_json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1751900000")
    args = ["scan", str(tmp_path), "--policy", str(polf),
            "--classification", "customer-pii", "--format", "evidence"]
    assert cli.main(args) == 0
    one = capsys.readouterr().out
    assert cli.main(args) == 0
    two = capsys.readouterr().out
    assert one == two and "fail" in one  # byte-identical, records the failing state


def test_jvm_detection(tmp_path):
    from borderlint.detect import scan
    # Java: plain + static imports, dot-boundary negative, endpoint-literal parity
    java = tmp_path / "App.java"
    java.write_text(
        "import com.openai.client.OpenAIClient;\n"
        "import static com.anthropic.client.AnthropicClient.create;\n"
        "import com.openaiutils.Helper;\n"
        'class App { String url = "https://api.deepseek.com/v1"; }\n')
    ds = scan(str(java), kb)
    by = {d.provider_id: d for d in ds}
    assert by["openai"].kind == "sdk_import" and by["openai"].jurisdiction == "us"
    assert by["anthropic"].kind == "sdk_import"  # `import static` form
    assert by["deepseek"].kind == "endpoint_reference"  # _scan_text parity on .java
    # com.openaiutils must NOT resolve to openai (dot-boundary)
    assert {d.evidence for d in ds if d.provider_id == "openai"} == {"com.openai.client.OpenAIClient"}

    # Kotlin: bare import (no semicolon) + JVM aggregator -> unknown
    kt = tmp_path / "Bot.kt"
    kt.write_text(
        "import com.anthropic.client.AnthropicOkHttpClient\n"
        "import dev.langchain4j.model.chat.ChatLanguageModel\n")
    by2 = {d.provider_id: d for d in scan(str(kt), kb)}
    assert by2["anthropic"].jurisdiction == "us"
    assert by2["langchain4j"].jurisdiction == "unknown"
    assert kb.category("langchain4j") == "aggregator" and kb.category("spring_ai") == "aggregator"

    # OpenAI-compatible call path in Kotlin resolves unknown (api_call parity)
    kx = tmp_path / "Client.kt"
    kx.write_text('val path = "/v1/chat/completions"\n')
    assert any(d.kind == "api_call" and d.jurisdiction == "unknown" for d in scan(str(kx), kb))

    # inline waiver on a flagged Java line
    jw = tmp_path / "W.java"
    jw.write_text('String u = "https://api.deepseek.com"; // borderlint: allow reviewed DR flow\n')
    d = [x for x in scan(str(jw), kb) if x.provider_id == "deepseek"][0]
    assert d.waiver and "reviewed" in d.waiver

    # AWS SDK for Kotlin namespace (differs from the Java SDK v2) resolves to Bedrock
    br_kt = tmp_path / "Br.kt"
    br_kt.write_text("import aws.sdk.kotlin.services.bedrockruntime.BedrockRuntimeClient\n")
    assert any(d.provider_id == "aws_bedrock" for d in scan(str(br_kt), kb))

    # model reference binds provenance in a Java file
    jm = tmp_path / "M.java"
    jm.write_text('String host = "bedrock-runtime.ap-east-1.amazonaws.com";\n'
                  'String model = "anthropic.claude-3-5-haiku-20241022-v1:0";\n')
    md = [x for x in scan(str(jm), kb) if x.provider_id == "aws_bedrock"][0]
    assert md.jurisdiction == "hk" and md.provenance == "us" and md.model


def test_csharp_detection(tmp_path):
    from borderlint.detect import scan
    # using forms: plain, global, static (official Anthropic prefix also covers Anthropic.SDK),
    # alias (RHS resolves), dot-boundary negative, endpoint-literal parity
    cs = tmp_path / "App.cs"
    cs.write_text(
        "using OpenAI.Chat;\n"
        "global using Azure.AI.OpenAI;\n"
        "using static Anthropic.SDK.Constants;\n"
        "using Client = OpenAI.Chat.ChatClient;\n"
        "using OpenAIUtils.Helpers;\n"
        'class App { string url = "https://api.deepseek.com/v1"; }\n')
    ds = scan(str(cs), kb)
    by = {d.provider_id: d for d in ds}
    assert by["openai"].kind == "sdk_import" and by["openai"].jurisdiction == "us"
    assert by["azure_openai"].kind == "sdk_import"  # `global using` form
    assert by["anthropic"].kind == "sdk_import"  # `using static` on the community namespace
    assert by["deepseek"].kind == "endpoint_reference"  # _scan_text parity on .cs
    # alias RHS resolved; OpenAIUtils must NOT resolve to openai (dot-boundary)
    assert {d.evidence for d in ds if d.provider_id == "openai"} == {"OpenAI.Chat", "OpenAI.Chat.ChatClient"}

    # using declaration is not a directive; aggregators resolve unknown; Bedrock siblings each match
    d2 = tmp_path / "Svc.cs"
    d2.write_text(
        "using var client = new HttpClient();\n"
        "using Microsoft.SemanticKernel;\n"
        "using Microsoft.Extensions.AI;\n"
        "using Amazon.BedrockRuntime;\n"
        "using Amazon.Bedrock;\n")
    ds2 = scan(str(d2), kb)
    assert not any(d.evidence == "var" for d in ds2)  # `using var …` records nothing
    by2 = {d.provider_id: d for d in ds2}
    assert by2["semantic_kernel"].jurisdiction == "unknown"
    assert by2["microsoft_extensions_ai"].jurisdiction == "unknown"
    assert kb.category("semantic_kernel") == "aggregator" and kb.category("microsoft_extensions_ai") == "aggregator"
    # sibling namespaces (not parent/child in .NET): each matches via its own listed prefix
    assert {d.evidence for d in ds2 if d.provider_id == "aws_bedrock"} == {"Amazon.BedrockRuntime", "Amazon.Bedrock"}

    # inline waiver on a flagged C# line
    cw = tmp_path / "W.cs"
    cw.write_text('string u = "https://api.deepseek.com"; // borderlint: allow reviewed DR flow\n')
    d = [x for x in scan(str(cw), kb) if x.provider_id == "deepseek"][0]
    assert d.waiver and "reviewed" in d.waiver

    # OpenAI-compatible call path against a runtime host resolves custom_endpoint/unknown (.csx too)
    cx = tmp_path / "Client.csx"
    cx.write_text('var path = $"{baseUrl}/v1/chat/completions";\n')
    assert any(d.provider_id == "custom_endpoint" and d.kind == "api_call" and d.jurisdiction == "unknown"
               for d in scan(str(cx), kb))

    # model reference binds provenance in a C# file
    cm = tmp_path / "M.cs"
    cm.write_text('var host = "bedrock-runtime.ap-east-1.amazonaws.com";\n'
                  'var model = "anthropic.claude-3-5-haiku-20241022-v1:0";\n')
    md = [x for x in scan(str(cm), kb) if x.provider_id == "aws_bedrock"][0]
    assert md.jurisdiction == "hk" and md.provenance == "us" and md.model


def test_huggingface_router(tmp_path):
    from borderlint.detect import scan
    # Python import resolves the aggregator with unknown jurisdiction
    py = tmp_path / "hf.py"
    py.write_text("from huggingface_hub import InferenceClient\n")
    assert any(d.provider_id == "huggingface" and d.jurisdiction == "unknown" for d in scan(str(py), kb))
    # C# de-facto client + both endpoint tiers: router → runtime-chosen provider, classic tier → us
    cs = tmp_path / "Hf.cs"
    cs.write_text('using HuggingFace;\n'
                  'var url = "https://router.huggingface.co/v1";\n'
                  'var legacy = "https://api-inference.huggingface.co/models/x";\n')
    js = {(d.kind, d.jurisdiction) for d in scan(str(cs), kb) if d.provider_id == "huggingface"}
    assert ("sdk_import", "unknown") in js
    assert ("endpoint_reference", "unknown") in js
    assert ("endpoint_reference", "us") in js
    assert kb.category("huggingface") == "aggregator"


def test_aliyun_coverage(tmp_path):
    from borderlint.detect import scan
    # PAI-EAS: mainland → cn, Hong Kong → hk, international → sg, unmapped token → unknown
    f = tmp_path / "cfg.py"
    f.write_text('A = "https://1662339.cn-hangzhou.pai-eas.aliyuncs.com/api/predict/svc"\n'
                 'B = "https://1662339.cn-hongkong.pai-eas.aliyuncs.com/api/predict/svc"\n'
                 'C = "https://1662339.ap-southeast-1.pai-eas.aliyuncs.com/api/predict/svc"\n'
                 'D = "https://1662339.eu-north-9.pai-eas.aliyuncs.com/api/predict/svc"\n')
    pai = {d.jurisdiction for d in scan(str(f), kb) if d.provider_id == "alibaba_pai"}
    assert pai == {"cn", "hk", "sg", "unknown"}

    # official DashScope Java SDK import
    j = tmp_path / "Chat.java"
    j.write_text("import com.alibaba.dashscope.aigc.generation.Generation;\n")
    dj = [d for d in scan(str(j), kb) if d.provider_id == "alibaba_dashscope"][0]
    assert dj.kind == "sdk_import" and dj.jurisdiction == "cn"

    # ModelScope: Python import + Alibaba-hosted inference endpoint
    m = tmp_path / "ms.py"
    m.write_text("from modelscope import pipeline\n"
                 'URL = "https://api-inference.modelscope.cn/v1/chat/completions"\n')
    ms = {(d.kind, d.jurisdiction) for d in scan(str(m), kb) if d.provider_id == "modelscope"}
    assert ("sdk_import", "cn") in ms
    assert ("endpoint_reference", "cn") in ms


def test_huawei_coverage(tmp_path):
    from borderlint.detect import scan
    # MaaS hosts: token-less mainland → cn; homonym trap ap-southeast-1 → hk on Huawei but sg on
    # Aliyun; three-way me-east-1 → sa on Huawei but ae on Aliyun; unmapped token → explicit
    # unknown, never the cn provider default
    f = tmp_path / "cfg.py"
    f.write_text('A = "https://api.modelarts-maas.com/v1"\n'
                 'B = "https://api-ap-southeast-1.modelarts-maas.com/v1"\n'
                 'C = "https://1662339.ap-southeast-1.pai-eas.aliyuncs.com/api/predict/svc"\n'
                 'D = "https://api-me-east-1.modelarts-maas.com/v1"\n'
                 'E = "https://1662339.me-east-1.pai-eas.aliyuncs.com/api/predict/svc"\n'
                 'F = "https://api-eu-south-7.modelarts-maas.com/v1"\n')
    by_provider = {}
    for d in scan(str(f), kb):
        by_provider.setdefault(d.provider_id, set()).add(d.jurisdiction)
    assert by_provider["huawei_modelarts"] == {"cn", "hk", "sa", "unknown"}
    assert by_provider["alibaba_pai"] == {"sg", "ae"}

    # official Huawei SDK v3 imports: Python + Java resolve huawei_modelarts (cn)
    p = tmp_path / "chat.py"
    p.write_text("from huaweicloudsdkpangulargemodels.v3 import PanguLargeModelsClient\n")
    dp = [d for d in scan(str(p), kb) if d.provider_id == "huawei_modelarts"][0]
    assert dp.kind == "sdk_import" and dp.jurisdiction == "cn"
    j = tmp_path / "Chat.java"
    j.write_text("import com.huaweicloud.sdk.pangulargemodels.v3.PanguLargeModelsClient;\n"
                 "import com.huaweicloud.sdk.ecs.v2.EcsClient;\n")
    jj = [d for d in scan(str(j), kb) if d.provider_id == "huawei_modelarts"]
    assert len(jj) == 1 and jj[0].kind == "sdk_import" and jj[0].jurisdiction == "cn"


def test_foundry_and_tokenhub(tmp_path):
    from borderlint.detect import scan
    # Foundry: Python inference SDK import + project endpoint (no region) + regional serverless host
    py = tmp_path / "chat.py"
    py.write_text("from azure.ai.inference import ChatCompletionsClient\n")
    assert any(d.provider_id == "azure_foundry" and d.kind == "sdk_import" for d in scan(str(py), kb))
    cs = tmp_path / "Chat.cs"
    cs.write_text('using Azure.AI.Inference;\n'
                  'var proj = "https://myproj.services.ai.azure.com/models";\n'
                  'var mass = "https://phi-4.eastus2.models.ai.azure.com";\n')
    by = {(d.kind, d.jurisdiction) for d in scan(str(cs), kb) if d.provider_id == "azure_foundry"}
    assert ("sdk_import", "unknown") in by  # not misread as Azure.AI.OpenAI
    assert ("endpoint_reference", "unknown") in by  # project host carries no region
    assert ("endpoint_reference", "us") in by  # eastus2 resolves via the azure scheme
    # TokenHub: cn gateway; intl host has undocumented data location
    f = tmp_path / "cfg.py"
    f.write_text('INTL = "https://tokenhub-intl.tencentmaas.com/v1"\n'
                 'CN = "https://tokenhub.tencentmaas.com/v1"\n')
    th = {(d.provider_id, d.jurisdiction) for d in scan(str(f), kb)}
    assert ("tencent_tokenhub", "unknown") in th
    assert ("tencent_tokenhub", "cn") in th


def test_html_report(tmp_path, capsys):
    import json as _json
    from dataclasses import replace
    from borderlint.policy import Finding
    from borderlint.report import html as html_report
    k = load_kb()
    d = Detection("aws_bedrock", "endpoint_reference", "bedrock-runtime.ap-east-1.amazonaws.com",
                  "src/app.py", 3, "hk", sovereignty="us", provenance="cn",
                  model="deepseek.r1-v1:0", model_org="DeepSeek")
    pol = {"home_location": "hk", "classifications": {"customer-pii": ["hk"]}}
    fs = [Finding(d, "fail", ["sovereignty"]),
          Finding(replace(d, waiver="ok'd"), "waived", ["sovereignty"]),
          Finding(replace(d, jurisdiction="CN-GBA"), "fail", ["residency"])]
    env = {"version": "x", "kb_providers": "2026-07-05", "timestamp": "T", "path": "p",
           "commit": None, "policy_digest": "abc", "classification": "customer-pii"}
    doc = html_report(fs, k, pol, env)
    # header: resolved fields render, unresolved say so; policy rows present
    assert "<th>Git commit</th><td>unavailable</td>" in doc
    assert "<th>Policy SHA-256</th><td>abc</td>" in doc and "<td>customer-pii</td>" in doc
    # grouped by jurisdiction, each row carrying all three axes
    assert "<h2>Hong Kong <code>hk</code></h2>" in doc and "<h2>Mainland GBA <code>CN-GBA</code></h2>" in doc
    assert "<td>Hong Kong</td><td>United States</td><td>Mainland China</td>" in doc
    # severity chips + waiver register with escaped justification
    assert 'class="chip fail"' in doc and "<h2>Waiver register</h2>" in doc and "ok&#x27;d" in doc
    # regime tags + arrangement reference as a hyperlink (hk home, CN-GBA destination -> GBA SC)
    assert "Regimes implicated:" in doc and "PDPO" in doc
    assert '<a href="' in doc and "GBA Standard Contract" in doc
    assert "Summary: 2 fail, 0 warn, 1 waived, 0 ok" in doc
    # self-contained: nothing fetched when opened (<a href> reference links are fine)
    for marker in ("<script", "<link ", "<img ", "@import", "url("):
        assert marker not in doc, marker
    # scanned content cannot inject markup
    bad = Detection("openai", "sdk_import", "<script>alert(1)</script>", "a.py", 1, "us")
    doc2 = html_report([Finding(bad, "ok", [])], k, None, env)
    assert "<script" not in doc2 and "&lt;script&gt;" in doc2
    # inventory mode: no verdicts, no severity column, no policy header rows
    inv = html_report([Finding(d, "ok", [])], k, None, env)
    assert 'class="chip' not in inv and "<th>Severity</th>" not in inv and "Policy SHA-256" not in inv
    # CLI: html is an export -> exits 0 despite a violation
    from borderlint import cli
    src = tmp_path / "app.py"
    src.write_text("import openai\n")
    polf = tmp_path / "pol.json"
    polf.write_text(_json.dumps({"classifications": {"customer-pii": ["hk"]}}))
    assert cli.main(["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii", "-f", "html"]) == 0
    outdoc = capsys.readouterr().out
    assert "<!doctype html>" in outdoc and 'class="chip fail"' in outdoc


def test_kb_site_generator(tmp_path):
    import importlib.util
    import json as _json
    import os
    import re
    root = os.path.join(os.path.dirname(__file__), "..")
    spec = importlib.util.spec_from_file_location("kb_site", os.path.join(root, "scripts", "kb_site.py"))
    kb_site = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kb_site)
    counts = kb_site.build(str(tmp_path))
    # one page per provider + per developer org + index
    with open(os.path.join(root, "borderlint", "data", "providers.json"), encoding="utf-8") as fh:
        n_providers = len(_json.load(fh)["providers"])
    assert counts["providers"] == n_providers
    assert counts["orgs"] >= 1
    assert len(list((tmp_path / "providers").iterdir())) == counts["providers"]
    assert len(list((tmp_path / "models").iterdir())) == counts["orgs"]  # unique slugs
    assert (tmp_path / "index.html").exists()
    # unknown-jurisdiction provider is honest about region-dependence
    vertex = (tmp_path / "providers" / "vertex_ai.html").read_text()
    assert "Region-dependent" in vertex
    # multi-language SDK keys render per language (Bedrock: Java/Kotlin + .NET alongside npm)
    bedrock = (tmp_path / "providers" / "aws_bedrock.html").read_text()
    assert "software.amazon.awssdk.services.bedrockruntime</code> (Java)" in bedrock
    assert "aws.sdk.kotlin.services.bedrockruntime</code> (Java)" in bedrock
    assert "Amazon.BedrockRuntime</code> (.NET)" in bedrock
    assert "@aws-sdk/client-bedrock-runtime</code> (npm)" in bedrock
    # unique title/meta per page, install one-liner everywhere (spot-check two pages)
    a = (tmp_path / "providers" / "openai.html").read_text()
    b = (tmp_path / "providers" / "deepseek.html").read_text()
    for doc in (a, b):
        assert "pip install borderlint" in doc
    t = lambda doc: re.search(r"<title>(.*?)</title>", doc).group(1)
    m = lambda doc: re.search(r'name="description" content="(.*?)"', doc).group(1)
    assert t(a) != t(b) and m(a) != m(b) and "OpenAI" in t(a)
    # cn-destination page names its regime and links the arrangement
    assert 'href="https://' in b and "PIPL" in b
    # data-practices section: curated provider renders cited facts + disclaimer
    assert "Data practices" in a and "not legal advice" in a
    assert "Trains on customer API data by default" in a
    assert '<a href="https://developers.openai.com/api/docs/guides/your-data">source</a>' in a
    assert "(retrieved 2026-11-23)" in a
    # EU endpoint overrides render even though the EU reference has no single regime name.
    gradium = (tmp_path / "providers" / "gradium.html").read_text()
    assert "Gradium" in gradium and "eu.api.gradium.ai" in gradium
    assert "Region-dependent" in gradium and "None" not in gradium
    # uncurated provider states absence explicitly
    assert "not curated for Baseten yet" in (
        (tmp_path / "providers" / "baseten.html").read_text())
    # site tooling lives outside the shipped package
    assert not os.path.exists(os.path.join(root, "borderlint", "kb_site.py"))


def test_config_endpoint_ignores_path_values():
    # tsconfig-style baseUrl values are paths, not endpoints (TellMeWhy false positive)
    assert cfg('{"compilerOptions": {"baseUrl": "."}}', "tsconfig.json") == []
    assert cfg('base_url: ./models\n') == []
    assert cfg('base_url: https://llm-cn.acme.cn/v1\n')[0].provider_id != ""  # real hosts still detected
    assert cfg("base_url: http://localhost:8080\n")[0].jurisdiction == "local"  # loopback unaffected


def test_edge_tts_and_local_whisper():
    # edge-tts: cross-border speech flow to Microsoft; nested import is caught by the AST walk
    ds = _scan_file('def speak():\n    import edge_tts\n')
    d = [x for x in ds if x.provider_id == "edge_tts"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("unknown", "us", "us")
    # faster-whisper: local runtime, OpenAI-developed weights
    ds = _scan_file("from faster_whisper import WhisperModel\n")
    d = [x for x in ds if x.provider_id == "whisper_local"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("local", "local", "us")


def test_env_style_endpoint_keys():
    # prefixed env keys resolve packaged endpoints (TellMeWhy's .env case)
    assert cfg("TELLMEWHY_LLM_SERVER_URL=http://localhost:8080\n", ".env")[0].jurisdiction == "local"
    hits = cfg("OPENAI_BASE_URL=https://api.openai.com/v1\n", ".env")
    assert any(d.provider_id == "openai" for d in hits)
    assert cfg("llm_server_url: http://llm-cn.acme.cn/v1\n")[0].kind == "config_endpoint"
    # compose list form: scheme-bearing single-label service host -> custom endpoint, unknown
    d = cfg("services:\n  app:\n    environment:\n      - OLLAMA_BASE_URL=http://ollama:11434\n", "docker-compose.yml")
    assert d and d[0].jurisdiction == "unknown"
    # negatives: no AI-stem segment, AI substring, curated-list absences, env getters, path values
    assert cfg("DATABASE_URL=https://db.example.com\n", ".env") == []
    assert cfg("HOMEPAGE_URL=https://example.com\n", ".env") == []
    assert cfg("EMAIL_URL=https://mail.example.com\n", ".env") == []
    assert cfg("MODEL_URL=https://cdn.example.com/x.glb\n", ".env") == []
    assert cfg('LLM_SERVER_URL = os.environ.get("X_LLM_URL", "http://localhost:8080")\n', "settings.py") == []
    assert cfg('{"compilerOptions": {"baseUrl": "."}}', "tsconfig.json") == []


def test_transformers_local_runtime():
    # transformers/sentence-transformers are local runtimes; provenance binds from model refs
    ds = _scan_file('from transformers import AutoModelForCausalLM\nm = "microsoft/Florence-2-large"\n')
    d = [x for x in ds if x.provider_id == "hf_transformers_local"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("local", "local", "us")
    assert d.model == "microsoft/Florence-2-large"
    # multi-model runtime: no first-party default — unbound flows stay unknown provenance
    ds = _scan_file("from sentence_transformers import SentenceTransformer\n")
    d = [x for x in ds if x.provider_id == "hf_transformers_local"][0]
    assert (d.jurisdiction, d.sovereignty, d.provenance) == ("local", "local", "unknown")
    # memorybox families resolve
    k = load_kb()
    assert k.match_model("vikhyatk/moondream2")[1] == "us"
    assert k.match_model("moondream2")[1] == "us"
    assert k.match_model("florence-2-base")[1] == "us"
    assert k.match_model("clip-ViT-B-32")[1] == "us"


def test_model_file_basenames():
    k = load_kb()
    assert k.match_model("models/clip-vit-b-32.onnx")[1] == "us"
    assert k.match_model("weights/qwen2.5-vl-3b.safetensors")[1] == "cn"
    assert k.match_model("models/qwen2.5-7b-instruct-q4_k_m.gguf")[1] == "cn"  # unchanged
    assert k.match_model("dir/qwen2.5.zip") is None  # unlisted extension: whole-path anchoring


def test_env_directories_excluded_by_marker(tmp_path):
    import os
    from borderlint.detect import scan
    # nonstandard-named venv with a PEP 405 marker: excluded as a subtree
    venv = tmp_path / ".venv-cuda"
    (venv / "lib" / "site-packages").mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("home = /usr/bin\n")
    (venv / "lib" / "site-packages" / "hub.py").write_text("import openai\n")
    # conda env: excluded by its conda-meta dir
    conda = tmp_path / "env-gpu"
    (conda / "conda-meta").mkdir(parents=True)
    (conda / "runtime.py").write_text("import anthropic\n")
    # bare site-packages with no marker: excluded by name
    sp = tmp_path / "embedded" / "site-packages"
    sp.mkdir(parents=True)
    (sp / "vendored.py").write_text("import cohere\n")
    # application code beside them: scanned as usual
    (tmp_path / "app.py").write_text("import openai\n")
    ds = scan(tmp_path, kb)
    files = {d.file for d in ds}
    assert files == {str(tmp_path / "app.py")}


def test_claude_plugin_manifests():
    """plugin-packaging: manifests parse, required fields present, referenced paths exist."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
        marketplace = json.load(fh)
    assert marketplace["name"] == "borderlint" and marketplace["owner"]["name"]
    plugins = marketplace["plugins"]
    assert len(plugins) == 1 and plugins[0]["name"] == "borderlint"
    plugin_dir = os.path.join(root, plugins[0]["source"])
    assert os.path.isdir(plugin_dir), f"plugin source path missing: {plugins[0]['source']}"
    with open(os.path.join(plugin_dir, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
        plugin = json.load(fh)
    assert plugin["name"] == "borderlint"
    skill_path = os.path.join(plugin_dir, "skills", "borderlint-check", "SKILL.md")
    with open(skill_path, encoding="utf-8") as fh:
        skill = fh.read()
    frontmatter = skill.split("---")[1]
    assert "name: borderlint-check" in frontmatter
    desc = [l for l in frontmatter.splitlines() if l.startswith("description: ")]
    assert desc and len(desc[0]) > len("description: ")
    # body keeps the scan/surface/waiver instructions and the backstop paragraph
    assert "borderlint scan ." in skill and "# borderlint: allow" in skill and "SBOM" in skill
    # single-sourced: the legacy path is a pointer, not a second copy of the body
    with open(os.path.join(root, "integrations", "claude-code-skill.md"), encoding="utf-8") as fh:
        legacy = fh.read()
    assert "Run the scan first" not in legacy and "claude-plugin/skills/borderlint-check" in legacy


# --- Data-practices knowledge base --------------------------------------------

def _dp():
    from borderlint.kb import load_data_practices
    return load_data_practices()


def test_data_practices_schema():
    from borderlint import kb as kbmod
    dp = _dp()
    assert {"openai", "anthropic", "google_gemini", "azure_openai", "aws_bedrock"} <= set(dp)
    for pid, entry in dp.items():
        assert entry["training_default"] in ("yes", "no", "opt-out", None)
        assert kbmod._iso_date(entry["reviewed"])
    # every data-practices key is a real bundled provider id
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        ids = {p["id"] for p in json.load(fh)["providers"]}
    assert set(dp) <= ids
    # every non-null fact carries a complete citation; citations name existing facts only.
    # `subprocessors` is self-citing: its value IS the {url, locator, retrieved} object — an
    # entry MAY also list it under citations (redundant but harmless), so allow it here.
    for pid, entry in dp.items():
        facts = {k for k in ("training_default", "retention", "enterprise_tier")
                 if entry.get(k) is not None}
        cited = set(entry.get("citations", {}))
        assert facts <= cited, f"{pid}: uncited facts {facts - cited}"
        assert cited <= facts | {"subprocessors"}, f"{pid}: stray citations {cited - facts}"
        if "subprocessors" in cited:
            assert entry.get("subprocessors") is not None, pid
        if entry.get("subprocessors") is not None:
            assert all(entry["subprocessors"].get(k)
                       for k in ("url", "locator", "retrieved")), pid
        for fact, cite in entry.get("citations", {}).items():
            assert all(cite.get(k) for k in ("url", "locator", "retrieved")), (pid, fact)
            assert cite["url"].startswith("https://")


def test_data_practices_partial_entry_is_explicitly_unknown():
    dp = _dp()
    # partially curated entries record nulls — explicitly unknown, never guessed
    assert dp["anthropic"]["retention"] is None
    assert dp["anthropic"]["enterprise_tier"] is None
    assert dp["aws_bedrock"]["training_default"] == "no"
    assert dp["aws_bedrock"]["subprocessors"]["url"] == "https://aws.amazon.com/compliance/sub-processors/"


def test_data_practices_cn_entries_curated():
    # deepseek: policy-level opt-out; PRC residency; no fixed retention window
    ds = _dp()["deepseek"]
    assert ds["training_default"] == "opt-out"
    assert "People's Republic of China" in ds["retention"]
    assert ds["subprocessors"] is None
    # tencent_hunyuan: TokenHub forbids training; ZDR and ordinary retention are region-scoped
    th = _dp()["tencent_hunyuan"]
    assert th["training_default"] == "no"
    assert "30 days" in th["retention"] and "Zero Data Retention" in th["retention"]
    assert th["subprocessors"] is None and th["enterprise_tier"] is None
    # zhipu: no for identifiable content; carve-out disclosed; subprocessors self-citing
    zp = _dp()["zhipu"]
    assert zp["training_default"] == "no"
    assert "anonym" in zp["citations"]["training_default"]["locator"].lower()
    sub = zp["subprocessors"]
    assert all(sub.get(k) for k in ("url", "locator", "retrieved"))
    # no stale unreachable-source notes remain on any curated entry
    for pid in ("deepseek", "tencent_hunyuan", "zhipu"):
        note = _dp()[pid].get("note") or ""
        assert "unreachable" not in note and "could not be retrieved" not in note


def test_data_practices_faang_entries_curated():
    from borderlint import kb as kbmod
    dp = _dp()
    # meta_llama: Standard Services no-train posture; Contributor tier split disclosed
    ml = dp["meta_llama"]
    assert ml["training_default"] == "no"
    assert "not use Content from Standard Services to train Meta Models" in (
        ml["citations"]["training_default"]["locator"])
    assert "Contributor Services" in ml["enterprise_tier"]
    assert "Coding Harness" in ml["enterprise_tier"]
    assert "Hosted Platforms" in ml["enterprise_tier"]
    # vertex_ai: training restriction + per-feature retention conditions
    va = dp["vertex_ai"]
    assert va["training_default"] == "no"
    assert "prior permission" in va["citations"]["training_default"]["locator"]
    assert "30 days" in va["retention"] and "24" in va["retention"]
    # azure_foundry: mirrors the azure_openai posture, catalog caveat present
    af = dp["azure_foundry"]
    assert af["training_default"] == "no"
    assert "NOT used to train any generative AI foundation models" in (
        af["citations"]["training_default"]["locator"])
    assert "catalog" in af["enterprise_tier"].lower()
    # github_copilot: current GenAI Services Terms; feature-specific retention windows
    gc = dp["github_copilot"]
    assert gc["training_default"] == "no"
    assert "will not use Inputs or Outputs to train generative AI models" in (
        gc["citations"]["training_default"]["locator"])
    assert "28 days" in gc["retention"] and "lifetime of the account" in gc["retention"]
    assert "volume-licensed commercial" in gc["enterprise_tier"]
    assert "unless they opt out" in gc["enterprise_tier"]
    # all four: every non-null fact cited, no unavailability claims, keys in providers.json
    import json as _json
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        ids = {p["id"] for p in _json.load(fh)["providers"]}
    for pid in ("meta_llama", "vertex_ai", "azure_foundry", "github_copilot"):
        entry = dp[pid]
        assert pid in ids
        assert kbmod._iso_date(entry["reviewed"])
        note = entry.get("note") or ""
        assert "unreachable" not in note.lower()
        for fact in ("training_default", "retention", "enterprise_tier"):
            if entry.get(fact) is not None:
                cite = entry["citations"][fact]
                assert all(cite.get(k) for k in ("url", "locator", "retrieved")), (pid, fact)


def test_data_practices_inference_host_entries_curated():
    from borderlint import kb as kbmod
    dp = _dp()
    # training defaults: eight no, two tier-dependent opt-out (design D2)
    for pid in ("fireworks_ai", "together_ai", "groq", "perplexity", "deepinfra",
                "openrouter", "cerebras", "sambanova"):
        assert dp[pid]["training_default"] == "no", pid
    assert dp["cohere"]["training_default"] == "opt-out"
    assert dp["mistral"]["training_default"] == "opt-out"
    # distinctive postures pinned
    assert "30 days" in dp["fireworks_ai"]["retention"]  # Response API store=true exception
    assert "product improvements" in dp["together_ai"]["retention"]
    assert "30 days" in dp["cohere"]["retention"]
    assert "opted out of training by default" in dp["mistral"]["enterprise_tier"]
    assert "Google or Anthropic" in dp["deepinfra"]["enterprise_tier"]  # partner-model caveat
    assert "downstream" in dp["openrouter"]["enterprise_tier"].lower()  # routing dependence (D3)
    assert dp["sambanova"]["retention"] is None  # genuinely undocumented for the hosted API
    assert "no other purposes" in dp["sambanova"]["citations"]["training_default"]["locator"]
    assert "no other" in dp["cerebras"]["citations"]["training_default"]["locator"] or \
        "improve our existing" in dp["cerebras"]["citations"]["training_default"]["locator"]
    # all ten: every non-null fact cited, no unavailability claims, keys in providers.json
    import json as _json
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        ids = {p["id"] for p in _json.load(fh)["providers"]}
    for pid in ("cerebras", "cohere", "deepinfra", "fireworks_ai", "groq", "mistral",
                "openrouter", "perplexity", "sambanova", "together_ai"):
        entry = dp[pid]
        assert pid in ids
        assert kbmod._iso_date(entry["reviewed"])
        for fact in ("training_default", "retention", "enterprise_tier"):
            if entry.get(fact) is not None:
                cite = entry["citations"][fact]
                assert all(cite.get(k) for k in ("url", "locator", "retrieved")), (pid, fact)
                assert "unreachable" not in cite["locator"].lower(), (pid, fact)


def test_data_practices_loader_rejects_bad_entries():
    from borderlint import kb as kbm
    bad = [
        {"openai": {"training_default": "maybe", "reviewed": "2026-08-21"}},
        {"openai": {"training_default": "no", "reviewed": "21/08/2026"}},
        {"openai": {"training_default": "no", "reviewed": "2026-08-21",
                    "citations": {"retention": {"url": "https://x", "locator": "",
                                                "retrieved": "2026-08-21"}}}},
    ]
    for entries in bad:
        try:
            kbm._validate_data_practices(entries)
            assert False, f"expected ValueError for {entries}"
        except ValueError as e:
            assert "openai" in str(e)


def test_data_practices_never_change_verdicts():
    # same source scanned with and without curated entries → identical verdicts
    from borderlint import kb as kbmod
    from borderlint.detect import scan as scan_file
    real_dp = kbmod.load_data_practices

    def run(with_facts: bool):
        kbmod.load_data_practices = (real_dp if with_facts else lambda: {})
        try:
            kb2 = load_kb()
            dets = _resolve_sovereignty(scan_file(_src("import openai\n"), kb2), kb2)
            findings = evaluate(dets, _pol(["hk"]), "customer-pii", kb2)
            return [(f.detection.provider_id, f.severity) for f in findings]
        finally:
            kbmod.load_data_practices = real_dp

    assert run(True) == run(False) == [("openai", "fail")]


def test_data_practices_uncurated_provider_does_not_fail_scan():
    # baseten has no curated entry: detection still works and absence is visible
    from borderlint.detect import scan as scan_file
    kb2 = load_kb()
    ds = scan_file(_src('u = "https://baseten.co/v1"\n'), kb2)
    assert any(d.provider_id == "baseten" for d in ds)
    assert "baseten" not in kb2.data_practices
    # deepseek is curated now — opt-out training posture, PRC residency (see
    # test_data_practices_cn_entries_curated for the full fact assertions)


# --- Xiaomi MiMo coverage -------------------------------------------------------

def test_xiaomi_mimo_endpoint_detection():
    # both hosts detect; global platform region-dependent, Token Plan host CN
    kb2 = load_kb()
    ds = _resolve_sovereignty(_scan_py(
        "m.py", 'u = "https://api.xiaomimimo.com/v1"\nv = "https://token-plan-cn.xiaomimimo.com/v1"\n', kb2), kb2)
    by = {d.evidence: d for d in ds if d.provider_id == "xiaomi_mimo"}
    assert by["api.xiaomimimo.com"].jurisdiction == "unknown"
    assert by["token-plan-cn.xiaomimimo.com"].jurisdiction == "cn"


def test_xiaomi_mimo_provenance_resolution():
    # bare, org-qualified, and redistributor-qualified ids all resolve to cn/Xiaomi
    kb2 = load_kb()
    for mid in ("mimo-v2.5-pro", "xiaomi/mimo-v2.5-pro", "novita/xiaomimimo/mimo-v2-flash"):
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == "cn" and got[2] == "Xiaomi", (mid, got)
    # drift coverage gap is closed for the formerly-residue id
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    gap = kb_drift.model_coverage_gap(
        [("novita/xiaomimimo/mimo-v2-flash", "novita"), ("mimo-v2.5-pro", "xiaomi_mimo")], kb2)
    assert gap == []


def test_xiaomi_mimo_data_practices_curated():
    from borderlint import kb as kbmod
    dp = _dp()
    entry = dp["xiaomi_mimo"]
    assert entry["training_default"] == "no"
    assert entry["subprocessors"] is None  # no published subprocessor list
    assert kbmod._iso_date(entry["reviewed"])
    # every non-null fact carries a complete citation
    for fact in ("training_default", "retention", "enterprise_tier"):
        assert entry.get(fact) is not None, fact
        cite = entry["citations"][fact]
        assert all(cite.get(k) for k in ("url", "locator", "retrieved")), fact
    # the training citation quotes the actual privacy-policy commitment
    assert "model training" in entry["citations"]["training_default"]["locator"]


# --- Regulator profiles --------------------------------------------------------

def _rp():
    from borderlint.kb import load_regulator_profiles
    return load_regulator_profiles()


def test_regulator_profiles_schema():
    from borderlint import kb as kbmod
    rp = _rp()
    assert {"hkma", "mas", "pcpd", "oaic"} <= set(rp)
    for pid, profile in rp.items():
        assert profile["seats"], pid
        for seat in profile["seats"]:
            assert len(seat) == 2 and seat.isalpha() and seat.islower(), (pid, seat)
        assert profile["regulator"].strip()
        cite = profile["citation"]
        assert cite["url"].startswith("https://") and kbmod._iso_date(cite["retrieved"])
        assert kbmod._iso_date(profile["reviewed"])
        assert profile["defaults"], pid
        # every default token is in the recognised jurisdiction vocabulary
        from borderlint import kb as kbm
        for cls, allow in profile["defaults"].items():
            assert allow, (pid, cls)
            for token in allow:
                assert kbm._valid_jurisdiction(token), (pid, cls, token)


def test_regulator_profiles_loader_rejects_bad_entries():
    from borderlint import kb as kbm
    good = {"seats": ["hk"], "regulator": "X", "citation": {"url": "https://x", "retrieved": "2026-08-21"},
            "defaults": {"customer-pii": ["hk"]}, "reviewed": "2026-08-21"}
    bad = [
        ("no seats", {**good, "seats": []}),
        ("bad seat", {**good, "seats": ["HKMA"]}),
        ("no regulator", {**good, "regulator": "  "}),
        ("no citation url", {**good, "citation": {"retrieved": "2026-08-21"}}),
        ("bad review date", {**good, "reviewed": "21/08/2026"}),
        ("empty class list", {**good, "defaults": {"customer-pii": []}}),
        ("invalid token", {**good, "defaults": {"customer-pii": ["hk", "mars"]}}),
    ]
    for why, profile in bad:
        try:
            kbm._validate_regulator_profiles({"hkma": profile})
            assert False, f"expected ValueError: {why}"
        except ValueError as e:
            assert "hkma" in str(e), (why, str(e))


# --- Init --profile integration -------------------------------------------------

def _init_tmp():
    out = os.path.join(tempfile.mkdtemp(), "residency.json")
    return out


def test_init_without_profile_unchanged(tmp_path):
    # no --profile: behaviour byte-identical to pre-profile (no provenance output/keys)
    import json as _json
    from borderlint.init import run_init
    out = _init_tmp()
    a = _InitArgs(path=_FIXTURE, home="hk", classes="customer-pii", output=out)
    assert run_init(a) == 0
    doc = _json.load(open(out, encoding="utf-8"))
    assert "_profile" not in doc
    assert doc["classifications"]["customer-pii"] == ["hk", "us"]  # home + observed


def test_init_profile_seeds_interactive_walk(tmp_path, capsys):
    # interactive (classes prompted): seeded hk is offered keep-as-default (Y/n);
    # observed unseeded us keeps drop-default (y/N). Answering y keeps both.
    import json as _json
    import argparse
    from borderlint.init import run_init
    out = _init_tmp()
    prompts: list[str] = []

    def fake_input(prompt):
        prompts.append(prompt)
        return "non-pii" if "Data classes" in prompt else "y"

    ns = argparse.Namespace(path=_FIXTURE, home="hk", classes=None,
                            output=out, force=False, profile="hkma")
    assert run_init(ns, input_fn=fake_input) == 0
    err = capsys.readouterr().err
    assert "Hong Kong Monetary Authority" in err and "not legal advice" in err
    doc = _json.load(open(out, encoding="utf-8"))
    assert sorted(doc["classifications"]["non-pii"]) == ["hk", "us"]
    # home and profile seed are the same hk; unseeded observed stays drop-as-default
    assert any("Keep 'us' for 'non-pii'? (y/N)" in p for p in prompts)
    assert not any("CN-GBA" in p for p in prompts)
    assert doc["_profile"]["id"] == "hkma" and doc["_profile"]["regulator"]
    assert doc["home_location"] == "hk" and "fail_on" not in doc


def test_init_profile_noninteractive_union():
    # scripted mode: allow-list = profile defaults ∪ observed ∪ home, deduplicated
    import json as _json
    import argparse
    from borderlint.init import run_init
    out = _init_tmp()
    ns = argparse.Namespace(path=_FIXTURE, home="hk", classes="customer-pii,non-pii",
                            output=out, force=False, profile="hkma")
    assert run_init(ns) == 0
    doc = _json.load(open(out, encoding="utf-8"))
    cp = doc["classifications"]["customer-pii"]
    np = doc["classifications"]["non-pii"]
    assert set(cp) == {"hk", "us"}           # hk-only profile + home + observed
    assert set(np) == {"hk", "us"}           # hk-only profile + observed non-pii flow
    assert "CN-GBA" not in np                 # GBA personal-information terms do not seed non-PII


@pytest.mark.parametrize("profile_id,home,regulator", [
    ("pcpd", "hk", "Privacy Commissioner for Personal Data"),
    ("oaic", "au", "Office of the Australian Information Commissioner"),
])
def test_apac_privacy_profile_init(profile_id, home, regulator, capsys):
    import argparse
    from borderlint.init import run_init
    from borderlint.policy import load_policy

    profile = _rp()[profile_id]
    assert profile["seats"] == [home]
    assert profile["citation"]["retrieved"] == profile["reviewed"] == "2026-12-16"
    for data_class in ("non-pii", "employee-pii", "customer-pii"):
        assert profile["defaults"][data_class] == [home]
    assert "onshore" in profile["notes"] and "not" in profile["notes"]

    out = _init_tmp()
    ns = argparse.Namespace(path=_FIXTURE, home=home, classes="customer-pii,non-pii",
                            output=out, force=False, profile=profile_id)
    assert run_init(ns) == 0
    err = capsys.readouterr().err
    assert regulator in err and "not legal advice" in err
    doc = load_policy(out)
    assert doc["home_location"] == home
    assert doc["_profile"]["id"] == profile_id
    assert doc["_profile"]["guidance_url"] == profile["citation"]["url"]


def test_init_emitted_policy_loads_and_shape_matches():
    # file loads via load_policy; keys match unprofiled shape plus _profile metadata only
    import json as _json
    import argparse
    from borderlint.init import run_init
    from borderlint.policy import load_policy
    base_out, prof_out = _init_tmp(), _init_tmp()
    base_ns = argparse.Namespace(path=_FIXTURE, home="hk", classes="customer-pii",
                                 output=base_out, force=False, profile=None)
    prof_ns = argparse.Namespace(path=_FIXTURE, home="hk", classes="customer-pii",
                                 output=prof_out, force=False, profile="hkma")
    assert run_init(base_ns) == 0
    assert run_init(prof_ns) == 0
    base = _json.load(open(base_out, encoding="utf-8"))
    prof = _json.load(open(prof_out, encoding="utf-8"))
    assert set(prof) - set(base) <= {"_profile"}
    loaded = load_policy(prof_out)   # must parse without error
    assert loaded["home_location"] == "hk"


def test_init_unknown_profile_rejected(capsys):
    import argparse
    from borderlint.init import run_init
    out = _init_tmp()
    ns = argparse.Namespace(path=_FIXTURE, home="hk", classes="customer-pii",
                            output=out, force=False, profile="oscer")
    assert run_init(ns) == 2
    assert not os.path.exists(out)
    err = capsys.readouterr().err
    assert "unknown profile 'oscer'" in err and "hkma" in err


def test_init_profile_seat_mismatch_warns_but_proceeds(tmp_path, capsys):
    # D6: profile targets hk; running with home=sg warns and continues
    import json as _json
    import argparse
    from borderlint.init import run_init
    out = _init_tmp()
    ns = argparse.Namespace(path=_FIXTURE, home="sg", classes="non-pii",
                            output=out, force=False, profile="hkma")
    assert run_init(ns) == 0
    assert "warning: profile targets seat(s) hk" in capsys.readouterr().err
    doc = _json.load(open(out, encoding="utf-8"))
    assert "hk" in doc["classifications"]["non-pii"]  # hk-only profile seed still applied
    assert "CN-GBA" not in doc["classifications"]["non-pii"]


def test_evidence_data_practices_register():
    # curated provider: facts with citations + retrieval dates; disclaimer present
    from borderlint.report import evidence
    from borderlint.policy import Finding
    k = load_kb()
    d1 = _resolve_sovereignty(_scan_py("a.py", "import openai\n", k), k)[0]
    pack = evidence([Finding(d1, "fail", [])], k, _pol(["hk"]))
    assert "## Data practices (advisory)" in pack and "not legal advice" in pack
    assert "Trains on customer API data by default: **no**" in pack
    # the href is exactly the URL; locator + retrieval date stay outside the link
    assert "[source](https://developers.openai.com/api/docs/guides/your-data)" in pack
    assert "retrieved 2026-11-23" in pack
    assert "reviewed 2026-11-23" in pack
    # verdicts untouched: register adds no summary or severity changes
    assert "1 fail" in pack.split("## Summary")[1].splitlines()[2]


def test_evidence_data_practices_register_uncurated_visible():
    # uncurated provider appears as not curated rather than being omitted
    from borderlint.report import evidence
    from borderlint.policy import Finding
    k = load_kb()
    d1 = _resolve_sovereignty(_scan_py("b.py", 'u = "https://baseten.co/v1"\n', k), k)[0]
    pack = evidence([Finding(d1, "fail", [])], k, _pol(["hk"]))
    assert "**Baseten** — not curated" in pack


def test_evidence_register_absent_without_findings():
    # no flows → no register section at all (nothing to describe)
    from borderlint.report import evidence
    k = load_kb()
    assert "Data practices" not in evidence([], k, None)


# --- September 2026 drift resolution --------------------------------------------

def test_scx_ai_endpoint_detection():
    # first au provider: endpoint, jurisdiction, and sovereignty all resolve
    kb2 = load_kb()
    ds = _resolve_sovereignty(_scan_py("m.py", 'u = "https://api.scx.ai/v1"\n', kb2), kb2)
    by = {d.evidence: d for d in ds if d.provider_id == "scx_ai"}
    assert by["api.scx.ai"].jurisdiction == "au"
    assert by["api.scx.ai"].sovereignty == "au"


def test_sept_drift_families_resolve_provenance():
    # every family from the 2026-09-07 run, in the hub-qualified form litellm users write
    kb2 = load_kb()
    cases = [
        ("deepinfra/ByteDance/Seed-1.8", "cn", "ByteDance"),
        ("Seed-2.0-pro", "cn", "ByteDance"),
        ("novita/baidu/cobuddy", "cn", "Baidu"),
        ("deepinfra/stepfun-ai/Step-3.7-Flash", "cn", "StepFun"),
        ("azure_ai/MAI-Thinking-1", "us", "Microsoft AI"),
        ("gemini/nano-banana-pro-preview", "us", "Google"),
        ("together_ai/intfloat/multilingual-e5-large-instruct", "us", "Microsoft"),
        ("deepinfra/thinkingmachines/Inkling", "us", "Thinking Machines Lab"),
        ("openrouter/poolside/laguna-s-2.1:free", "us", "poolside"),
        ("together_ai/Prism-ML/Ternary-Bonsai-27B", "us", "PrismML"),
        ("watsonx/bigscience/mt0-xxl", "us", "BigScience (Hugging Face)"),
        ("wandb/JetBrains/Mellum2-12B-A2.5B-Instruct", "eu", "JetBrains"),
        ("novita/mindai/macaron-v1-tall", "sg", "MindAI"),
    ]
    for mid, bloc, org in cases:
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == bloc and got[2] == org, (mid, got)


def test_sept_drift_generic_stems_do_not_overmatch():
    # near-misses on the generic stems stay unresolved (design D3)
    kb2 = load_kb()
    for mid in ("seedling-1b", "stepwise-2", "mt5-base", "multilingual-bert", "nano-1"):
        assert kb2.match_model(mid) is None, mid


# --- September 2026 drift resolution, wave 2 ------------------------------------

def test_wave2_provider_endpoints():
    # aihubmix aggregator unknown; AWS Transcribe region-resolves with us sovereignty
    kb2 = load_kb()
    src = ('a = "https://aihubmix.com/v1"\nb = "https://api.inferera.com/v1"\n'
           'c = "https://transcribe.eu-west-1.amazonaws.com"\n')
    ds = _resolve_sovereignty(_scan_py("m.py", src, kb2), kb2)
    by = {d.evidence: d for d in ds}
    assert by["aihubmix.com"].provider_id == "aihubmix"
    assert by["aihubmix.com"].jurisdiction == "unknown"
    assert by["api.inferera.com"].provider_id == "aihubmix"
    t = [d for d in ds if d.provider_id == "aws_transcribe"][0]
    assert t.jurisdiction == "ie"  # eu-west-1 region-resolves
    assert t.sovereignty == "us"


def test_wave2_typesafe_entry_no_endpoints():
    # provider without a documented hostname loads with an empty endpoint list
    kb2 = load_kb()
    e = kb2.by_id["typesafe"]
    assert e["endpoints"] == []
    assert e["jurisdiction"] == "us"
    assert "undocumented" in e["note"]


def test_wave2_families_resolve_provenance():
    # every confirmed group, in the hub-qualified forms litellm users write
    kb2 = load_kb()
    cases = [
        ("aihubmix/coding-glm-5.3", "cn", "Zhipu AI"),          # passthrough + rebadge
        ("aihubmix/coding-kimi-k3", "cn", "Moonshot AI"),
        ("aihubmix/coding-xiaomi-mimo-v2.5-pro", "cn", "Xiaomi"),
        ("aihubmix/cc-glm-5.1", "cn", "Zhipu AI"),
        ("aihubmix/agnes-2.5-flash", "sg", "Agnes AI (Sapiens AI)"),
        ("aihubmix/hy3", "cn", "Tencent"),
        ("command-a-plus-05-2026", "ca", "Cohere"),
        ("openrouter/meituan/longcat-2.0", "cn", "Meituan"),
        ("openrouter/nex-agi/nex-n2.5-mini:free", "cn", "Nex AGI"),
        ("openrouter/dots-studio/dots-3-note-preview:free", "cn", "Dots Studio (Xiaohongshu)"),
        ("openrouter/bytedance-seed/seed-2-1-turbo", "cn", "ByteDance"),
        ("typesafe/jev-1.13.0", "us", "TypeSafe AI"),
        ("openrouter/relace/relace-apply-3", "us", "Relace"),
        ("openrouter/inference-net/schematron-v2-small", "us", "Inference.net"),
        ("openrouter/perceptron/perceptron-mk1", "us", "Perceptron AI"),
        ("together_ai/arcee-ai/trinity-mini", "us", "Arcee AI"),
        ("writer.palmyra-vision-7b", "us", "Writer"),
        ("openrouter/perplexity/sonar", "us", "Perplexity"),
        ("openrouter/rekaai/reka-edge", "us", "Reka AI"),
        ("azure_ai/whisper", "us", "OpenAI"),
        ("azure_ai/FLUX.2-flex", "eu", "Black Forest Labs"),
    ]
    for mid, bloc, org in cases:
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == bloc and got[2] == org, (mid, got)


def test_wave2_finetunes_inherit_base_bloc():
    # community tunes carry the base family's bloc; aion-rp outranks aion- by prefix length
    kb2 = load_kb()
    cases = [
        ("openrouter/sao10k/l3-lunaris-8b", "us"),
        ("openrouter/sao10k/l3.1-euryale-70b", "us"),
        ("openrouter/thedrummer/cydonia-24b-v4.1", "eu"),
        ("openrouter/thedrummer/skyfall-36b-v2", "eu"),
        ("openrouter/thedrummer/unslopnemo-12b", "eu"),
        ("openrouter/anthracite-org/magnum-v4-72b", "cn"),
        ("openrouter/aion-labs/aion-2.0", "cn"),
        ("openrouter/aion-labs/aion-rp-llama-3.1-8b", "us"),
    ]
    for mid, bloc in cases:
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == bloc, (mid, got)


def test_wave2_generic_stems_do_not_overmatch():
    # near-misses on this wave's generic stems stay unresolved (design D3)
    kb2 = load_kb()
    for mid in ("l2-classic", "hy-line-2", "coding-copilot-x", "whispering-pines",
                "sonarqube-scan", "trinity", "union-square", "cc-mode"):
        assert kb2.match_model(mid) is None, mid


# --- October 2026 drift resolution, wave 3 --------------------------------------

def test_wave3_provider_endpoints():
    # both SF open-weight hosts resolve with us jurisdiction and sovereignty
    kb2 = load_kb()
    src = ('a = "https://api.prisminference.com/v1"\n'
           'b = "https://api.sailresearch.com/v1"\n')
    ds = _resolve_sovereignty(_scan_py("m.py", src, kb2), kb2)
    by = {d.provider_id: d for d in ds}
    for pid in ("prism", "sail"):
        assert by[pid].jurisdiction == "us", pid
        assert by[pid].sovereignty == "us", pid


def test_wave3_passthroughs_resolve_served_catalog():
    # host route prefixes carry no provenance; the served family's org does
    kb2 = load_kb()
    cases = [
        ("prism/deepseek-v4-flash", "cn", "DeepSeek"),
        ("sail/zai-org/GLM-5.3", "cn", "Zhipu AI"),
        ("sail/moonshotai/Kimi-K3", "cn", "Moonshot AI"),
        ("sail/openai/gpt-oss-120b", "us", "OpenAI"),
        ("sail/google/gemma-4-31B-it", "us", "Google"),
        ("sail/nvidia/Gemma-4-31B-IT-NVFP4", "us", "NVIDIA"),  # FP4 build; base also us
    ]
    for mid, bloc, org in cases:
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == bloc and got[2] == org, (mid, got)


def test_wave3_families_resolve_provenance():
    kb2 = load_kb()
    cases = [
        ("azure_ai/MAI-Cyber-1-Flash", "us", "Microsoft AI"),
        ("azure_ai/MAI-Image-2.6-Flash", "us", "Microsoft AI"),
        ("azure_ai/FW-GPT-OSS-120B", "us", "OpenAI"),
        ("gemini/deep-research-max-preview-04-2026", "us", "Google"),
        ("vertex_ai/virtual-try-on-001", "us", "Google"),
        ("together_ai/together/Tev1-4B-experimental", "cn", "Alibaba (Together AI supervised fine-tune)"),
        ("c4ai-aya-expanse-32b", "ca", "Cohere"),
        ("openrouter/apodex/apodex-1.1-mini:free", "us", "Apodex"),
    ]
    for mid, bloc, org in cases:
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == bloc and got[2] == org, (mid, got)


def test_wave3_ember_inherits_kimi_base_bloc():
    # Fireworks' post-train of Kimi K3 carries the base family's bloc (design D2)
    kb2 = load_kb()
    got = kb2.match_model("openrouter/fireworks/ember-1")
    assert got is not None
    assert got[1] == "cn"
    assert "Moonshot" in got[2] and "Fireworks" in got[2]


def test_wave3_generic_stems_do_not_overmatch():
    # near-misses on this wave's stems stay unresolved (design D3)
    kb2 = load_kb()
    for mid in ("deepfake-detector-2", "virtual-assistant-1", "embering-7b",
                "maize-1", "c4-quantized", "togetherness-1"):
        assert kb2.match_model(mid) is None, mid


# --- October 2026 drift resolution, wave 4 --------------------------------------

def test_wave4_selfhosted_runtime_entries():
    # self-hosted decision runtimes: empty endpoints, local jurisdiction and sovereignty
    kb2 = load_kb()
    for pid in ("bespoke", "laya", "strands_decider"):
        e = kb2.by_id[pid]
        assert e["endpoints"] == [], pid
        assert e["jurisdiction"] == "local", pid
        assert kb2.sovereignty_map[pid] == "local", pid


def test_wave4_qwen_adapters_inherit_alibaba_bloc():
    # LoRA/pointer-head adapters carry the Qwen base's bloc (design D2)
    kb2 = load_kb()
    for mid in ("bespokelabs/Bespoke-Nimble-9B", "Bespoke-Nimble-9B",
                "bespoke/nimble", "bespoke/nimble-latest",
                "strands-decider-2B-hobson-v19"):
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == "cn" and "Alibaba" in got[2], (mid, got)


def test_wave4_laya_checkpoints_inherit_encoder_blocs():
    kb2 = load_kb()
    cases = [
        ("laya/english", "ModernBERT"),
        ("laya/typed-decisions", "ModernBERT"),
        ("laya/multilingual", "mmBERT"),
    ]
    for mid, base in cases:
        got = kb2.match_model(mid)
        assert got is not None, mid
        assert got[1] == "us" and base in got[2], (mid, got)


def test_wave4_clef_pattern_covers_all_forms():
    # one hub-qualified pattern; drift suffix walk covers the @cf/ litellm forms
    kb2 = load_kb()
    for mid in ("cloudflare/clef", "cloudflare/clef-flash"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "us" and got[2] == "Cloudflare", mid
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    gap = kb_drift.model_coverage_gap(
        [("cloudflare/@cf/cloudflare/clef", "cloudflare"),
         ("cloudflare/@cf/cloudflare/clef-flash", "cloudflare")], kb2)
    assert gap == []


def test_wave4_no_bare_nimble_and_near_misses():
    # Nimbleway collision guard (design D5) + stem discipline
    kb2 = load_kb()
    for mid in ("nimble", "nimble-search-1", "clefable-2b", "laya-1b"):
        assert kb2.match_model(mid) is None, mid


# --- October 2026 drift resolution, wave 5 --------------------------------------

def test_wave5_india_region_prefix_resolves_via_passthrough():
    # Bedrock India-Geo inference profile: the region prefix carries no provenance (design D1)
    kb2 = load_kb()
    got = kb2.match_model("in.moonshotai.kimi-k3")
    assert got is not None
    assert got[1] == "cn" and got[2] == "Moonshot AI"


def test_wave5_azure_whisper_resolves():
    # same OpenAI model as azure_ai/whisper, under the azure namespace (design D2)
    kb2 = load_kb()
    got = kb2.match_model("azure/whisper")
    assert got is not None
    assert got[1] == "us" and got[2] == "OpenAI"


def test_wave5_no_bare_whisper_and_near_misses():
    # bare whisper stem stays forbidden; a stripped region prefix matches nothing by itself
    kb2 = load_kb()
    for mid in ("whispering-pines", "in.inhouse-7b"):
        assert kb2.match_model(mid) is None, mid


# --- October 2026 drift resolution, wave 6 --------------------------------------

def test_wave6_new_providers_resolve():
    # microsoft_365_copilot via the shared Graph host; scaledown via its .xyz API host
    kb2 = load_kb()
    m = kb2.match_endpoint("graph.microsoft.com")
    assert m is not None and m[0] == "microsoft_365_copilot" and m[2] == "us"
    m = kb2.match_endpoint("api.scaledown.xyz")
    assert m is not None and m[0] == "scaledown" and m[2] == "us"
    assert kb2.default_sovereignty("microsoft_365_copilot") == "us"
    assert kb2.default_sovereignty("scaledown") == "us"
    # scenario-claimed note contents (designs D1, D2)
    m365 = kb2.by_id["microsoft_365_copilot"]
    assert "shared Microsoft Graph surface" in m365["note"] and "preview" in m365["note"]
    sd = kb2.by_id["scaledown"]
    assert ".ai domain" in sd["note"] and "US-only processing" in sd["note"]


def test_wave6_mai_code_resolves_both_forms():
    # Microsoft AI's in-house coding family: qualified Copilot form + bare stem (design D4)
    kb2 = load_kb()
    for mid in ("github_copilot/mai-code-1.1-flash", "mai-code-1-flash"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "us" and got[2] == "Microsoft AI", mid


def test_wave6_scaledown_namespace_resolves():
    # one org-namespace pattern covers all five endpoint names (design D3)
    kb2 = load_kb()
    for ep in ("classify", "compress", "decisions", "extract", "summarize"):
        got = kb2.match_model(f"scaledown/{ep}")
        assert got is not None and got[1] == "us" and got[2] == "ScaleDown", ep


def test_wave6_copilot_chat_qualified_only():
    # Microsoft chooses the served model; qualified form only, no bare chat stem (design D6)
    kb2 = load_kb()
    got = kb2.match_model("microsoft_365_copilot/chat")
    assert got is not None and got[1] == "us" and got[2] == "Microsoft"


def test_wave6_microsoft_decision_inherits_qwen_bloc():
    # Microsoft-published but post-trained on Qwen3.5-9B: fine-tunes inherit base (design D5)
    kb2 = load_kb()
    for mid in ("azure_ai/Microsoft-Decision-1", "Microsoft-Decision-1"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn", mid
        assert got[2] == "Alibaba (Microsoft Decision-1 post-training)", mid


def test_wave6_generic_stems_do_not_overmatch():
    # no bare chat/classify/summarize stems (designs D3, D6)
    kb2 = load_kb()
    for mid in ("chat-with-pdfs", "classification-9b", "summarize-pro-2"):
        assert kb2.match_model(mid) is None, mid


def test_wave6_tier2_defaults():
    # scaledown serves only its own SLMs; Copilot routes across vendors -> no default
    kb2 = load_kb()
    assert kb2.default_provenance("scaledown") == "us"
    assert kb2.default_provenance("microsoft_365_copilot") == "unknown"


# --- October 2026 drift resolution, wave 7 --------------------------------------

def test_wave7_new_providers_resolve():
    # four hosted providers, all us; inferenceapis is an aggregator (designs D1, D2)
    kb2 = load_kb()
    for host, pid in (("inference.coralbricks.ai", "coralbricks"),
                      ("api.inferenceapis.com", "inferenceapis"),
                      ("api.openinfer.ai", "openinfer")):
        m = kb2.match_endpoint(host)
        assert m is not None and m[0] == pid and m[2] == "us", host
    assert kb2.category("inferenceapis") == "aggregator"
    # both Nace hostnames serve the same decision-model API
    for host in ("console.nace.ai", "drex.nace.ai"):
        m = kb2.match_endpoint(host)
        assert m is not None and m[0] == "nace" and m[2] == "us", host
    for pid in ("coralbricks", "inferenceapis", "nace", "openinfer"):
        assert kb2.default_sovereignty(pid) == "us", pid


def test_wave7_reranker_sam_and_alibaba_video_resolve():
    kb2 = load_kb()
    for mid in ("vertex_ai/semantic-ranker-default", "semantic-ranker-fast-004"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "us" and got[2] == "Google", mid
    got = kb2.match_model("meta/sam-3.1")
    assert got is not None and got[1] == "us" and got[2] == "Meta"
    got = kb2.match_model("happyhorse-1.0-i2v")
    assert got is not None and got[1] == "cn" and got[2] == "Alibaba"
    for mid in ("wan2.7-i2v", "wan3.0-video"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn" and got[2] == "Alibaba (Wan-AI)", mid


def test_wave7_beam_resolves_all_distribution_forms():
    # bare stem, HF org, and the three observed host namespaces (design D6)
    kb2 = load_kb()
    for mid in ("beam-1.0", "reflection/Beam-1.0-501B-A23B", "baseten/reflection/Beam-1.0",
                "together_ai/reflection/Beam-1.0-501B-A23B", "nebius/reflection/beam"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "us" and got[2] == "Reflection AI", mid


def test_wave7_drex_active_and_immutable_checkpoints_inherit_qwen_bloc():
    # active v2.0 and immutable HF checkpoints inherit their Qwen bases (wave-11 design D5)
    kb2 = load_kb()
    for mid in ("drex-v2.0", "nace/drex-v2.0", "nace-ai/drex-v2.0",
                "nace-ai/drex-v1.5", "nace-ai/drex-max-v1"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn", mid
        assert got[2] == "Alibaba (Nace Drex post-train)", mid


def test_wave7_honest_unknowns_and_near_misses():
    # retired/moving API routes and v1.0 have undisclosed lineage; no bare sam/wan stems
    kb2 = load_kb()
    for mid in ("nace/drex-v1.0", "drex-v1.0", "drex-v1.5", "nace/drex-v1.5",
                "drex-latest", "nace/drex-latest", "drex-max", "nace/drex-max",
                "drex-max-v1.1", "nace/drex-max-v1.1", "sam-3.1",
                "wandb/some-org/some-model", "wander-7b", "sambanova-custom"):
        assert kb2.match_model(mid) is None, mid
    # no tier-2 defaults for the wave-7 providers (design D3)
    for pid in ("coralbricks", "inferenceapis", "nace", "openinfer"):
        assert kb2.default_provenance(pid) == "unknown", pid


def test_wave7_drift_suffix_walk_covers_namespaced_forms():
    # litellm keys carry provider prefixes the runtime never strips; drift coverage
    # walks suffixes, so bare stems must cover the namespaced upstream ids
    kb2 = load_kb()
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    ids = [("vertex_ai/semantic-ranker-default", "vertex_ai"),
           ("dashscope/happyhorse-1.0-i2v", "dashscope"),
           ("dashscope/wan2.7-i2v", "dashscope"),
           ("nace/drex-v2.0", "nace"),
           ("baseten/reflection/Beam-1.0", "baseten"),
           ("together_ai/reflection/Beam-1.0-501B-A23B", "together_ai"),
           ("nebius/reflection/beam", "nebius"),
           ("meta/sam-3.1", "meta"),
           ("qwencloud/happyhorse-1.1-t2v", "qwencloud"),
           ("qwen_ai_platform/wan3.0-video-prime", "qwen_ai_platform")]
    assert kb_drift.model_coverage_gap(ids, kb2) == []


# --- October 2026 drift resolution, wave 8 --------------------------------------

def test_wave8_opencode_go_provider_resolves():
    # Wave 17 narrowed the shared host to Go's distinct API path and multi-region residency.
    kb2 = load_kb()
    m = kb2.match_endpoint("opencode.ai/inference/go/openai/v1/chat/completions")
    assert m is not None and m[0] == "opencode_go" and m[2] == "unknown"
    assert kb2.category("opencode_go") == "aggregator"
    assert kb2.default_sovereignty("opencode_go") == "us"


def test_wave8_azure_region_namespace_resolves_qualified():
    # azure grew region segments; only the bare o1/o3 forms needed patterns (design D2)
    kb2 = load_kb()
    for mid in ("azure/eu/o1", "azure/eu/o3", "azure/us/o1", "azure/us/o3"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "us" and got[2] == "OpenAI", mid


def test_wave8_clairic_and_step5_resolve():
    kb2 = load_kb()
    got = kb2.match_model("cloudflare/clairic")
    assert got is not None and got[1] == "us" and got[2] == "Cloudflare"
    for mid in ("step-5-preview", "opencode_go/step-5-preview"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn" and got[2] == "StepFun", mid


def test_wave8_short_stems_stay_guarded():
    # no bare o1/o3/step/elephant/mammoth stems; dash-anchored patterns unchanged (D2, D4, D5)
    kb2 = load_kb()
    assert kb2.match_model("step-up-7b") is None
    assert kb2.match_model("o3unknown") is None
    assert kb2.match_model("elephant-9b") is None
    assert kb2.match_model("mammoth-27b") is None
    got = kb2.match_model("o1-preview-clone")
    assert got is not None and got[1] == "us" and got[2] == "OpenAI"


def test_wave8_baseten_decision_models_inherit_qwen_bloc():
    # Base Labs full fine-tunes of Qwen3.5-9B/27B: inherit base (design D5)
    kb2 = load_kb()
    for mid in ("baseten/decision-models/baseten-elephant-9b-latest",
                "baseten/decision-models/baseten-mammoth-27b-latest",
                "baselabs/elephant-1", "baselabs/mammoth-1"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn", mid
        assert got[2] == "Alibaba (Base Labs post-train)", mid


def test_wave8_opencode_go_no_tier2_default():
    kb2 = load_kb()
    assert kb2.default_provenance("opencode_go") == "unknown"


def test_wave8_drift_suffix_walk_covers_namespaced_forms():
    # azure/<region> versioned forms, the @cf hub form, and the 30 other opencode_go
    # catalog ids all cover via the suffix walk against existing family patterns
    kb2 = load_kb()
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    o_models = ("o1", "o1-2024-12-17", "o1-mini", "o1-mini-2024-09-12", "o1-preview", "o3",
                "o3-2025-04-16", "o3-deep-research", "o3-mini", "o3-mini-2025-01-31",
                "o4-mini", "o4-mini-2025-04-16")
    azure_ids = [f"azure/{r}/{m}" for r in ("eu", "us") for m in o_models]
    oc_models = ("beam-free", "claude-haiku-5-5", "deepseek-v4-pro", "deepseek-v4.1-flash",
                 "gemini-4-argon", "glm-5.2", "glm-5.3", "glm-5.3-flash", "gpt-5.6-luna",
                 "gpt-6-luna", "grok-4.7", "hy3", "hy4-preview", "kimi-k2.7-code", "kimi-k3",
                 "kimi-k3.1-pro", "longcat-2.0", "longcat-2.5-preview-free", "mimo-v2.5",
                 "mimo-v2.5-pro", "mimo-v2.6-flash", "mimo-v2.6-pro", "minimax-m3",
                 "minimax-m3.1-flash", "muse-spark-1.2-contributor", "muse-spark-1.3-contributor",
                 "qwen3.7-plus", "qwen3.8-flash", "qwen3.8-max", "step-5-preview")
    ids = ([(m, "azure") for m in azure_ids]
           + [("cloudflare/clairic", "cloudflare"),
              ("cloudflare/@cf/cloudflare/clairic", "cloudflare"),
              ("baseten/decision-models/baseten-elephant-9b-latest", "baseten"),
              ("baseten/decision-models/baseten-mammoth-27b-latest", "baseten")]
           + [(f"opencode_go/{m}", "opencode_go") for m in oc_models])
    assert kb_drift.model_coverage_gap(ids, kb2) == []


# --- October 2026 drift resolution, wave 9 --------------------------------------

def test_wave9_providers_resolve():
    # eight new hosted providers with documented endpoints (design D1–D6)
    kb2 = load_kb()
    cases = [
        ("open.bigmodel.cn", "zhipu", "cn", "cn"),  # bigmodel route aliases to zhipu
        ("vanchin.streamlake.ai", "streamlake", "cn", "cn"),
        ("wanqing.streamlakeapi.com", "streamlake", "cn", "cn"),
        ("kymaapi.com", "kyma", "us", "us"),
        ("api.aiand.com", "aiand", "jp", "jp"),
        ("api.clfaigateway.dev", "clf_ai_gateway", "vn", "vn"),
        ("api.zerogpu.ai", "zerogpu", "us", "us"),
        ("api.refuseless.com", "refuseless", "unknown", "unknown"),
        ("eu-jev.com", "eu_jev", "eu", "eu"),
    ]
    for host, pid, juris, sov in cases:
        m = kb2.match_endpoint(host)
        assert m is not None and m[0] == pid and m[2] == juris, host
        assert kb2.default_sovereignty(pid) == sov, pid
    assert kb2.category("kyma") == "aggregator"
    assert kb2.category("clf_ai_gateway") == "aggregator"


def test_wave9_soniox_tier2_default():
    # first-party-only speech provider: whole stt family resolves via the default (D7)
    kb2 = load_kb()
    assert kb2.default_provenance("soniox") == "us"
    assert kb2.match_model("stt-rt-preview") is None  # no bare stt stems claimed
    assert kb2.match_model("stt-async-v5") is None


def test_wave9_eu_jev_pattern_and_default():
    # brand-stem pattern for model references; tier-2 default for unbound flows (D6)
    kb2 = load_kb()
    got = kb2.match_model("eu-jeff-1.0.0")
    assert got is not None and got[1] == "eu" and got[2] == "Bevelites (eu/jev)"
    assert kb2.default_provenance("eu_jev") == "eu"


def test_wave9_lfm_motif_joey_resolve():
    kb2 = load_kb()
    got = kb2.match_model("lfm2.5-7b-chat")
    assert got is not None and got[1] == "us" and got[2] == "Liquid AI"
    got = kb2.match_model("motif-3")
    assert got is not None and got[1] == "kr" and got[2] == "Motif Technologies"
    got = kb2.match_model("baseten/decision-models/baseten-joey-2b-latest")
    assert got is not None and got[1] == "cn"
    assert got[2] == "Alibaba (Base Labs post-train)"


def test_wave9_guarded_stems_stay_unknown():
    # no bare stt/lfm/motif stems; dot- and version-anchors only (D7, D8)
    kb2 = load_kb()
    assert kb2.match_model("stt-9-ultra") is None
    assert kb2.match_model("lfma-7b") is None  # no bare lfm stem; lfm-/lfm2. anchors only
    assert kb2.match_model("motif-blank-7b") is None


def test_wave9_multivendor_providers_no_tier2_default():
    kb2 = load_kb()
    for pid in ("streamlake", "kyma", "aiand", "clf_ai_gateway",
                "zerogpu", "refuseless"):
        assert kb2.default_provenance(pid) == "unknown", pid


def test_wave9_residue_stays_unknown():
    # abliteration placeholder ids and kyma/sonar: accepted unknown, never guessed (D9)
    kb2 = load_kb()
    assert kb2.match_model("abliterated-model") is None
    assert kb2.match_model("sonar") is None
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    supp = kb_drift.json.load(open("scripts/kb_drift_aliases.json"))
    uncovered = ["abliteration/abliterated-model", "abliteration/abliterated-model-large",
                 "abliteration/abliterated-model-large-flash",
                 "abliteration/abliterated-model-large-v2", "kyma/sonar"]
    actionable, _ = kb_drift.split_residue(uncovered, supp["residue"])
    assert actionable == []


def test_wave9_drift_suffix_walk_covers_catalogs():
    # every wave-9 upstream id resolves: soniox via the speech tier-2 default,
    # the rest via the suffix walk against new and pre-existing family patterns
    kb2 = load_kb()
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    ids = ([(f"soniox/{m}", "soniox") for m in (
                "stt-async-v4", "stt-async-v5", "stt-rt-preview", "stt-rt-preview-v2",
                "stt-rt-v3", "stt-rt-v3-preview", "stt-rt-v4", "stt-rt-v5")]
           + [(f"eu_jev/{m}", "eu_jev") for m in ("eu-jeff-1.0.0", "eu-jeff-latest")]
           + [(f"zerogpu/{m}", "zerogpu") for m in (
                "LFM2.5-1.2B-Instruct", "LFM2.5-1.2B-Thinking", "deepseek-v4.1-flash",
                "glm-5.3-flash", "gpt-4.1-mini", "gpt-5.4-nano", "gpt-5.6-luna",
                "gpt-6-luna", "gpt-oss-120b", "llama-3.1-8b-instruct-fast",
                "llama-3.2-3b-instruct-fast", "qwen3-30b-a3b-fp8", "qwen3.6-35b-a3b")]
           + [("baseten/decision-models/baseten-joey-2b-latest", "baseten")]
           + [(f"aiand/{m}", "aiand") for m in (
                "deepseek-ai/deepseek-v4-flash", "deepseek-ai/deepseek-v4-pro",
                "deepseek-ai/deepseek-v4.1-flash", "google/gemma-4-31b-it",
                "moonshotai/kimi-k2.7-code", "moonshotai/kimi-k3",
                "motif-technologies/motif-3", "openai/gpt-oss-120b", "qwen/qwen3.6-27b",
                "qwen/qwen3.8-27b", "zai-org/glm-5.2", "zai-org/glm-5.3",
                "zai-org/glm-5.3-flash")]
           + [(f"refuseless/{m}", "refuseless") for m in (
                "deepseek-v4.1-flash-abliterated", "deepseek-v4.1-flash-fast",
                "glm-5.3-abliterated", "glm-5.3-flash-abliterated", "minimax-m3.1-flash")]
           + [(f"bigmodel/{m}", "bigmodel") for m in ("glm-5.3", "glm-5.3-flash",
                                                       "glm-5.3-flashx")]
           + [(f"clf_ai_gateway/{m}", "clf_ai_gateway") for m in (
                "deepseek-v4-flash", "deepseek-v4-pro", "deepseek-v4.1-flash",
                "glm-4.7-flash", "glm-5.2", "glm-5.3", "glm-5.3-flash", "kimi-k2.6",
                "kimi-k2.7-code", "qwen3.8-27b")]
           + [(f"streamlake/{m}", "streamlake") for m in (
                "DeepSeek-V3", "DeepSeek-V4-Pro-0813", "GLM-5.3", "GLM-5.3-Flash",
                "Kimi-K2-Instruct-0905", "deepseek-r1", "deepseek-v3.1",
                "deepseek-v4-flash", "deepseek-v4-flash-0731", "deepseek-v4-pro",
                "deepseek-v4.1-flash-1017", "deepseek-v4.1-flash-260910", "glm-5",
                "glm-5.1", "glm-5.2", "kimi-k2.6", "kimi-k2.7-code", "mimo-v2.6-flash",
                "mimo-v2.6-pro", "minimax-m2.5", "minimax-m3", "qwen3.5-397b-a17b",
                "qwen3.6-27b", "qwen3.6-35b-a3b", "qwen3.8-2.4t-a95b", "qwen3.8-27b")]
           + [("kyma/sonar-pro", "kyma")])  # suffix walk → pre-existing Perplexity pattern
    assert kb_drift.model_coverage_gap(ids, kb2) == []


# --- November 2026 drift resolution, wave 10 -------------------------------------

def test_wave10_providers_resolve():
    # empiriolabs aggregator (us), hostinger_router aggregator (eu), wally (us)
    kb2 = load_kb()
    cases = [
        ("api.empiriolabs.ai", "empiriolabs", "us", "us"),
        ("router.hostinger.com", "hostinger_router", "eu", "eu"),
        ("inference.runanywhere.ai", "wally", "us", "us"),
    ]
    for host, pid, juris, sov in cases:
        m = kb2.match_endpoint(host)
        assert m is not None and m[0] == pid and m[2] == juris, host
        assert kb2.default_sovereignty(pid) == sov, pid
    assert kb2.category("empiriolabs") == "aggregator"
    assert kb2.category("hostinger_router") == "aggregator"


def test_wave10_reseller_perplexity_resolves_qualified():
    kb2 = load_kb()
    for mid in ("empiriolabs/perplexity-sonar-pro",
                "empiriolabs/perplexity-advanced-deep-research"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "us" and got[2] == "Perplexity", mid


def test_wave10_dash_anchors_beside_dot_anchors():
    # reseller dash-normalized forms resolve; pre-existing dot anchors unchanged (D4)
    kb2 = load_kb()
    for mid in ("seed-2-0-pro", "seed-2-1-turbo"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn" and got[2] == "ByteDance", mid
    for mid in ("step-3-5-flash", "step-3-5-flash-2603", "step-3-7-flash"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn" and got[2] == "StepFun", mid
    got = kb2.match_model("seed-2.0-pro")
    assert got is not None and got[1] == "cn" and got[2] == "ByteDance"


def test_wave10_cn_families_and_fugu_resolve():
    kb2 = load_kb()
    got = kb2.match_model("stepaudio-2-5-chat")
    assert got is not None and got[1] == "cn" and got[2] == "StepFun"
    got = kb2.match_model("tongyi-embedding-vision-flash")
    assert got is not None and got[1] == "cn" and got[2] == "Alibaba"
    got = kb2.match_model("skylark-embedding-vision")
    assert got is not None and got[1] == "cn" and got[2] == "ByteDance"
    for mid in ("fugu-max", "fugu-ultra-v2-0"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "jp" and got[2] == "Sakana AI", mid


def test_wave10_inherit_base_labels():
    kb2 = load_kb()
    got = kb2.match_model("aplomb-1")
    assert got is not None and got[1] == "cn"
    assert got[2] == "Alibaba (EmpirioLabs post-train)"
    for mid in ("jina-reranker-m0", "jina-reranker-v3.5"):
        got = kb2.match_model(mid)
        assert got is not None and got[1] == "cn", mid
        assert got[2] == "Alibaba (Jina AI post-train)", mid
    # the jina-bert-based line stays under the unchanged eu default (D6)
    assert kb2.default_provenance("jina_ai") == "eu"


def test_wave10_us_labs_resolve():
    kb2 = load_kb()
    got = kb2.match_model("grok4.6")
    assert got is not None and got[1] == "us" and got[2] == "xAI"
    got = kb2.match_model("ripple-65b-preview")
    assert got is not None and got[1] == "us" and got[2] == "Ricursive Intelligence"
    got = kb2.match_model("rnj-1-instruct")
    assert got is not None and got[1] == "us" and got[2] == "Essential AI"


def test_wave10_guarded_stems_stay_unknown():
    # no bare seed/step/skylark/ripple/perplexity- stems (D4, D5)
    kb2 = load_kb()
    for mid in ("seed-9", "step-up-7b", "skylark-7b", "ripple-effect-3b",
                "perplexity-clone"):
        assert kb2.match_model(mid) is None, mid


def test_wave10_multivendor_providers_no_tier2_default():
    kb2 = load_kb()
    for pid in ("empiriolabs", "hostinger_router", "wally"):
        assert kb2.default_provenance(pid) == "unknown", pid


def test_wave10_glimpse_stays_residue():
    # Elorian's base is undisclosed: accept unknown, never guess (D8)
    kb2 = load_kb()
    assert kb2.match_model("glimpse-1.0") is None
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    supp = kb_drift.json.load(open("scripts/kb_drift_aliases.json"))
    actionable, _ = kb_drift.split_residue(
        ["together_ai/elorian-labs/glimpse-1.0"], supp["residue"])
    assert actionable == []


def test_wave10_drift_suffix_walk_covers_catalogs():
    # the full empiriolabs catalog and the remaining wave-10 ids all cover
    kb2 = load_kb()
    import sys
    sys.path.insert(0, "scripts")
    import kb_drift
    em = ("aplomb-1", "fugu-max", "fugu-ultra-v1-0", "fugu-ultra-v1-1",
          "fugu-ultra-v2-0", "perplexity-advanced-deep-research",
          "perplexity-deep-research", "perplexity-pro-search", "perplexity-sonar",
          "perplexity-sonar-pro", "perplexity-sonar-reasoning-pro", "seed-2-0-code",
          "seed-2-0-lite", "seed-2-0-mini", "seed-2-0-pro", "seed-2-1-turbo",
          "skylark-embedding-vision", "step-3-5-flash", "step-3-5-flash-2603",
          "step-3-7-flash", "stepaudio-2-5-chat", "stepaudio-3-chat",
          "tongyi-embedding-vision-flash", "tongyi-embedding-vision-plus")
    ids = ([(f"empiriolabs/{m}", "empiriolabs") for m in em]
           + [("jina-reranker-m0", "jina_ai"), ("jina-reranker-v3.5", "jina_ai"),
              ("gmi/xai/grok4.6", "gmi"),
              ("gmi/gmicloud/Ripple-65B-Preview", "gmi"),
              ("together_ai/ricursive-ai/Ripple-65B-Preview", "together_ai"),
              ("together_ai/essentialai/rnj-1-instruct", "together_ai")])
    assert kb_drift.model_coverage_gap(ids, kb2) == []


# --- November 2026 drift resolution, wave 11 -------------------------------------

_WAVE11_MODEL_GROUPS = (
    ("replicate/alibaba/", ("wan-3", "wan-3-prime"), "cn", "Alibaba (Wan-AI)"),
    ("replicate/wan-video/", (
        "wan-2.2-s2v", "wan-2.5-i2v", "wan-2.5-i2v-fast", "wan-2.5-t2v",
        "wan-2.5-t2v-fast", "wan-2.6-i2v", "wan-2.6-t2v", "wan-2.7-i2v",
        "wan-2.7-image", "wan-2.7-image-pro", "wan-2.7-r2v", "wan-2.7-t2v",
        "wan-2.7-videoedit"), "cn", "Alibaba (Wan-AI)"),
    ("replicate/wavespeedai/", (
        "wan-2.1-i2v-480p", "wan-2.1-i2v-720p", "wan-2.1-t2v-480p",
        "wan-2.1-t2v-720p"), "cn", "Alibaba (Wan-AI)"),
    ("replicate/bria/", ("fibo", "fibo-edit", "image-3.2", "expand-image", "remove-background"),
     "il", "Bria AI"),
    ("replicate/elevenlabs/", ("flash-v2.5", "turbo-v2.5", "v2-multilingual", "v3"),
     "us", "ElevenLabs"),
    ("replicate/heygen/", ("avatar-iv", "avatar-v"), "us", "HeyGen"),
    ("replicate/ideogram-ai/", (
        "ideogram-v2", "ideogram-v2-turbo", "ideogram-v2a", "ideogram-v2a-turbo",
        "ideogram-v3-balanced", "ideogram-v3-quality", "ideogram-v3-turbo",
        "ideogram-v4-balanced", "ideogram-v4-quality"), "ca", "Ideogram AI"),
    ("replicate/inworld/", ("realtime-tts-1.5-max", "realtime-tts-1.5-mini", "realtime-tts-2"),
     "us", "Inworld AI"),
    ("replicate/kwaivgi/", ("kling-v2.1-master", "kling-v2.5-turbo-pro"), "cn", "Kuaishou"),
    ("replicate/lightricks/", (
        "ltx-2-distilled", "ltx-2-fast", "ltx-2-pro", "ltx-2.3-fast", "ltx-2.3-pro",
        "ltx-2.5-fast"), "il", "Lightricks"),
    ("replicate/luma/", ("photon", "photon-flash"), "us", "Luma AI"),
    ("replicate/nightmareai/", ("real-esrgan",), "cn",
     "Tencent ARC Lab / Chinese Academy of Sciences"),
    ("replicate/perceptron-ai-inc/", ("isaac-0.1",), "cn",
     "Alibaba (Perceptron AI post-train; Google SigLIP2 vision)"),
    ("openrouter/perceptron/", ("isaac-0.1",), "cn",
     "Alibaba (Perceptron AI post-train; Google SigLIP2 vision)"),
    ("replicate/playht/", ("play-dialog",), "us", "PlayAI (formerly PlayHT)"),
    ("replicate/prunaai/", ("flux-fast", "flux-kontext-fast"), "eu",
     "Black Forest Labs (Pruna AI optimized)"),
    ("replicate/prunaai/", ("hidream-l1-fast",), "cn", "HiDream.ai (Pruna AI optimized)"),
    ("replicate/prunaai/", ("p-video-animate", "p-video-avatar", "p-video-replace"), "il",
     "Lightricks (LTX-2; Pruna AI endpoint)"),
    ("replicate/prunaai/", ("wan-2.2-image",), "cn", "Alibaba (Wan-AI; Pruna AI optimized)"),
    ("replicate/quiverai/", (
        "arrow-1.1", "arrow-1.1-max", "arrow-1.1-max-vectorize", "arrow-1.1-vectorize"),
     "ca", "QuiverAI"),
    ("replicate/recraft-ai/", (
        "recraft-20b", "recraft-20b-svg", "recraft-v3", "recraft-v3-svg", "recraft-v4",
        "recraft-v4-pro", "recraft-v4-pro-svg", "recraft-v4-styles-pro",
        "recraft-v4-styles-pro-svg", "recraft-v4-svg", "recraft-v4.1", "recraft-v4.1-pro",
        "recraft-v4.1-pro-svg", "recraft-v4.1-svg", "recraft-v4.1-utility",
        "recraft-v4.1-utility-pro"), "us", "Recraft"),
    ("replicate/resemble-ai/", ("chatterbox", "chatterbox-pro", "chatterbox-turbo"),
     "us", "Resemble AI"),
    ("replicate/sync/", ("lipsync-2", "lipsync-2-pro", "react-1"), "us", "Sync Labs"),
    ("vercel_ai_gateway/typesafe-ai/", ("jev",), "us", "TypeSafe AI"),
)

_WAVE11_RESIDUE_GROUPS = (
    ("webiq/", ("search",)),
    ("nace/", ("drex-max", "drex-max-v1.1")),
    ("replicate/bria/", (
        "eraser", "generate-background", "genfill", "increase-resolution", "product-cutout",
        "product-packshot", "product-shadow", "video-erase-object", "video-increase-resolution",
        "video-remove-background")),
    ("replicate/datalab-to/", ("ocr",)),
    ("replicate/decart/", ("lucy-edit-2",)),
    ("replicate/easel/", ("ai-avatars",)),
    ("replicate/elevenlabs/", ("dubbing",)),
    ("replicate/flux-kontext-apps/", (
        "cartoonify", "change-haircut", "depth-of-field", "face-to-many-kontext", "filters",
        "iconic-locations", "impossible-scenarios", "multi-image-kontext-max",
        "multi-image-kontext-pro", "multi-image-list", "portrait-series", "professional-headshot",
        "restore-image", "restyle-video-frame", "text-removal")),
    ("replicate/heygen/", ("lipsync-precision", "lipsync-speed", "video-agent")),
    ("replicate/ideogram-ai/", ("layerize",)),
    ("replicate/intelligent-utilities/", ("html-to-image",)),
    ("replicate/kwaivgi/", ("kling-lip-sync",)),
    ("replicate/lightricks/", ("audio-to-video", "ltx-2-retake")),
    ("replicate/luma/", ("reframe-video",)),
    ("replicate/philz1337x/", ("clarity-pro-upscaler",)),
    ("replicate/pixverse/", ("lipsync",)),
    ("replicate/prunaai/", (
        "p-image", "p-image-edit", "p-image-edit-lora", "p-image-lora",
        "p-video-2-pro-avatar", "p-video-2-pro-replace")),
    ("replicate/recraft-ai/", (
        "recraft-creative-upscale", "recraft-crisp-upscale", "recraft-remove-background",
        "recraft-vectorize")),
    ("replicate/retro-diffusion/", ("rd-animation",)),
    ("replicate/veed/", ("fabric-1.0",)),
)


def test_wave11_webiq_service_and_sdk_families():
    kb2 = load_kb()
    assert kb2.match_endpoint("api.microsoft.ai/v3/search/web") == (
        "webiq", "api.microsoft.ai", "unknown")
    assert kb2.category("webiq") == "service"
    assert kb2.default_sovereignty("webiq") == "us"
    assert kb2.default_provenance("webiq") == "unknown"
    assert "webiq" not in kb2.provenance_defaults
    assert kb2.match_sdk("webiq") == "webiq"
    assert kb2.match_npm("@microsoft/webiq") == "webiq"
    assert kb2.match_jvm("com.microsoft.webiq") == "webiq"
    assert kb2.match_dotnet("Microsoft.WebIQ") == "webiq"
    for src, suffix in (("import webiq\n", ".py"),
                        ('import { WebIQ } from "@microsoft/webiq";\n', ".ts"),
                        ("import com.microsoft.webiq.WebIQClient;\n", ".java"),
                        ("using Microsoft.WebIQ;\n", ".cs")):
        ds = _scan_file(src, suffix)
        assert len(ds) == 1 and ds[0].provider_id == "webiq", suffix
        assert (ds[0].jurisdiction, ds[0].sovereignty, ds[0].provenance) == (
            "unknown", "us", "unknown"), suffix


def test_wave11_all_cached_provenance_ids_match_directly():
    kb2 = load_kb()
    ids = [prefix + suffix for prefix, suffixes, _bloc, _org in _WAVE11_MODEL_GROUPS
           for suffix in suffixes]
    assert len(ids) == len(set(ids)) == 90
    for prefix, suffixes, bloc, org in _WAVE11_MODEL_GROUPS:
        for suffix in suffixes:
            mid = prefix + suffix
            assert kb2.match_model(mid) == (mid, bloc, org), mid


def test_wave11_replicate_passthrough_equivalence_and_owner_guards():
    kb2 = load_kb()
    replicated = [prefix + suffix for prefix, suffixes, _bloc, _org in _WAVE11_MODEL_GROUPS
                  for suffix in suffixes if prefix.startswith("replicate/")]
    assert len(replicated) == 88
    for qualified in replicated:
        owner = qualified.removeprefix("replicate/")
        hosted = kb2.match_model(qualified)
        direct = kb2.match_model(owner)
        assert hosted is not None and direct is not None, qualified
        assert hosted[1:] == direct[1:], qualified
    assert "replicate" not in kb2.provenance_defaults
    for mid in ("community/recraft-v3", "replicate/community/recraft-v3",
                "replicate/community/wan-3", "replicate/community/isaac-0.1",
                "replicate/community/chatterbox", "replicate/community/real-esrgan"):
        assert kb2.match_model(mid) is None, mid


def test_wave11_additional_positive_forms_and_isaac_override():
    kb2 = load_kb()
    cases = (
        ("omni-moderation-csam-2026-11-17", "us", "OpenAI"),
        ("typesafe-ai/jev-1.14.0", "us", "TypeSafe AI"),
        ("wan-3", "cn", "Alibaba (Wan-AI)"),
        ("kling-v2.5-turbo-pro", "cn", "Kuaishou"),
        ("perceptronai/isaac-0.1", "cn",
         "Alibaba (Perceptron AI post-train; Google SigLIP2 vision)"),
        ("perceptron/isaac-0.1", "cn",
         "Alibaba (Perceptron AI post-train; Google SigLIP2 vision)"),
        ("isaac-0.1", "cn", "Alibaba (Perceptron AI post-train; Google SigLIP2 vision)"),
        ("lipsync-2-pro", "us", "Sync Labs"),
        ("react-1", "us", "Sync Labs"),
        ("nace-ai/drex-max-v1", "cn", "Alibaba (Nace Drex post-train)"),
    )
    for mid, bloc, org in cases:
        assert kb2.match_model(mid) == (mid, bloc, org), mid
    other = kb2.match_model("openrouter/perceptron/perceptron-mk1")
    assert other is not None and other[1:] == ("us", "Perceptron AI")


def test_wave11_guarded_stems_tools_and_future_versions_stay_unknown():
    kb2 = load_kb()
    for mid in ("omni-moderation-csam", "replicate/community/jev", "wan-9",
                "replicate/wan-video/wan-9", "replicate/wavespeedai/wan-2.2-i2v",
                "replicate/bria/eraser", "replicate/elevenlabs/dubbing",
                "replicate/heygen/video-agent", "replicate/ideogram-ai/layerize",
                "replicate/inworld/realtime-tts", "klingon-9",
                "replicate/kwaivgi/kling-lip-sync", "replicate/lightricks/ltx-9", "ltx-2-fast",
                "replicate/luma/photography", "photon", "replicate/community/real-esrgan",
                "isaac-0.2", "play-dialog", "replicate/prunaai/p-image",
                "replicate/quiverai/arrow-2", "arrow-1.1", "recraft-v4",
                "replicate/recraft-ai/recraft-vectorize", "replicate/community/chatterbox",
                "react-2", "lipsync-3"):
        assert kb2.match_model(mid) is None, mid


def test_wave11_all_cached_residue_ids_have_no_direct_match():
    kb2 = load_kb()
    ids = [prefix + suffix for prefix, suffixes in _WAVE11_RESIDUE_GROUPS for suffix in suffixes]
    assert len(ids) == len(set(ids)) == 55
    for mid in ids:
        assert kb2.match_model(mid) is None, mid


def test_wave11_drift_coverage_and_exact_residue_leave_nothing_actionable():
    kb2 = load_kb()
    kd = _drift()
    models = [(prefix + suffix, "vercel_ai_gateway" if prefix.startswith("vercel_ai_gateway/")
              else "openrouter" if prefix.startswith("openrouter/") else "replicate")
              for prefix, suffixes, _bloc, _org in _WAVE11_MODEL_GROUPS for suffix in suffixes]
    residue_upstream = [(prefix + suffix, "webiq" if prefix == "webiq/"
                        else "nace" if prefix == "nace/" else "replicate")
                        for prefix, suffixes in _WAVE11_RESIDUE_GROUPS for suffix in suffixes]
    assert len(models) == 90 and len(residue_upstream) == 55
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    uncovered = kd.model_coverage_gap(models + residue_upstream, kb2)
    assert uncovered == sorted(mid for mid, _provider in residue_upstream)
    actionable, classed = kd.split_residue(uncovered, residue)
    assert actionable == [] and sum(count for _reason, count in classed) == 55

    future_upstream = [(mid + "-future", provider) for mid, provider in residue_upstream]
    future_uncovered = kd.model_coverage_gap(future_upstream, kb2)
    assert future_uncovered == sorted(mid for mid, _provider in future_upstream)
    future_actionable, _ = kd.split_residue(future_uncovered, residue)
    assert future_actionable == future_uncovered
    for mid in ("nace/drex-v1.0", "nace/drex-latest", "nace/drex-v1.5"):
        assert kb2.match_model(mid) is None
        assert kd.split_residue([mid], residue)[0] == []
        assert kd.split_residue([mid + "-future"], residue)[0] == [mid + "-future"]


def test_wave11_mcp_added_launchers_and_images_resolve():
    cases = [
        ({"command": "uvx", "args": ["mcp-server-sqlite"]}, "local"),
        ({"command": "docker", "args": ["run", "-i", "--rm", "mcp/sqlite"]}, "local"),
        *(({"command": binary}, "local") for binary in (
            "mcp-server-filesystem", "mcp-server-memory", "mcp-server-everything",
            "mcp-server-sequential-thinking", "mcp-server-postgres")),
        ({"command": "npx", "args": ["-y", "@brave/brave-search-mcp-server"]}, "brave_search"),
        ({"command": "brave-search-mcp-server"}, "brave_search"),
        ({"command": "docker", "args": ["run", "-i", "--rm", "mcp/brave-search"]}, "brave_search"),
        ({"command": "docker", "args": ["run", "-i", "--rm", "docker.io/mcp/brave-search"]},
         "brave_search"),
        ({"command": "notion-mcp-server"}, "notion"),
        ({"command": "docker", "args": ["run", "-i", "--rm", "mcp/notion"]}, "notion"),
        ({"command": "sentry"}, "sentry"),
        ({"command": "sentry-mcp"}, "sentry"),
    ]
    for entry, pid in cases:
        ds = _mcp_scan(_srv(entry))
        assert len(ds) == 1 and ds[0].kind == "mcp_server", entry
        assert ds[0].provider_id == pid, entry
    invalid = "@modelcontextprotocol/server-sqlite"
    assert invalid not in kb.mcp_servers
    assert not {"mcp-server-fetch", "mcp-server-git", "mcp-server-time"} & set(kb.mcp_servers)
    d = _mcp_scan(_srv({"command": "npx", "args": [invalid]}))[0]
    assert (d.provider_id, d.jurisdiction) == ("custom_endpoint", "unknown")


# --- policy-loading-fixes (audit follow-ups) --------------------------------------

def test_bloc_vocabulary_parity():
    # policy.py duplicates the KB vocabularies to avoid a circular import; the pair
    # must never drift (wave-9's vn bloc reached the KB but not policy validation)
    from borderlint.policy import _SOVEREIGNTY_BLOCS as ps, _PROVENANCE_BLOCS as pp
    from borderlint.kb import _SOVEREIGNTY_BLOCS as ks, _PROVENANCE_BLOCS as kp
    assert ps == ks
    assert pp == kp


def test_vn_sovereignty_policy_accepted(tmp_path):
    from borderlint.policy import evaluate, load_policy
    polf = tmp_path / "pol.json"
    import json as _json
    polf.write_text(_json.dumps({"classifications": {"x": ["hk"]},
                                 "sovereignty": {"classifications": {"x": ["vn"]}}}))
    pol = load_policy(str(polf))
    d = Detection("clf_ai_gateway", "endpoint_reference", "api.clfaigateway.dev",
                  "x.py", 1, "hk", sovereignty="vn")
    f = evaluate([d], pol, "x", kb)
    assert f[0].severity == "ok"


def test_bad_policy_files_exit_cleanly(tmp_path, capsys):
    from borderlint import cli
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    invalid = tmp_path / "invalid.json"
    import json as _json
    invalid.write_text(_json.dumps({"classifications": {"x": ["hk"]},
                                    "sovereignty": {"classifications": {"x": ["zz"]}}}))
    null_root = tmp_path / "null.json"
    null_root.write_text("null")
    list_root = tmp_path / "list.json"
    list_root.write_text("[]")
    cases = [(tmp_path / "missing.json", "No such file"),
             (bad, "error:"),
             (invalid, "invalid sovereignty bloc 'zz'"),
             (null_root, "JSON object"),
             (list_root, "JSON object")]
    for pol, expected in cases:
        rc = cli.main(["scan", str(tmp_path), "-p", str(pol), "-c", "x"])
        err = capsys.readouterr().err
        assert rc == 2, pol
        assert "Traceback" not in err, pol
        lines = [ln for ln in err.strip().splitlines() if ln]
        assert len(lines) == 1 and lines[0].startswith("error:"), (pol, err)
        assert expected in err, (pol, err)


def test_envelope_git_hardened(monkeypatch):
    # the evidence envelope's git call uses the same neutralised posture as _git_tag
    import subprocess
    from types import SimpleNamespace
    from borderlint import cli
    calls = []

    def fake_run(cmd, **kw):
        calls.append((cmd, kw))
        return SimpleNamespace(stdout="abc123\n", returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    cli._envelope(SimpleNamespace(path=".", policy=None, classification=None), kb)
    cmd, kw = calls[0]
    assert "-c" in cmd and "core.fsmonitor=false" in cmd
    assert "core.hooksPath=/dev/null" in cmd
    assert kw["env"]["GIT_OPTIONAL_LOCKS"] == "0"


# --- AI observability detection (A6) --------------------------------------------

def test_observability_sdk_inventory_and_defaults():
    langfuse_npm = [
        "@langfuse/tracing", "@langfuse/otel", "@langfuse/openai", "@langfuse/langchain",
        "@langfuse/vercel-ai-sdk", "langfuse", "langfuse-core", "langfuse-node",
        "langfuse-langchain", "langfuse-vercel",
    ]
    assert kb.by_id["langfuse"]["sdks"] == ["langfuse"]
    assert kb.by_id["langfuse"]["npm"] == langfuse_npm
    assert kb.by_id["langsmith"]["sdks"] == ["langsmith"]
    assert kb.by_id["langsmith"]["npm"] == ["langsmith"]
    assert kb.by_id["langsmith"]["jvm"] == ["com.langchain.smith"]
    assert not kb.by_id["langfuse"].get("dotnet")
    assert not kb.by_id["langsmith"].get("dotnet")

    for module, pid in (("langfuse", "langfuse"), ("langsmith", "langsmith")):
        ds = _scan_file(f"import {module}\n")
        assert len(ds) == 1
        d = ds[0]
        assert (d.provider_id, d.kind, d.jurisdiction, d.sovereignty, d.provenance) == (
            pid, "sdk_import", "unknown", "unknown", "unknown")
        assert d.model is None and kb.category(pid) == "observability"
        assert kb.default_provenance(pid) == "unknown"

    for package in langfuse_npm + ["langsmith"]:
        pid = "langsmith" if package == "langsmith" else "langfuse"
        ds = _scan_file(f'import {{ trace }} from "{package}";\n', ".ts")
        assert len(ds) == 1, package
        assert (ds[0].provider_id, ds[0].kind, ds[0].jurisdiction, ds[0].sovereignty,
                ds[0].provenance) == (pid, "sdk_import", "unknown", "unknown", "unknown"), package

    ds = _scan_file("import com.langchain.smith.client.LangsmithClient;\n", ".java")
    assert len(ds) == 1
    assert (ds[0].provider_id, ds[0].kind, ds[0].jurisdiction, ds[0].sovereignty,
            ds[0].provenance) == ("langsmith", "sdk_import", "unknown", "unknown", "unknown")


def test_observability_rejects_unlisted_langfuse_scope_packages():
    for package in ("@langfuse/client", "@langfuse/core", "@langfuse/browser",
                    "@langfuse/future-tracing-package"):
        assert _scan_file(f'import {{ thing }} from "{package}";\n', ".ts") == [], package


def test_observability_all_hosted_hosts_resolve_exact_countries():
    cases = [
        ("cloud.langfuse.com", "langfuse", "ie"),
        ("us.cloud.langfuse.com", "langfuse", "us"),
        ("hipaa.cloud.langfuse.com", "langfuse", "us"),
        ("jp.cloud.langfuse.com", "langfuse", "jp"),
        ("api.smith.langchain.com", "langsmith", "us"),
        ("eu.api.smith.langchain.com", "langsmith", "nl"),
        ("apac.api.smith.langchain.com", "langsmith", "au"),
        ("aws.api.smith.langchain.com", "langsmith", "us"),
        ("azure.api.smith.langchain.com", "langsmith", "us"),
        ("us-central1.p.api.smith.langchain.com", "langsmith", "us"),
        ("europe-west4.p.api.smith.langchain.com", "langsmith", "nl"),
        ("australia-southeast1.p.api.smith.langchain.com", "langsmith", "au"),
    ]
    for pid in ("langfuse", "langsmith"):
        assert set(kb.by_id[pid]["endpoints"]) == {h for h, p, _j in cases if p == pid}
    for host, pid, jurisdiction in cases:
        hit = kb.match_endpoint(host)
        assert hit == (pid, host, jurisdiction), host  # longest host wins, including private connectivity
        key = "LANGFUSE_BASE_URL" if pid == "langfuse" else "LANGSMITH_ENDPOINT"
        ds = _scan_file(f"{key}=https://{host}/traces\n", ".env")
        assert len(ds) == 1, host  # no generic endpoint duplicate
        d = ds[0]
        assert (d.kind, d.provider_id, d.jurisdiction, d.sovereignty, d.provenance) == (
            "observability_endpoint", pid, jurisdiction, "us", "unknown"), host
        assert d.evidence == f"{key} -> {host}"
        assert kb.category(d.provider_id) == "observability"


def test_observability_explicit_keys_are_exact_and_case_sensitive():
    from borderlint.detect import _OBSERVABILITY_KEYS
    keys = {
        "LANGFUSE_BASE_URL", "LANGFUSE_HOST", "LANGFUSE_BASEURL", "LANGFUSE_OTEL_HOST",
        "LANGSMITH_ENDPOINT", "LANGCHAIN_ENDPOINT",
    }
    assert _OBSERVABILITY_KEYS == keys
    for key in keys:
        ds = _scan_file(f"{key}=https://traces.internal.example/path\n", ".env")
        assert len(ds) == 1, key
        assert (ds[0].kind, ds[0].provider_id, ds[0].jurisdiction, ds[0].sovereignty) == (
            "observability_endpoint", "custom_endpoint", "unknown", "unknown"), key
        assert ds[0].evidence == f"{key} -> traces.internal.example"

    variants = (
        "langfuseBaseUrl", "langsmith_endpoint", "LANGFUSE_base_URL", "langfuse_base_url",
        "LANGSMITH_endpoint", "langchainEndpoint", "LANGCHAIN_endpoint", "LANGFUSE_HOSTNAME",
    )
    for key in variants:
        assert not any(d.kind == "observability_endpoint" for d in _scan_file(
            f"{key}=https://traces.internal.example/path\n", ".env")), key


def test_observability_custom_loopback_runtime_and_idna_destinations():
    d = _scan_file("LANGFUSE_HOST=https://traces.internal.example/api\n", ".env")[0]
    assert (d.provider_id, d.jurisdiction, d.sovereignty) == ("custom_endpoint", "unknown", "unknown")

    d = _scan_file("LANGSMITH_ENDPOINT=http://localhost:3000/traces\n", ".env")[0]
    assert (d.provider_id, d.jurisdiction, d.sovereignty) == ("local", "local", "local")

    runtime_cases = [
        ("LANGFUSE_HOST=${LANGFUSE_RUNTIME_HOST}\n", ".env"),
        ("LANGFUSE_HOST={{LANGFUSE_RUNTIME_HOST}}\n", ".env"),
        ("LANGFUSE_HOST=$LANGFUSE_RUNTIME_HOST\n", ".env"),
        ("LANGSMITH_ENDPOINT: process.env.LANGSMITH_RUNTIME_HOST\n", ".ts"),
        ('LANGSMITH_ENDPOINT = os.environ.get("LANGSMITH_RUNTIME_HOST")\n', ".py"),
    ]
    for src, suffix in runtime_cases:
        ds = _scan_file(src, suffix)
        assert len(ds) == 1, src
        assert (ds[0].kind, ds[0].provider_id, ds[0].jurisdiction, ds[0].sovereignty) == (
            "observability_endpoint", "custom_endpoint", "unknown", "unknown"), src
        assert ds[0].evidence.endswith(" -> runtime-resolved")

    ds = _scan_file("LANGFUSE_HOST=https://traces.例え.テスト/path\n", ".env")
    assert len(ds) == 1 and ds[0].provider_id == "custom_endpoint"
    assert ds[0].evidence == "LANGFUSE_HOST -> traces.xn--r8jz45g.xn--zckzah"


def test_observability_evidence_is_sanitized():
    sources = [
        "LANGSMITH_ENDPOINT=https://user:secret@traces.internal.example/sse?token=query-secret#fragment "
        "Authorization: header-secret\n",
        *(f"LANGSMITH_ENDPOINT=https://traces.internal.example{sep}AUTHORIZATION=header-secret\n"
          for sep in (";", "&", "`")),
    ]
    for src in sources:
        ds = _scan_file(src, ".env")
        assert len(ds) == 1
        assert ds[0].evidence == "LANGSMITH_ENDPOINT -> traces.internal.example"
        for leaked in ("user", "secret", "/sse", "query", "fragment", "Authorization", "AUTHORIZATION"):
            assert leaked not in ds[0].evidence


def test_observability_comments_and_generic_telemetry_negatives():
    cases = [
        ("# LANGSMITH_ENDPOINT=https://traces.internal.example/path\n", ".env"),
        ('// LANGSMITH_ENDPOINT: "https://traces.internal.example/path"\n', ".ts"),
        ('/* comment\nLANGSMITH_ENDPOINT: "https://traces.internal.example/path"\n*/\n', ".ts"),
        ("OTEL_EXPORTER_OTLP_ENDPOINT=https://telemetry.internal.example/v1/traces\n", ".env"),
        ("LANGSMITH_TRACING=true\nLANGSMITH_API_KEY=secret\n", ".env"),
        ("LANGFUSE_TRACING=true\nLANGFUSE_PUBLIC_KEY=secret\n", ".env"),
        ("LANGSMITH_URL=https://traces.internal.example/path\n", ".env"),
        ("TELEMETRY_DESTINATION=https://traces.internal.example/path\n", ".env"),
        ('fetch("https://traces.internal.example/path")\n', ".ts"),
        ("LANGSMITH_ENDPOINT=not-a-host\n", ".env"),
        ("LANGSMITH_ENDPOINT=./relative/path\n", ".env"),
    ]
    for src, suffix in cases:
        assert not any(d.kind == "observability_endpoint" for d in _scan_file(src, suffix)), src

    src = ("# LANGSMITH_ENDPOINT=https://comment.internal.example/path\n"
           "LANGSMITH_ENDPOINT=https://traces.internal.example/path\n")
    ds = _scan_file(src, ".yaml")
    assert len(ds) == 1 and ds[0].line == 2
    assert ds[0].evidence == "LANGSMITH_ENDPOINT -> traces.internal.example"


def test_observability_duplicate_precedence_is_declaration_scoped():
    src = ('LANGFUSE_BASE_URL: "https://cloud.langfuse.com/api"; '
           'LANGSMITH_ENDPOINT: "https://traces.internal.example/api";\n')
    ds = _scan_file(src, ".ts")
    assert len(ds) == 2 and all(d.kind == "observability_endpoint" for d in ds)

    src = ('LANGSMITH_ENDPOINT: "https://eu.api.smith.langchain.com/traces"; '
           'const other = "https://api.openai.com/v1";\n')
    ds = _scan_file(src, ".ts")
    assert {(d.kind, d.provider_id) for d in ds} == {
        ("observability_endpoint", "langsmith"), ("endpoint_reference", "openai")}

    for value in ("https://eu.api.smith.langchain.com/traces",
                  "https://eu.api.smith.langchain.com/${PATH}"):
        src = (f'LANGSMITH_ENDPOINT: "{value}"; '
               'const other = "https://eu.api.smith.langchain.com/other";\n')
        ds = _scan_file(src, ".ts")
        assert len(ds) == 2
        assert {d.kind for d in ds} == {"observability_endpoint", "endpoint_reference"}
        assert next(d for d in ds if d.kind == "endpoint_reference").provider_id == "langsmith"

    src = ('"🐍" * 30; LANGFUSE_HOST = "https://cloud.langfuse.com/api"; '
           'other = "https://api.openai.com/v1"\n')
    ds = _scan_file(src)
    assert len(ds) == 2 and {d.kind for d in ds} == {"observability_endpoint", "endpoint_reference"}
    assert {d.provider_id for d in ds} == {"langfuse", "openai"}


def test_observability_model_binding_and_tier2_defaults_excluded(monkeypatch):
    for src, kind in (
        ('import langfuse\nMODEL = "gpt-4o"\n', "sdk_import"),
        ('LANGSMITH_ENDPOINT = "https://traces.internal.example/api"\nMODEL = "gpt-4o"\n',
         "observability_endpoint"),
        ('LANGSMITH_ENDPOINT = "https://eu.api.smith.langchain.com"\nMODEL = "gpt-4o"\n',
         "observability_endpoint"),
    ):
        ds = _scan_file(src)
        obs = next(d for d in ds if d.kind == kind)
        ref = next(d for d in ds if d.kind == "model_reference")
        assert obs.provenance == "unknown" and obs.model is None
        assert ref.model == "gpt-4o" and ref.provenance == "us"

    ds = _scan_file('import openai\nimport langfuse\n'
                    'LANGSMITH_ENDPOINT = "https://traces.internal.example/api"\n'
                    'MODEL = "gpt-4o"\n')
    provider = next(d for d in ds if d.provider_id == "openai")
    assert provider.model == "gpt-4o" and provider.provenance == "us"
    assert not any(d.kind == "model_reference" for d in ds)
    for d in ds:
        if d.provider_id == "langfuse" or d.kind == "observability_endpoint":
            assert d.model is None and d.provenance == "unknown"

    monkeypatch.setitem(kb.provenance_defaults, "langfuse", "us")
    monkeypatch.setitem(kb.provenance_defaults, "langsmith", "us")
    for src in ("import langfuse\n", "import langsmith\n",
                "LANGSMITH_ENDPOINT=https://api.openai.com\n"):
        ds = _scan_file(src, ".env" if src.startswith("LANGSMITH") else ".py")
        assert all(d.provenance == "unknown" for d in ds)


def test_observability_policy_waivers_and_exit_codes(tmp_path, capsys):
    from borderlint import cli
    cases = [
        ("allowed", "LANGSMITH_ENDPOINT=https://api.smith.langchain.com\n", ["us"], "warn", "ok", 0),
        ("disallowed", "LANGSMITH_ENDPOINT=https://api.smith.langchain.com\n", ["hk"], "warn", "fail", 1),
        ("unknown-warn", "LANGSMITH_ENDPOINT=https://traces.internal.example/api\n", ["hk"], "warn", "warn", 0),
        ("unknown-fail", "LANGSMITH_ENDPOINT=https://traces.internal.example/api\n", ["hk"], "fail", "fail", 1),
        ("local", "LANGFUSE_HOST=http://localhost:3000\n", ["hk"], "fail", "ok", 0),
        ("waiver", "LANGSMITH_ENDPOINT=https://api.smith.langchain.com # borderlint: allow approved SEC-7\n",
         ["hk"], "warn", "waived", 0),
    ]
    for name, declaration, allow, on_unknown, severity, expected_rc in cases:
        root = tmp_path / name
        root.mkdir()
        (root / ".env").write_text(declaration)
        polf = root / "policy.json"
        polf.write_text(json.dumps({"classifications": {"customer-pii": allow}, "on_unknown": on_unknown}))
        rc = cli.main(["scan", str(root), "-p", str(polf), "-c", "customer-pii", "-f", "json"])
        findings = json.loads(capsys.readouterr().out)["findings"]
        assert rc == expected_rc and len(findings) == 1, name
        assert findings[0]["kind"] == "observability_endpoint" and findings[0]["severity"] == severity, name
        if name in ("allowed", "disallowed", "waiver"):
            assert findings[0]["category"] == "observability"
        if name in ("disallowed", "waiver"):
            assert "residency" in findings[0]["reasons"]
        if name.startswith("unknown"):
            assert "unknown" in findings[0]["reasons"]
        if name == "waiver":
            assert findings[0]["waiver"] == "approved SEC-7"


def test_observability_existing_renderers_and_schemas_end_to_end(tmp_path, capsys):
    from borderlint import cli
    (tmp_path / ".env").write_text(
        "LANGSMITH_ENDPOINT=https://user:secret@api.smith.langchain.com/traces?token=query-secret#fragment\n")
    polf = tmp_path / "policy.json"
    polf.write_text(json.dumps({"classifications": {"customer-pii": ["us"]}, "on_unknown": "fail"}))
    for fmt in ("text", "json", "sarif", "sbom", "evidence", "html", "mermaid", "badge"):
        rc = cli.main(["scan", str(tmp_path), "-p", str(polf), "-c", "customer-pii", "-f", fmt])
        out = capsys.readouterr().out
        assert rc == 0, fmt
        for leaked in ("user:secret", "query-secret", "fragment", "/traces"):
            assert leaked not in out, (fmt, leaked)
        if fmt in ("json", "sarif", "sbom", "badge"):
            json.loads(out)
        if fmt == "text":
            assert "LangSmith (observability)" in out
        elif fmt == "json":
            finding = json.loads(out)["findings"][0]
            assert finding["kind"] == "observability_endpoint"
            assert finding["category"] == "observability"
            assert finding["evidence"] == "LANGSMITH_ENDPOINT -> api.smith.langchain.com"
            assert set(finding) == {
                "provider", "name", "category", "jurisdiction", "sovereignty", "provenance",
                "model", "model_org", "severity", "reasons", "kind", "evidence", "file",
                "line", "waiver",
            }
        elif fmt == "sarif":
            doc = json.loads(out)
            assert doc["version"] == "2.1.0" and len(doc["runs"][0]["results"]) == 1
        elif fmt == "sbom":
            doc = json.loads(out)
            assert set(doc) == {"schema", "borderlint", "kb_updated", "components"}
            assert doc["schema"] == "borderlint.ai-dataflow-sbom/1"
            component = doc["components"][0]
            assert component["category"] == "observability"
            assert component["sites"][0]["kind"] == "observability_endpoint"
            assert set(component) == {
                "provider", "name", "category", "jurisdictions", "sovereignties",
                "provenances", "sites",
            }
        elif fmt in ("evidence", "html"):
            assert "LangSmith (observability)" in out
            arrow = "&gt;" if fmt == "html" else ">"
            assert f"LANGSMITH_ENDPOINT -{arrow} api.smith.langchain.com" in out
        elif fmt == "mermaid":
            assert "LangSmith" in out
        elif fmt == "badge":
            assert set(json.loads(out)) == {"schemaVersion", "label", "message", "color"}


def test_observability_kb_notes_and_drift_exemptions():
    assert kb.updated == "2026-12-27" and kb.sovereignty_updated == "2026-12-27"
    lf = kb.by_id["langfuse"]
    assert "Postgres backups" in lf["note"] and "DPA" in lf["note"]
    assert "ClickHouse" in lf["sovereignty_override_note"]
    assert "Langfuse GmbH" in lf["sovereignty_override_note"]
    ls = kb.by_id["langsmith"]
    assert "Authentication/authorization" in ls["note"] and "billing" in ls["note"]
    assert "LangChain Inc." in ls["sovereignty_override_note"]
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        shipped = json.load(fh)
    assert "JVM/.NET" in shipped["sdk_exempt"]["langfuse"]
    assert ".NET" in shipped["sdk_exempt"]["langsmith"]
    assert "com.langchain.smith" in shipped["sdk_exempt"]["langsmith"]


def test_loopback_sovereignty_requires_host_boundaries_for_a6_and_a7():
    for key, kind in (("LANGSMITH_ENDPOINT", "observability_endpoint"),
                      ("MCP_SERVER_URL", "agent_tool_endpoint")):
        for host in ("localhost.evil.example", "127.0.0.1.evil.example"):
            ds = _scan_file(f"{key}=https://{host}/traces\n", ".env")
            assert len(ds) == 1 and ds[0].kind == kind
            assert (ds[0].provider_id, ds[0].jurisdiction, ds[0].sovereignty) == (
                "custom_endpoint", "unknown", "unknown"), (key, host)

        for host in ("localhost", "127.0.0.1", "0.0.0.0", "[::1]", "tracing.localhost"):
            ds = _scan_file(f"{key}=http://{host}:3000/traces\n", ".env")
            assert len(ds) == 1 and ds[0].kind == kind
            assert (ds[0].provider_id, ds[0].jurisdiction, ds[0].sovereignty) == (
                "local", "local", "local"), (key, host)


def test_declared_endpoints_nested_compose_environment_a6_and_a7():
    src = ("services:\n"
           "  app:\n"
           "    environment:\n"
           "      LANGFUSE_BASE_URL: http://langfuse-web:3000\n"
           "      MCP_SERVER_URL: http://mcp-web:8080/sse\n")
    ds = _scan_file(src, "docker-compose.yml")
    assert len(ds) == 2
    by_kind = {d.kind: d for d in ds}
    assert by_kind["observability_endpoint"].line == 4
    assert by_kind["observability_endpoint"].evidence == "LANGFUSE_BASE_URL -> langfuse-web"
    assert by_kind["agent_tool_endpoint"].line == 5
    assert by_kind["agent_tool_endpoint"].evidence == "MCP_SERVER_URL -> mcp-web"


def test_observability_indexed_environment_assignments_single_and_double_quotes():
    for quote in ("'", '"'):
        src = (f"os.environ[{quote}LANGFUSE_BASE_URL{quote}] = "
               f"{quote}https://user:secret@cloud.langfuse.com/traces?token=query-secret{quote}\n")
        ds = _scan_file(src)
        assert len(ds) == 1, quote
        assert ds[0].kind == "observability_endpoint"
        assert ds[0].provider_id == "langfuse" and ds[0].jurisdiction == "ie"
        assert ds[0].evidence == "LANGFUSE_BASE_URL -> cloud.langfuse.com"

    src = 'os.environ["langfuse_base_url"] = "https://traces.internal.example"\n'
    assert not any(d.kind == "observability_endpoint" for d in _scan_file(src))


def test_jvm_import_line_ignores_package_and_blank_lines():
    src = ("package example.observability\n"
           "\n"
           "import com.langchain.smith.client.LangsmithClient\n"
           "\n"
           "class App\n")
    ds = _scan_file(src, ".kt")
    assert len(ds) == 1
    assert ds[0].provider_id == "langsmith" and ds[0].kind == "sdk_import"
    assert ds[0].line == 3


def test_observability_indexed_environment_runtime_value_single_and_double_quotes():
    for quote in ("'", '"'):
        src = (f"os.environ[{quote}LANGSMITH_ENDPOINT{quote}] = "
               f"os.environ[{quote}RUNTIME_ENDPOINT{quote}]\n")
        ds = _scan_file(src)
        assert len(ds) == 1, quote
        d = ds[0]
        assert d.kind == "observability_endpoint"
        assert (d.provider_id, d.jurisdiction, d.sovereignty) == (
            "custom_endpoint", "unknown", "unknown")
        assert d.evidence == "LANGSMITH_ENDPOINT -> runtime-resolved"


# --- November 2026 drift resolution, wave 12 -----------------------------------

def test_wave12_provider_sdk_host_and_sovereignty_resolution():
    entries = {
        "gnani": ("speech", "unknown", "in", ["gnani", "livekit.plugins.gnani", "pipecat_gnani"]),
        "gradium": ("speech", "unknown", "eu", ["gradium"]),
        "resetdata": ("inference", "au", "au", []),
        "vispark": ("inference", "in", "in", []),
    }
    for pid, (category, residency, sovereignty, sdks) in entries.items():
        entry = kb.by_id[pid]
        assert kb.category(pid) == category
        assert entry["jurisdiction"] == residency
        assert entry["sdks"] == sdks
        assert kb.default_sovereignty(pid) == sovereignty
        assert kb.default_provenance(pid) == ("in" if pid == "vispark" else "unknown")
    for pid in ("resetdata", "vispark"):
        assert all(not kb.by_id[pid].get(field) for field in ("sdks", "npm", "jvm", "dotnet"))

    src = ("import gnani\nfrom livekit.plugins.gnani import STT\n"
           "import pipecat_gnani\nimport gradium\n")
    sdk_hits = _resolve_sovereignty(_scan_py("wave12.py", src, kb), kb)
    assert {(d.provider_id, d.jurisdiction, d.sovereignty) for d in sdk_hits} == {
        ("gnani", "unknown", "in"), ("gradium", "unknown", "eu")}

    hosts = {
        "api.vachana.ai": ("gnani", "unknown", "in"),
        "api.gradium.ai": ("gradium", "unknown", "eu"),
        "eu.api.gradium.ai": ("gradium", "eu", "eu"),
        "us.api.gradium.ai": ("gradium", "us", "eu"),
        "api.resetdata.ai": ("resetdata", "au", "au"),
        "api.lab.vispark.in": ("vispark", "in", "in"),
        "api.vispark.in": ("vispark", "in", "in"),
        "token-plan-cn.xiaomimimo.com": ("xiaomi_mimo", "cn", "cn"),
        "token-plan-sgp.xiaomimimo.com": ("xiaomi_mimo", "sg", "cn"),
        "token-plan-ams.xiaomimimo.com": ("xiaomi_mimo", "eu", "cn"),
        "api.z.ai": ("zhipu", "sg", "cn"),
    }
    src = "".join(f'HOST_{i} = "https://{host}/v1"\n' for i, host in enumerate(hosts))
    hits = _resolve_sovereignty(_scan_py("wave12.py", src, kb), kb)
    assert len(hits) == len(hosts)
    for detection in hits:
        assert (detection.provider_id, detection.jurisdiction, detection.sovereignty) == hosts[detection.evidence]
    assert "Singapore governing law and SIAC arbitration" in kb.by_id["zhipu"]["note"]
    assert "does not establish a different legal entity" in kb.by_id["zhipu"]["note"]


_WAVE12_MODEL_CASES = [
    ("gnani/prisma-v2.5", "in", "Gnani AI"),
    ("gnani/prisma-v3.0", "in", "Gnani AI"),
    ("prisma-v2.5", "in", "Gnani AI"),
    ("prisma-v3.0", "in", "Gnani AI"),
    ("gradium/gradium-tts-202602", "eu", "Gradium"),
    ("gradium/gradium-tts-beta", "eu", "Gradium"),
    ("gradium/default", "eu", "Gradium"),
    ("gradium-tts-202602", "eu", "Gradium"),
    ("gradium-tts-beta", "eu", "Gradium"),
    ("vispark/vision-small", "in", "Vispark"),
    ("vispark/vision-medium", "in", "Vispark"),
    ("vispark/vision-large", "in", "Vispark"),
    ("jina-embeddings-v5-text-small", "cn", "Alibaba (Jina AI post-train)"),
    ("jina-embeddings-v5-text-small-retrieval", "cn", "Alibaba (Jina AI post-train)"),
    ("jina-embeddings-v5-text-nano", "eu", "EuroBERT collaboration (Jina AI post-train)"),
    ("jina-embeddings-v5-text-nano-retrieval", "eu", "EuroBERT collaboration (Jina AI post-train)"),
    ("jina-embeddings-v5-omni-small", "cn", "Alibaba (Jina AI post-train; Qwen vision/audio encoders)"),
    ("jina-embeddings-v5-omni-small-retrieval", "cn", "Alibaba (Jina AI post-train; Qwen vision/audio encoders)"),
    ("jina-embeddings-v5-omni-nano", "eu", "EuroBERT collaboration (Jina AI post-train; Alibaba Qwen vision/audio encoders)"),
    ("jina-embeddings-v5-omni-nano-retrieval", "eu", "EuroBERT collaboration (Jina AI post-train; Alibaba Qwen vision/audio encoders)"),
    ("tiny-aya-earth", "ca", "Cohere"),
    ("tiny-aya-fire", "ca", "Cohere"),
    ("tiny-aya-global", "ca", "Cohere"),
    ("tiny-aya-water", "ca", "Cohere"),
    ("CohereLabs/tiny-aya-global", "ca", "Cohere"),
    ("cohere_chat/tiny-aya-water", "ca", "Cohere"),
    ("ca.amazon.nova-lite-v1:0", "us", "Amazon"),
    ("ca.anthropic.claude-haiku-5-5", "us", "Anthropic"),
    ("ca.anthropic.claude-sonnet-5-5", "us", "Anthropic"),
    ("amazon.nova-lite-v1:0", "us", "Amazon"),
    ("anthropic.claude-haiku-5-5", "us", "Anthropic"),
    ("anthropic.claude-sonnet-5-5", "us", "Anthropic"),
    ("openrouter/respan/span-01", "us", "Respan (Keywords AI Inc.)"),
    ("openrouter/respan/span-01-lite", "us", "Respan (Keywords AI Inc.)"),
    ("openrouter/respan/span-01-lite:free", "us", "Respan (Keywords AI Inc.)"),
    ("respan/span-01", "us", "Respan (Keywords AI Inc.)"),
    ("respan/span-01-lite", "us", "Respan (Keywords AI Inc.)"),
    ("baseten/decision-models/baseten-bison-latest", "us", "Google (Base Labs post-train)"),
    ("baseten/decision-models/baseten-groundhog-latest", "us", "Google (Base Labs post-train)"),
    ("baselabs/bison-1", "us", "Google (Base Labs post-train)"),
    ("baselabs/groundhog-1", "us", "Google (Base Labs post-train)"),
    ("together_ai/ideogram/ideogram-3.0", "ca", "Ideogram AI"),
    ("together_ai/ideogram/ideogram-4.0", "ca", "Ideogram AI"),
    ("ideogram/ideogram-3.0", "ca", "Ideogram AI"),
    ("ideogram/ideogram-4.0", "ca", "Ideogram AI"),
    ("together_ai/RunDiffusion/Juggernaut-pro-flux", "eu", "Black Forest Labs (RunDiffusion tune)"),
    ("together_ai/RunDiffusion/Juggernaut-lightning-flux", "eu", "Black Forest Labs (RunDiffusion tune)"),
    ("rundiffusion/juggernaut-pro-flux", "eu", "Black Forest Labs (RunDiffusion tune)"),
    ("rundiffusion/juggernaut-lightning-flux", "eu", "Black Forest Labs (RunDiffusion tune)"),
    ("north-mini-code-1.0", "ca", "Cohere / Cohere Labs"),
    ("cohere_chat/north-mini-code-1.0", "ca", "Cohere / Cohere Labs"),
    ("coherelabs/north-mini-code-1.0", "ca", "Cohere / Cohere Labs"),
    ("north-small-translate-1.0", "ca", "Cohere (Command A+ base)"),
    ("cohere_chat/north-small-translate-1.0", "ca", "Cohere (Command A+ base)"),
    ("coherelabs/north-small-translate-1.0", "ca", "Cohere (Command A+ base)"),
    ("sarvam/sarvam-105b", "in", "Sarvam AI"),
    ("sarvam/sarvam-105b-conversations", "in", "Sarvam AI"),
    ("sarvam-105b", "in", "Sarvam AI"),
    ("sarvamai/sarvam-105b", "in", "Sarvam AI"),
    ("together_ai/cartesia/sonic", "us", "Cartesia"),
    ("together_ai/cartesia/sonic-3", "us", "Cartesia"),
    ("cartesia/sonic", "us", "Cartesia"),
    ("openrouter/liquid/d1", "us", "Liquid AI"),
    ("liquid/d1", "us", "Liquid AI"),
    ("nvidia_nim/adept/fuyu-8b", "us", "Adept AI"),
    ("adept/fuyu-8b", "us", "Adept AI"),
    ("fuyu-8b", "us", "Adept AI"),
    ("gemini/genie-4", "us", "Google"),
    ("genie-4", "us", "Google"),
    ("openrouter/jaredpalmer/kev-4b", "cn", "Alibaba (Jared Palmer Kev LoRA/pointer head)"),
    ("jaredpalmer/kev-4b", "cn", "Alibaba (Jared Palmer Kev LoRA/pointer head)"),
    ("kev-4b", "cn", "Alibaba (Jared Palmer Kev LoRA/pointer head)"),
    ("together_ai/hexgrad/Kokoro-82M", "us", "Columbia University (hexgrad/@rzvzn Kokoro fine-tune)"),
    ("hexgrad/kokoro-82m", "us", "Columbia University (hexgrad/@rzvzn Kokoro fine-tune)"),
    ("kokoro-82m", "us", "Columbia University (hexgrad/@rzvzn Kokoro fine-tune)"),
    ("openrouter/togethercomputer/tev1-4b-experimental", "cn", "Alibaba (Together AI supervised fine-tune)"),
    ("tev1-4b-experimental", "cn", "Alibaba (Together AI supervised fine-tune)"),
    ("together/tev1-4b-experimental", "cn", "Alibaba (Together AI supervised fine-tune)"),
    ("together_ai/together/tev1-4b-experimental", "cn", "Alibaba (Together AI supervised fine-tune)"),
    ("togethercomputer/tev1-4b-experimental", "cn", "Alibaba (Together AI supervised fine-tune)"),
    ("nvidia_nim/zyphra/zamba2-7b-instruct", "us", "Zyphra"),
    ("zyphra/zamba2-7b-instruct", "us", "Zyphra"),
    ("zamba2-7b-instruct", "us", "Zyphra"),
]


@pytest.mark.parametrize("model_id,bloc,org", _WAVE12_MODEL_CASES)
def test_wave12_direct_model_provenance(model_id, bloc, org):
    assert kb.match_model(model_id) == (model_id, bloc, org)


def test_wave12_generic_future_and_namespace_near_misses_stay_unknown():
    near_misses = (
        "prisma", "prisma-v4.0", "gnani/prisma-v4.0",
        "default", "gradium-tts-202701", "gradium/gradium-tts-202701",
        "vision-small", "vispark/", "vispark/visionary",
        "jina-embeddings-v5-text-medium", "jina-embeddings-v6-text-small",
        "span-01", "openrouter/respan/span-02",
        "ideogram/ideogram-5.0", "together_ai/ideogram/ideogram-5.0",
        "north-star-1.0", "north-mini-code-2.0", "sonic", "d1",
        "genie-3", "genie-5", "zamba-7b",
    )
    for model_id in near_misses:
        assert kb.match_model(model_id) is None, model_id
    assert kb.match_model("databricks/genie-4") == (
        "databricks/genie-4", "us", "Databricks"
    )


def test_wave12_geo_ca_boundaries_do_not_imply_canadian_provenance():
    for model_id in ("ca", "ca-central-1", "ca.unknown.model"):
        assert kb.match_model(model_id) is None, model_id
    assert "ca." in kb.provenance_passthrough


def test_wave12_exact_pruna_residue_does_not_hide_future_variants():
    current = "together_ai/prunaai/p-image-ideogram"
    future = current + "-v2"
    assert kb.match_model(current) is None and kb.match_model(future) is None
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    assert current in residue and future not in residue
    assert "together_ai/prunaai/" not in residue


def test_wave12_broad_together_us_fallback_is_removed():
    for model_id in ("together/unknown-future-model", "together_ai/together/unknown-future-model"):
        assert kb.match_model(model_id) is None, model_id


def test_wave12_refreshed_data_practices_have_current_provider_citations():
    source_prefixes = {
        "openai": ("https://developers.openai.com/", "https://openai.com/"),
        "anthropic": ("https://www.anthropic.com/",),
        "google_gemini": ("https://aistudio.google.com/", "https://business.safety.google/"),
        "azure_openai": ("https://learn.microsoft.com/", "https://aka.ms/"),
        "azure_foundry": ("https://learn.microsoft.com/", "https://aka.ms/"),
        "aws_bedrock": ("https://docs.aws.amazon.com/", "https://aws.amazon.com/"),
        "deepseek": ("https://cdn.deepseek.com/",),
        "moonshot": ("https://platform.kimi.ai/",),
        "alibaba_dashscope": ("https://www.alibabacloud.com/",),
        "tencent_hunyuan": ("https://www.tencentcloud.com/",),
        "zhipu": ("https://docs.bigmodel.cn/", "https://docs.z.ai/"),
        "github_copilot": ("https://github.com/", "https://docs.github.com/"),
        "meta_llama": ("https://dev.meta.ai/", "https://www.meta.com/"),
        "nvidia_nim": ("https://assets.ngc.nvidia.com/",),
        "xiaomi_mimo": ("https://privacy.mi.com/", "https://mimo.mi.com/"),
        "vertex_ai": ("https://cloud.google.com/", "https://docs.cloud.google.com/"),
    }
    dp = _dp()
    for pid, prefixes in source_prefixes.items():
        entry = dp[pid]
        assert entry["reviewed"] == "2026-11-23", pid
        for fact in ("training_default", "retention", "enterprise_tier"):
            if entry[fact] is not None:
                citation = entry["citations"][fact]
                assert citation["retrieved"] == "2026-11-23", (pid, fact)
                assert citation["url"].startswith(prefixes), (pid, fact, citation["url"])
                assert citation["locator"], (pid, fact)
        if entry["subprocessors"] is not None:
            assert entry["subprocessors"]["retrieved"] == "2026-11-23", pid
            assert entry["subprocessors"]["url"].startswith(prefixes), pid
            assert entry["subprocessors"]["locator"], pid

    null_fields = {
        "anthropic": ("retention", "enterprise_tier"),
        "alibaba_dashscope": ("subprocessors",),
        "deepseek": ("subprocessors",),
        "moonshot": ("subprocessors",),
        "tencent_hunyuan": ("subprocessors", "enterprise_tier"),
        "zhipu": ("enterprise_tier",),
        "github_copilot": ("subprocessors",),
        "nvidia_nim": ("subprocessors",),
        "xiaomi_mimo": ("subprocessors",),
        "vertex_ai": ("subprocessors", "enterprise_tier"),
    }
    for pid, fields in null_fields.items():
        for field in fields:
            assert dp[pid][field] is None, (pid, field)

    deepseek = dp["deepseek"]
    assert deepseek["training_default"] == "opt-out"
    assert "People's Republic of China" in deepseek["retention"]
    assert "No fixed retention window" in deepseek["retention"]
    assert "No self-serve API opt-out mechanism" in deepseek["enterprise_tier"]


def test_wave12_kb_and_regulator_review_dates_and_defaults():
    assert kb.provenance_updated == "2027-01-02"
    with open("borderlint/data/data_practices.json", encoding="utf-8") as fh:
        assert json.load(fh)["updated"] == "2026-11-23"
    with open("borderlint/data/regulator_profiles.json", encoding="utf-8") as fh:
        assert json.load(fh)["updated"] == "2026-12-16"

    profiles = _rp()
    hkma = profiles["hkma"]
    assert hkma["citation"] == {
        "url": "https://brdr.hkma.gov.hk/eng/doc-ldg/docId/20261015-2-EN",
        "retrieved": "2026-11-23",
    }
    assert hkma["reviewed"] == "2026-11-23"
    assert all(allow == ["hk"] for allow in hkma["defaults"].values())
    assert "not a regulatory localisation mandate" in hkma["notes"]
    assert "PIPC" not in hkma["notes"] and "Sandbox" not in hkma["notes"]

    mas = profiles["mas"]
    assert mas["citation"]["url"].endswith("/2024/artificial-intelligence-model-risk-management")
    assert mas["citation"]["retrieved"] == "2026-11-23" and mas["reviewed"] == "2026-11-23"
    assert all(allow == ["sg"] for allow in mas["defaults"].values())
    assert "07 Oct 2027" in mas["notes"] and "07 Oct 2028" in mas["notes"]
    assert "complement rather than supersede" in mas["notes"]


# --- December 2026 drift resolution, wave 13 -----------------------------------

def test_wave13_provider_route_aliases():
    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        suppression = json.load(fh)
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        provider_doc = json.load(fh)

    aliases = suppression["aliases"]
    assert aliases["huawei_maas"] == "huawei_modelarts"
    assert aliases["perplexity_orchestrator"] == "perplexity"
    known = kd.known_providers(provider_doc)
    assert kd.coverage_gap(
        {"huawei_maas", "perplexity_orchestrator", "newvendor"}, known, suppression
    ) == ["newvendor"]
    ids = [p["id"] for p in provider_doc["providers"]]
    assert "huawei_maas" not in ids and "perplexity_orchestrator" not in ids
    assert provider_doc["updated"] == "2026-12-27"
    note = kb.by_id["perplexity"]["note"]
    assert "multi-vendor Orchestrator" in note and "remain unknown" in note


def test_wave13_residue_is_bounded():
    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    current = [
        "nace/parse-low", "nace/parse-medium", "nace/parse-high",
        "perplexity/search", "perplexity/preset/fast-search",
        "perplexity/preset/advanced-deep-research", "perplexity/auto",
        "perplexity_orchestrator/perplexity/auto",
        "replicate/prunaai/p-video-2-pro-lipsync",
    ]
    actionable, classed = kd.split_residue(current, residue)
    assert actionable == []
    assert sum(count for _reason, count in classed) == len(current)
    assert kb.match_model(current[-1]) is None

    future = [
        "nace/parse-ultra", "perplexity/search-v2", "perplexity/auto-v2",
        "perplexity_orchestrator/perplexity/auto-v2",
        "replicate/prunaai/p-video-2-pro-lipsync-v2",
    ]
    assert kd.split_residue(future, residue)[0] == future
    assert kd.split_residue(["perplexity/preset/future-search"], residue)[0] == []
    for generic in ("parse", "search", "preset", "auto", "nace/parse-"):
        assert generic not in residue


def test_wave13_perplexity_default_and_broad_route_removed():
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    assert "perplexity/" not in provenance["patterns"]
    assert "perplexity" not in provenance["provider_defaults"]
    assert provenance["patterns"]["openrouter/perplexity/"] == {
        "org": "Perplexity", "bloc": "us"
    }
    assert kb.default_provenance("perplexity") == "unknown"

    for model_id in (
        "openrouter/perplexity/sonar", "perplexity/sonar",
        "perplexity/sonar-medium-chat", "sonar-pro", "pplx-decider-latest",
        "perplexity/pplx-decider-latest", "perplexity/perplexity/sonar",
    ):
        assert kb.match_model(model_id) == (model_id, "us", "Perplexity")

    for model_id in (
        "perplexity/perplexity/future-model", "perplexity/search",
        "perplexity/preset/fast-search", "perplexity/auto",
        "perplexity_orchestrator/perplexity/auto", "sonar", "sonarqube",
    ):
        assert kb.match_model(model_id) is None, model_id


_WAVE13_ANTHROPIC_MODELS = (
    "anthropic/claude-fable-5", "anthropic/claude-fable-5-1",
    "anthropic/claude-fable-5-2", "anthropic/claude-haiku-4-5",
    "anthropic/claude-haiku-5-5", "anthropic/claude-opus-4-5",
    "anthropic/claude-opus-4-6", "anthropic/claude-opus-4-7",
    "anthropic/claude-opus-4-8", "anthropic/claude-opus-5",
    "anthropic/claude-opus-5-5", "anthropic/claude-sonnet-4-5",
    "anthropic/claude-sonnet-4-6", "anthropic/claude-sonnet-5",
    "anthropic/claude-sonnet-5-5",
)
_WAVE13_OPENAI_MODELS = (
    "openai/gpt-5", "openai/gpt-5-mini", "openai/gpt-5-nano", "openai/gpt-5.1",
    "openai/gpt-5.2", "openai/gpt-5.3-codex", "openai/gpt-5.4",
    "openai/gpt-5.4-mini", "openai/gpt-5.4-nano", "openai/gpt-5.5",
    "openai/gpt-5.6-luna", "openai/gpt-5.6-sol", "openai/gpt-5.6-terra",
    "openai/gpt-6-astra", "openai/gpt-6-luna", "openai/gpt-6-sol",
    "openai/gpt-6.1-sol", "openai/gpt-6.1-terra", "openai/gpt-6.2-astra",
    "openai/gpt-6.2-sol",
)
_WAVE13_GOOGLE_MODELS = (
    "google/gemini-2.5-flash", "google/gemini-2.5-pro",
    "google/gemini-3-flash-preview", "google/gemini-3-pro-preview",
    "google/gemini-3.1-flash-lite", "google/gemini-3.1-pro-preview",
    "google/gemini-3.5-flash", "google/gemini-3.5-flash-lite",
    "google/gemini-3.6-flash", "google/gemini-3.7-flash",
    "google/gemini-3.8-flash", "google/gemini-4-argon",
    "google/gemini-4-carbon", "google/gemini-4-hydrogen",
)
_WAVE13_XAI_MODELS = (
    "xai/grok-4-1-fast-non-reasoning", "xai/grok-4.20-multi-agent",
    "xai/grok-4.20-non-reasoning", "xai/grok-4.20-reasoning", "xai/grok-4.3",
    "xai/grok-4.5", "xai/grok-4.6", "xai/grok-4.7",
)
_WAVE13_DEEPSEEK_MODELS = (
    "perplexity/deepseek-v4-flash-0731", "perplexity/deepseek-v4-pro-0813",
)
_WAVE13_GLM_MODELS = (
    "perplexity/glm-5.2", "perplexity/glm-5.3", "perplexity/glm-5.3-flash",
)
_WAVE13_KIMI_MODELS = ("perplexity/kimi-k2.7-code", "perplexity/kimi-k3")

_WAVE13_PERPLEXITY_MODEL_GROUPS = [
    (_WAVE13_ANTHROPIC_MODELS, "us", "Anthropic"),
    (_WAVE13_OPENAI_MODELS, "us", "OpenAI"),
    (_WAVE13_GOOGLE_MODELS, "us", "Google"),
    (_WAVE13_XAI_MODELS, "us", "xAI"),
    (_WAVE13_DEEPSEEK_MODELS, "cn", "DeepSeek"),
    (_WAVE13_GLM_MODELS, "cn", "Zhipu AI"),
    (_WAVE13_KIMI_MODELS, "cn", "Moonshot AI"),
    (("codellama-34b-instruct", "codellama-70b-instruct", "llama-2-70b-chat",
      "llama-3.1-70b-instruct", "llama-3.1-8b-instruct"), "us", "Meta"),
    (("mistral-7b-instruct", "mixtral-8x7b-instruct"), "eu", "Mistral AI"),
    (("perplexity/nemotron-3-ultra-550b-a55b",
      "perplexity/nemotron-3.5-lightning-30b-a3b",
      "perplexity/nemotron-3.5-super-120b-a12b"), "us", "NVIDIA"),
    (("pplx-70b-chat", "pplx-70b-online", "pplx-7b-chat", "pplx-7b-online",
      "pplx-decider-flash-latest", "pplx-decider-flash-v1.2",
      "pplx-decider-flash-v1.3", "pplx-decider-latest", "pplx-decider-v1-27b",
      "pplx-decider-v1.1-27b", "pplx-decider-v1.2", "pplx-decider-v1.3",
      "pplx-embed-context-v1-0.6b", "pplx-embed-context-v1-4b",
      "pplx-embed-v1-0.6b", "pplx-embed-v1-4b", "pplx-embed-v2-context-0.6b",
      "pplx-embed-v2-context-9b"), "us", "Perplexity"),
    (("perplexity/sonar", "sonar-deep-research", "sonar-medium-chat",
      "sonar-medium-online", "sonar-pro", "sonar-reasoning", "sonar-reasoning-pro",
      "sonar-small-chat", "sonar-small-online"), "us", "Perplexity"),
]
_WAVE13_ORCHESTRATOR_MODEL_GROUPS = [
    (_WAVE13_ANTHROPIC_MODELS, "us", "Anthropic"),
    (_WAVE13_OPENAI_MODELS, "us", "OpenAI"),
    (("google/gemini-3.5-flash", "google/gemini-3.5-flash-lite",
      "google/gemini-3.6-flash", "google/gemini-3.7-flash",
      "google/gemini-3.8-flash"), "us", "Google"),
    (("xai/grok-4.5", "xai/grok-4.6", "xai/grok-4.7"), "us", "xAI"),
    (("perplexity/deepseek-v4-pro-0813",), "cn", "DeepSeek"),
    (("perplexity/glm-5.3", "perplexity/glm-5.3-flash"), "cn", "Zhipu AI"),
    (("perplexity/kimi-k3",), "cn", "Moonshot AI"),
]
_WAVE13_PERPLEXITY_MODEL_CASES = [
    (f"perplexity/{model_id}", bloc, org)
    for model_ids, bloc, org in _WAVE13_PERPLEXITY_MODEL_GROUPS for model_id in model_ids
]
_WAVE13_ORCHESTRATOR_MODEL_CASES = [
    (f"perplexity_orchestrator/{model_id}", bloc, org)
    for model_ids, bloc, org in _WAVE13_ORCHESTRATOR_MODEL_GROUPS for model_id in model_ids
]
assert len(_WAVE13_PERPLEXITY_MODEL_CASES) == 101
assert len(_WAVE13_ORCHESTRATOR_MODEL_CASES) == 47


@pytest.mark.parametrize(
    "model_id,bloc,org", _WAVE13_PERPLEXITY_MODEL_CASES + _WAVE13_ORCHESTRATOR_MODEL_CASES
)
def test_wave13_perplexity_catalog_resolves_by_developer(model_id, bloc, org):
    assert kb.match_model(model_id) == (model_id, bloc, org)


def test_wave13_perplexity_non_model_and_ambiguous_snapshot_ids_stay_unknown():
    for model_id in (
        "perplexity/preset/advanced-deep-research", "perplexity/preset/deep-research",
        "perplexity/preset/fast-search", "perplexity/preset/pro-search",
        "perplexity/search", "sonar",
    ):
        assert kb.match_model(model_id) is None, model_id


_WAVE13_SEEDREAM_MODELS = (
    "seedream-4-0-250828", "seedream-4-5-251128", "seedream-5-0-lite-260128",
    "dola-seedream-5-0-flash-260915", "dola-seedream-5-0-pro-260628",
    "dola-seedream-5-5-261028",
)


@pytest.mark.parametrize("model_id", _WAVE13_SEEDREAM_MODELS)
def test_wave13_bytedance_image_models_resolve(model_id):
    assert kb.match_model(model_id) == (model_id, "cn", "ByteDance")


def test_wave13_bytedance_volcengine_catalog_is_covered():
    kd = _drift()
    models = [(f"volcengine/{model_id}", "volcengine")
              for model_id in _WAVE13_SEEDREAM_MODELS]
    assert kd.model_coverage_gap(models, kb) == []
    assert kb.provenance_updated == "2027-01-02"
    assert kb.default_provenance("volcengine") == "unknown"


def test_wave13_near_misses_generic_stems_and_future_residue():
    for model_id in (
        "seedream", "seedling-1b", "dola-other-model", "dola-seedream",
        "sonarqube", "sonar-scanner", "parse-low", "search", "preset", "auto",
        "nace/parse-low", "nace/parse-medium", "nace/parse-high",
    ):
        assert kb.match_model(model_id) is None, model_id

    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    for pattern in ("seedream", "dola", "parse", "search", "preset", "auto",
                    "perplexity/", "sonar", "sonar-"):
        assert pattern not in provenance["patterns"]
    for provider_id in ("perplexity", "volcengine", "huawei_modelarts", "nace"):
        assert provider_id not in provenance["provider_defaults"]

    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    future = "nace/parse-ultra"
    assert kd.model_coverage_gap([(future, "nace")], kb) == [future]
    assert kd.split_residue([future], residue)[0] == [future]


@pytest.mark.parametrize("model_id,org", [
    ("perplexity/glm-5.3", "Zhipu AI"),
    ("perplexity/glm-5.3-flash", "Zhipu AI"),
    ("perplexity/deepseek-v4-pro-0813", "DeepSeek"),
    ("perplexity/kimi-k3", "Moonshot AI"),
])
def test_wave13_orchestrator_api_form_open_weight_models(model_id, org):
    assert kb.match_model(model_id) == (model_id, "cn", org)


# --- December 2026 drift resolution, wave 14 -----------------------------------


def test_wave14_provider_entries_endpoints_sdks_and_dates():
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        provider_doc = json.load(fh)
    assert provider_doc["updated"] == "2026-12-27"
    assert kb.sovereignty_updated == "2026-12-27"
    assert len(provider_doc["providers"]) == 152

    expected = {
        "lyceum": ("inference", "eu", "eu"),
        "seltz": ("service", "unknown", "us"),
        "zoom_ai": ("speech", "unknown", "us"),
    }
    for pid, (category, residency, sovereignty) in expected.items():
        assert kb.category(pid) == category
        assert kb.default_jurisdiction(pid) == residency
        assert kb.default_sovereignty(pid) == sovereignty

    hosts = {
        "api.lyceum.technology": ("lyceum", "eu", "eu"),
        "api.seltz.ai": ("seltz", "unknown", "us"),
        "api.zoom.us": ("zoom_ai", "unknown", "us"),
    }
    src = "".join(f'HOST_{i} = "https://{host}/v1"\n' for i, host in enumerate(hosts))
    hits = _resolve_sovereignty(_scan_py("wave14.py", src, kb), kb)
    assert len(hits) == len(hosts)
    for detection in hits:
        host = detection.evidence
        assert (detection.provider_id, detection.jurisdiction, detection.sovereignty) == hosts[host]

    py_hits = _scan_py("wave14_sdk.py", "import seltz\n", kb)
    js_hits = _scan_js("wave14_sdk.ts", 'import { Seltz } from "seltz";\n', kb)
    assert [d.provider_id for d in py_hits] == ["seltz"]
    assert [d.provider_id for d in js_hits] == ["seltz"]
    assert not kb.by_id["zoom_ai"]["sdks"] and not kb.by_id["zoom_ai"]["npm"]


_WAVE14_SCRIBE_SUFFIXES = (
    "ar", "de", "en", "en-pro", "es", "fr", "it", "ja", "ko", "multilingual", "pt", "zh",
)
_WAVE14_MODEL_CASES = [
    ("global.amazon.ergo-1.0", "aws_bedrock", "us", "Amazon"),
    ("us.amazon.ergo-1.0", "aws_bedrock", "us", "Amazon"),
    ("gnani/timbre-v2.5", "gnani", "in", "Gnani AI"),
    ("gnani/timbre-v3.0", "gnani", "in", "Gnani AI"),
    ("jina-clip-v2", "jina_ai", "us", "Meta (Jina AI post-train; BAAI EVA02 vision encoder)"),
    ("jina-embeddings-v3", "jina_ai", "us", "Meta (Jina AI post-train)"),
    ("jina-reranker-v3", "jina_ai", "cn", "Alibaba (Jina AI post-train)"),
] + [
    (f"zoom_ai/zoom-scribe-{suffix}", "zoom_ai", "us", "Zoom Communications")
    for suffix in _WAVE14_SCRIBE_SUFFIXES
] + [
    ("zoom_ai/whisper", "zoom_ai", "us", "OpenAI"),
]
_WAVE14_RESIDUE_IDS = [
    "seltz/search", "seltz/search-base", "seltz/search-pro", "zoom_ai/auto",
    "zoom_ai/add-on/diarization", "zoom_ai/add-on/language_detection",
    "zoom_ai/add-on/text_polishing",
]
assert len(_WAVE14_MODEL_CASES) == 20
assert len(_WAVE14_MODEL_CASES) + len(_WAVE14_RESIDUE_IDS) == 27


def _wave14_upstream_match(model_id):
    parts = model_id.split("/")
    for i in range(len(parts)):
        match = kb.match_model("/".join(parts[i:]))
        if match:
            return match
    return None


@pytest.mark.parametrize("model_id,provider_id,bloc,org", _WAVE14_MODEL_CASES)
def test_wave14_actionable_model_ids_resolve(model_id, provider_id, bloc, org):
    kd = _drift()
    assert kd.model_coverage_gap([(model_id, provider_id)], kb) == []
    match = _wave14_upstream_match(model_id)
    assert match is not None and match[1:] == (bloc, org)


def test_wave14_direct_api_model_forms():
    for model_id in ("amazon.ergo-1.0", "timbre-v2.5", "timbre-v3.0"):
        assert kb.match_model(model_id) is not None
    for suffix in _WAVE14_SCRIBE_SUFFIXES:
        model_id = f"zoom-scribe-{suffix}"
        assert kb.match_model(model_id) == (model_id, "us", "Zoom Communications")
    assert kb.match_model("zoom_ai/whisper") == ("zoom_ai/whisper", "us", "OpenAI")


def test_wave14_exact_service_residue_and_future_boundaries():
    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    actionable, classed = kd.split_residue(_WAVE14_RESIDUE_IDS, residue)
    assert actionable == []
    assert sum(count for _reason, count in classed) == len(_WAVE14_RESIDUE_IDS)
    for model_id in _WAVE14_RESIDUE_IDS:
        assert kb.match_model(model_id) is None, model_id

    future = ["seltz/search-ultra", "zoom_ai/auto-v2", "zoom_ai/add-on/translation"]
    assert kd.split_residue(future, residue)[0] == future
    for generic in ("search", "auto", "zoom_ai/add-on/"):
        assert generic not in residue


def test_wave14_lyceum_catalog_uses_existing_patterns_without_default():
    kd = _drift()
    models = [
        "lyceum/z-ai/glm-5.3", "lyceum/z-ai/glm-5.3-instant",
        "lyceum/z-ai/glm-5.3-flash", "lyceum/z-ai/glm-5.3-flash-instant",
        "lyceum/moonshotai/kimi-k3.1-pro", "lyceum/moonshotai/kimi-k2.7-code",
        "lyceum/deepseek/deepseek-v4.1-flash-1017", "lyceum/deepseek/deepseek-v4.1-flash",
        "lyceum/deepseek/deepseek-v4-flash-0731", "lyceum/minimax/minimax-m3.1-flash",
        "lyceum/qwen/qwen3.8-27b", "lyceum/qwen/qwen3.8-27b-instant",
        "lyceum/qwen/qwen3.8-2.4t-a95b", "lyceum/qwen/qwen3-embedding-8b",
    ]
    assert len(models) == 14
    assert kd.model_coverage_gap([(model_id, "lyceum") for model_id in models], kb) == []
    for model_id in models:
        match = _wave14_upstream_match(model_id)
        assert match is not None and match[1] == "cn", model_id

    future = "lyceum/example-org/future-unrecognised-model"
    assert kd.model_coverage_gap([(future, "lyceum")], kb) == [future]
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    assert not any(pattern.startswith("lyceum/") for pattern in provenance["patterns"])
    for pid in ("lyceum", "seltz", "zoom_ai"):
        assert pid not in provenance["provider_defaults"]


def test_wave14_jina_lineage_and_generic_near_misses():
    for model_id in ("jina-reranker-m0", "jina-reranker-v3", "jina-reranker-v3.5"):
        assert kb.match_model(model_id) == (model_id, "cn", "Alibaba (Jina AI post-train)")
    assert kb.default_provenance("jina_ai") == "eu"
    assert kb.provenance_updated == "2027-01-02"

    for model_id in ("whisper", "whispering-pines", "amazon.ergo", "timbre", "zoom-scribe"):
        assert kb.match_model(model_id) is None, model_id
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        patterns = json.load(fh)["patterns"]
    for generic in ("whisper", "search", "auto", "zoom_ai/add-on/"):
        assert generic not in patterns


# --- December 2026 drift resolution, wave 15 -----------------------------------


def test_wave15_amazon_ergo_orchestrator_routes():
    kd = _drift()
    upstream = "perplexity_orchestrator/amazon/ergo-1.0"
    assert kd.model_coverage_gap([(upstream, "perplexity_orchestrator")], kb) == []
    assert kb.match_model("amazon/ergo-1.0") == ("amazon/ergo-1.0", "us", "Amazon")
    for model_id in ("amazon.ergo-1.0", "global.amazon.ergo-1.0", "us.amazon.ergo-1.0"):
        assert kb.match_model(model_id) == (model_id, "us", "Amazon")


def test_wave15_subq_savant_routes():
    kd = _drift()
    upstream = "opencode_go/subq-savant-1.4-free"
    assert kd.model_coverage_gap([(upstream, "opencode_go")], kb) == []
    for model_id in ("subq-savant-1.4", "subq-savant-2.0"):
        assert kb.match_model(model_id) == (model_id, "us", "Subquadratic")
    assert kb.provenance_updated == "2027-01-02"


def test_wave15_boundaries_and_no_new_defaults_or_residue():
    for model_id in ("amazon/ergo", "ergo-1.0", "subq-savant", "subq-snap-1.3"):
        assert kb.match_model(model_id) is None, model_id

    kd = _drift()
    future_snap = "opencode_go/subq-snap-1.3"
    assert kd.model_coverage_gap([(future_snap, "opencode_go")], kb) == [future_snap]
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    for pattern in ("ergo-", "subq", "subq-", "perplexity_orchestrator/amazon/ergo-"):
        assert pattern not in provenance["patterns"]
    for provider_id in ("perplexity", "opencode_go"):
        assert provider_id not in provenance["provider_defaults"]
    assert len(kb.by_id) == 152

    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    for model_id in (
        "perplexity_orchestrator/amazon/ergo-1.0", "opencode_go/subq-savant-1.4-free",
    ):
        assert model_id not in residue


# --- December 2026 drift resolution, wave 16 -----------------------------------


def test_wave16_provider_endpoints_residency_sovereignty_and_counts():
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        provider_doc = json.load(fh)
    assert provider_doc["updated"] == "2026-12-27"
    assert kb.sovereignty_updated == "2026-12-27"
    assert len(provider_doc["providers"]) == len(kb.by_id) == 152

    hosts = {
        "claude.googleapis.com": "anthropic_google_cloud",
        "api.articul8.ai": "bivia",
    }
    paths = {
        "claude.googleapis.com": "/v1/projects/example/locations/global/workspaces/example/invoke/v1/messages",
        "api.articul8.ai": "/bivia/decide",
    }
    src = "".join(f'HOST_{i} = "https://{host}{paths[host]}"\n' for i, host in enumerate(hosts))
    hits = _resolve_sovereignty(_scan_py("wave16.py", src, kb), kb)
    assert len(hits) == len(hosts)
    for detection in hits:
        assert detection.provider_id == hosts[detection.evidence]
        assert detection.jurisdiction == "unknown"
        assert detection.sovereignty == "us"


def test_wave16_sdk_boundaries_and_drift_exemption():
    assert [d.provider_id for d in _scan_py("wave16_sdk.py", "import bivia\n", kb)] == ["bivia"]
    js = _scan_js("wave16_sdk.ts", 'import { Bivia } from "@articul8/bivia";\n', kb)
    assert [d.provider_id for d in js] == ["bivia"]
    assert [d.provider_id for d in _scan_py("wave16_anthropic.py", "import anthropic\n", kb)] == ["anthropic"]
    assert kb.by_id["anthropic_google_cloud"]["sdks"] == []
    assert kb.by_id["anthropic_google_cloud"]["npm"] == []
    assert "claude.googleapis.com" not in kb.by_id["vertex_ai"]["endpoints"]
    assert "aiplatform.googleapis.com" not in kb.by_id["anthropic_google_cloud"]["endpoints"]

    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        suppression = json.load(fh)
    assert "2026-12-21" in suppression["sdk_exempt"]["bivia"]
    assert kd.sdk_coverage_gaps(list(kb.by_id.values()), suppression) == []


_WAVE16_MODEL_CASES = [
    ("bivia/bivia", "bivia", "us", "Articul8 AI"),
    ("bivia/dec-1", "bivia", "us", "Articul8 AI"),
    ("dec-1", "bivia", "us", "Articul8 AI"),
    ("dec-2", "bivia", "us", "Articul8 AI"),
    ("pixverse/pixverse-v7", "replicate", "sg", "PixVerse (AIVORA PTE. LTD.)"),
    ("replicate/pixverse/pixverse-v7", "replicate", "sg", "PixVerse (AIVORA PTE. LTD.)"),
    ("replicate/pixverse/pixverse-v8", "replicate", "sg", "PixVerse (AIVORA PTE. LTD.)"),
]


@pytest.mark.parametrize("model_id,provider_id,bloc,org", _WAVE16_MODEL_CASES)
def test_wave16_bivia_and_pixverse_model_forms(model_id, provider_id, bloc, org):
    kd = _drift()
    assert kd.model_coverage_gap([(model_id, provider_id)], kb) == []
    match = kb.match_model(model_id)
    assert match is not None and match[1:] == (bloc, org)


@pytest.mark.parametrize("model_id", [
    "bivia", "dec", "decision-1", "pixverse-v7", "pixverse/vision-1",
    "replicate/other/pixverse-v7",
])
def test_wave16_model_near_misses_stay_unknown(model_id):
    assert kb.match_model(model_id) is None


def test_wave16_first_party_defaults_and_pattern_boundaries():
    assert kb.default_provenance("anthropic_google_cloud") == "us"
    assert kb.default_provenance("bivia") == "us"
    assert kb.default_provenance("anthropic") == "us"
    assert kb.default_provenance("vertex_ai") == "unknown"
    assert kb.default_provenance("replicate") == "unknown"
    assert kb.default_provenance("zoom_ai") == "unknown"
    assert kb.provenance_updated == "2027-01-02"

    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    for pattern in ("bivia", "pixverse-", "pixverse/pixverse-v"):
        assert (pattern in provenance["patterns"]) == (pattern == "pixverse/pixverse-v")
    assert "replicate" not in provenance["provider_defaults"]
    assert "zoom_ai" not in provenance["provider_defaults"]


def test_wave16_zoom_voice_agent_exact_residue_and_future_boundaries():
    current = ["zoom_ai/voice-agent", "zoom_ai/voice-agent-byol"]
    future = ["zoom_ai/voice-agent-pro", "zoom_ai/voice-agent-byol-v2"]
    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        patterns = json.load(fh)["patterns"]

    assert kd.model_coverage_gap([(mid, "zoom_ai") for mid in current], kb) == current
    actionable, classed = kd.split_residue(current, residue)
    assert actionable == []
    assert sum(count for _reason, count in classed) == len(current)
    assert all("2026-12-21" in residue[mid] for mid in current)
    assert all(kb.match_model(mid) is None for mid in current)

    assert kd.model_coverage_gap([(mid, "zoom_ai") for mid in future], kb) == sorted(future)
    assert kd.split_residue(future, residue)[0] == future
    assert {key for key in residue if "voice-agent" in key} == set(current)
    assert not any("voice-agent" in key or key == "zoom_ai/" for key in patterns)


# --- December 2026 drift resolution, wave 17 -----------------------------------


def test_wave17_standalone_provider_endpoints_residency_and_sovereignty():
    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        provider_doc = json.load(fh)
    assert provider_doc["updated"] == "2026-12-27"
    assert kb.sovereignty_updated == "2026-12-27"

    urls = {
        "https://api.inference.wandb.ai/v1/chat/completions":
            ("coreweave", "unknown", "us"),
        "https://api.cysuo.com/v1/chat/completions": ("cysuo", "unknown", "cn"),
        "https://eevo.io/api/v1/systemone": ("eevo", "unknown", "eu"),
        "https://eu.eevo.io/api/v1/pii/mask": ("eevo", "eu", "eu"),
        "https://oathbreaker.ai/v1/chat/completions": ("oathbreaker", "unknown", "us"),
    }
    src = "".join(f'URL_{i} = "{url}"\n' for i, url in enumerate(urls))
    hits = _resolve_sovereignty(_scan_py("wave17.py", src, kb), kb)
    assert len(hits) == len(urls)
    for detection, url in zip(hits, urls):
        assert (detection.provider_id, detection.jurisdiction, detection.sovereignty) == urls[url]
    assert kb.category("cysuo") == "aggregator"


def test_wave17_route_alias_and_cysuo_sdk_boundary():
    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        suppression = json.load(fh)
    assert suppression["aliases"]["ollama_chat"] == "ollama"
    assert kd.coverage_gap({"ollama_chat"}, kd.known_providers({"providers": list(kb.by_id.values())}), suppression) == []
    assert "ollama_chat" not in kb.by_id
    assert kb.default_jurisdiction("ollama") == "local"
    assert kb.default_sovereignty("ollama") == "local"

    js = _scan_js("wave17_sdk.ts", 'import { Cysuo } from "pi-provider-cysuo";\n', kb)
    assert [d.provider_id for d in js] == ["cysuo"]
    assert kb.by_id["cysuo"]["sdks"] == []
    assert kb.by_id["cysuo"].get("jvm", []) == []
    assert kb.by_id["cysuo"].get("dotnet", []) == []
    assert "2026-12-27" in suppression["sdk_exempt"]["cysuo"]
    assert kd.sdk_coverage_gaps(list(kb.by_id.values()), suppression) == []


def test_wave17_opencode_paths_counts_and_documentation():
    console = "https://opencode.ai/inference/openai/v1/responses"
    go = "https://opencode.ai/inference/go/openai/v1/chat/completions"
    assert kb.match_endpoint(console) == ("opencode", "opencode.ai/inference/", "unknown")
    assert kb.match_endpoint(go) == ("opencode_go", "opencode.ai/inference/go", "unknown")
    for pid in ("opencode", "opencode_go"):
        assert kb.category(pid) == "aggregator"
        assert kb.default_jurisdiction(pid) == "unknown"
        assert kb.default_sovereignty(pid) == "us"
    assert kb.match_endpoint("https://opencode.ai/docs/console/models/") is None
    assert _scan_py("wave17_docs.py", 'DOC = "https://opencode.ai/docs/console/models/"\n', kb) == []

    with open("borderlint/data/providers.json", encoding="utf-8") as fh:
        provider_doc = json.load(fh)
    assert len(provider_doc["providers"]) == len(kb.by_id) == 152
    with open("README.md", encoding="utf-8") as fh:
        readme = fh.read()
    assert "for 152 providers" in readme
    assert "| Providers | 152 bundled providers" in readme
    assert "147 providers" not in readme and "147 bundled providers" not in readme


_WAVE17_CURRENT_MODEL_CASES = [
    *[(f"eevo/eevo-{version}", "eevo", "eu", "Upright")
      for version in ("1", "1.1", "1.2", "1.3", "1.4")],
    ("empiriolabs/unlimited-ocr-2", "empiriolabs", "cn", "Baidu"),
    ("empiriolabs/unlimited-svg", "empiriolabs", "cn", "Baidu"),
    ("oathbreaker/oathbreaker-deepseek-v4.1-flash", "oathbreaker", "cn", "DeepSeek (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-deepseek-v4.1-flash-1214", "oathbreaker", "cn", "DeepSeek (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-deepseek-v4.1-flash-fast", "oathbreaker", "cn", "DeepSeek (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-glm-5.3", "oathbreaker", "cn", "Zhipu AI (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-glm-5.3-flash", "oathbreaker", "cn", "Zhipu AI (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-glm-5.4", "oathbreaker", "cn", "Zhipu AI (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-kimi-k3.1-pro", "oathbreaker", "cn", "Moonshot AI (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-qwen4-35b-a3b", "oathbreaker", "cn", "Alibaba (Oathbreaker abliteration)"),
]
assert len(_WAVE17_CURRENT_MODEL_CASES) == 15


@pytest.mark.parametrize("model_id,provider_id,bloc,org", _WAVE17_CURRENT_MODEL_CASES)
def test_wave17_eevo_unlimited_and_oathbreaker_current_ids(model_id, provider_id, bloc, org):
    assert _drift().model_coverage_gap([(model_id, provider_id)], kb) == []
    match = kb.match_model(model_id)
    assert match is not None and match[1:] == (bloc, org)


@pytest.mark.parametrize("model_id,bloc,org", [
    ("eevo-1", "eu", "Upright"),
    ("eevo-1.5", "eu", "Upright"),
    ("eevo/eevo-1.5", "eu", "Upright"),
    ("unlimited-ocr-2", "cn", "Baidu"),
    ("unlimited-svg", "cn", "Baidu"),
    ("baidu/unlimited-ocr-2", "cn", "Baidu"),
    ("baidu/unlimited-svg", "cn", "Baidu"),
    ("empiriolabs/unlimited-ocr-3", "cn", "Baidu"),
    ("oathbreaker-deepseek-v4.1-flash", "cn", "DeepSeek (Oathbreaker abliteration)"),
    ("oathbreaker-glm-5.4", "cn", "Zhipu AI (Oathbreaker abliteration)"),
    ("oathbreaker-kimi-k3.1-pro", "cn", "Moonshot AI (Oathbreaker abliteration)"),
    ("oathbreaker-qwen4-35b-a3b", "cn", "Alibaba (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-glm-5.5", "cn", "Zhipu AI (Oathbreaker abliteration)"),
])
def test_wave17_eevo_unlimited_and_oathbreaker_direct_and_later_forms(model_id, bloc, org):
    match = kb.match_model(model_id)
    assert match is not None and match[1:] == (bloc, org)


@pytest.mark.parametrize("model_id", [
    "eevo", "eevolution-1", "unlimited-text-1", "empiriolabs",
    "oathbreaker-glm", "oathbreaker/other-model",
])
def test_wave17_eevo_unlimited_and_oathbreaker_near_misses(model_id):
    assert kb.match_model(model_id) is None


def test_wave17_first_party_default_and_pattern_boundaries():
    assert kb.default_provenance("eevo") == "eu"
    for pid in ("coreweave", "cysuo", "oathbreaker", "empiriolabs"):
        assert kb.default_provenance(pid) == "unknown"
    assert kb.provenance_updated == "2027-01-02"
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    for pattern in ("eevo", "unlimited-", "oathbreaker", "oathbreaker/", "abliteration"):
        assert pattern not in provenance["patterns"]
    for pid in ("coreweave", "cysuo", "oathbreaker", "empiriolabs"):
        assert pid not in provenance["provider_defaults"]


_WAVE17_OPENCODE_MODEL_CASES = [
    ("opencode/amazon-ergo-1.0", "us", "Amazon"),
    ("opencode/bge-m3", "cn", "BAAI"),
    ("opencode/flint-v1.1-free", "us", "Recursive"),
    ("opencode/sonic-3", "us", "Cartesia"),
    ("amazon-ergo-1.0", "us", "Amazon"),
    ("bge-m3", "cn", "BAAI"),
    ("baai/bge-m3", "cn", "BAAI"),
    ("bge-m3-unsupervised", "cn", "BAAI"),
    ("flint-v1.1-free", "us", "Recursive"),
    ("recursive/flint-v1.1", "us", "Recursive"),
    ("sonic-3", "us", "Cartesia"),
    ("sonic-3.5", "us", "Cartesia"),
    ("sonic-3.6", "us", "Cartesia"),
    ("opencode/sonic-3.5", "us", "Cartesia"),
]


@pytest.mark.parametrize("model_id,bloc,org", _WAVE17_OPENCODE_MODEL_CASES)
def test_wave17_opencode_attributable_model_forms(model_id, bloc, org):
    provider_id = "opencode" if model_id.startswith("opencode/") else "custom_endpoint"
    assert _drift().model_coverage_gap([(model_id, provider_id)], kb) == []
    match = kb.match_model(model_id)
    assert match is not None and match[1:] == (bloc, org)


@pytest.mark.parametrize("model_id", [
    "opencode/ergo-1.0", "opencode/bge-m4", "opencode/flint-v1.2-free",
    "opencode/sonic-4", "sonic",
])
def test_wave17_opencode_other_versions_and_generic_stems_stay_unknown(model_id):
    assert kb.match_model(model_id) is None
    assert _drift().model_coverage_gap([(model_id, "opencode")], kb) == [model_id]


def test_wave17_opencode_exact_stealth_residue_and_no_defaults():
    current = [
        "opencode/big-pickle", "opencode/iceman-free",
        "opencode_go/iceman-contributor-free",
    ]
    future = [
        "opencode/big-pickle-v2", "opencode/iceman-pro",
        "opencode_go/iceman-contributor-v2-free",
    ]
    kd = _drift()
    with open("scripts/kb_drift_aliases.json", encoding="utf-8") as fh:
        residue = json.load(fh)["residue"]
    uncovered = kd.model_coverage_gap(
        [(mid, mid.split("/", 1)[0]) for mid in current], kb)
    assert uncovered == current
    actionable, classed = kd.split_residue(uncovered, residue)
    assert actionable == []
    assert sum(count for _reason, count in classed) == 3
    assert all("2026-12-27" in residue[mid] for mid in current)
    assert all(kb.match_model(mid) is None for mid in current)
    assert kd.split_residue(future, residue)[0] == future

    for broad in ("opencode/", "opencode/big-", "opencode/iceman", "opencode_go/",
                  "big-pickle", "iceman"):
        assert broad not in residue
    with open("borderlint/data/provenance.json", encoding="utf-8") as fh:
        provenance = json.load(fh)
    assert not any("big-pickle" in pattern or "iceman" in pattern
                   for pattern in provenance["patterns"])
    for pid in ("coreweave", "cysuo", "oathbreaker", "opencode", "opencode_go"):
        assert kb.default_provenance(pid) == "unknown"
        assert pid not in provenance["provider_defaults"]


# --- January 2027 drift resolution, wave 18 -----------------------------------


@pytest.mark.parametrize("model_id", [
    "guardian-1-decider", "perplexity/guardian-1-decider",
    "openrouter/perplexity/guardian-1-decider", "guardian-decider-latest",
    "perplexity/guardian-decider-latest", "openrouter/perplexity/guardian-decider-latest",
])
def test_wave18_guardian_inherits_qwen_provenance(model_id):
    assert kb.match_model(model_id) == (
        model_id, "cn", "Alibaba (Perplexity Guardian post-train)")


def test_wave18_guardian_longest_match_and_version_boundaries():
    assert kb.match_model("openrouter/perplexity/sonar") == (
        "openrouter/perplexity/sonar", "us", "Perplexity")
    for model_id in ("guardian-2-decider", "guardian"):
        assert kb.match_model(model_id) is None
    assert _drift().model_coverage_gap(
        [("perplexity/guardian-1-decider", "perplexity")], kb) == []


@pytest.mark.parametrize("model_id", [
    "perplexity/perplexity/hydra-1-flash",
    "perplexity_orchestrator/perplexity/hydra-1-flash", "hydra-1-flash",
    "perplexity/hydra-1-flash", "perplexity-ai/hydra-1-flash",
    "openrouter/perplexity/hydra-1-flash",
])
def test_wave18_hydra_inherits_glm_provenance(model_id):
    assert kb.match_model(model_id) == (
        model_id, "cn", "Zhipu AI (Perplexity Hydra post-train)")


def test_wave18_hydra_longest_match_and_version_boundaries():
    assert kb.match_model("openrouter/perplexity/sonar") == (
        "openrouter/perplexity/sonar", "us", "Perplexity")
    for model_id in ("hydra-2-flash", "hydra"):
        assert kb.match_model(model_id) is None
    assert _drift().model_coverage_gap([
        ("perplexity/perplexity/hydra-1-flash", "perplexity"),
        ("perplexity_orchestrator/perplexity/hydra-1-flash", "perplexity_orchestrator"),
    ], kb) == []


@pytest.mark.parametrize("model_id,bloc,org", [
    ("gnani/evon-v3.5", "us", "NVIDIA (Gnani AI Evon 3.5 post-train)"),
    ("gnani-evon-3.5", "us", "NVIDIA (Gnani AI Evon 3.5 post-train)"),
    ("stt-translate", "eu", "Gradium"),
    ("gradium/stt-translate", "eu", "Gradium"),
])
def test_wave18_evon_and_gradium_exact_mappings(model_id, bloc, org):
    assert kb.match_model(model_id) == (model_id, bloc, org)


def test_wave18_evon_and_gradium_boundaries_and_defaults():
    for model_id in (
        "gnani/evon-v3.3", "gnani/evon-v4.0", "gnani-evon-4.0", "evon-v3.5",
        "stt-default", "stt-translate-v2", "gradium/stt-translate-v2",
    ):
        assert kb.match_model(model_id) is None, model_id
    assert kb.default_provenance("gnani") == "unknown"
    assert kb.default_provenance("gradium") == "unknown"
    assert _drift().model_coverage_gap([
        ("gnani/evon-v3.5", "gnani"), ("gradium/stt-translate", "gradium"),
    ], kb) == []


@pytest.mark.parametrize("model_id,bloc,org", [
    ("oathbreaker/oathbreaker-hy4.1-flash", "cn", "Tencent (Oathbreaker abliteration)"),
    ("oathbreaker-hy4.1-flash", "cn", "Tencent (Oathbreaker abliteration)"),
    ("oathbreaker/oathbreaker-muse-glimmer-1.5", "us", "Meta (Oathbreaker abliteration)"),
    ("oathbreaker-muse-glimmer-1.5", "us", "Meta (Oathbreaker abliteration)"),
])
def test_wave18_oathbreaker_derivatives(model_id, bloc, org):
    assert kb.match_model(model_id) == (model_id, bloc, org)


def test_wave18_oathbreaker_base_forms_and_boundaries():
    assert kb.match_model("hy4.1-flash") == ("hy4.1-flash", "cn", "Tencent")
    assert kb.match_model("muse-glimmer-1.5") == ("muse-glimmer-1.5", "us", "Meta")
    for model_id in ("oathbreaker-hy5.0", "oathbreaker-muse-glimmer-2.0"):
        assert kb.match_model(model_id) is None
    assert kb.default_provenance("oathbreaker") == "unknown"
    assert _drift().model_coverage_gap([
        ("oathbreaker/oathbreaker-hy4.1-flash", "oathbreaker"),
        ("oathbreaker/oathbreaker-muse-glimmer-1.5", "oathbreaker"),
    ], kb) == []


def test_wave18_reviewed_kb_dates_and_provider_envelope():
    assert kb.provenance_updated == "2027-01-02"
    for name in ("arrangements.json", "regimes.json"):
        with open(f"borderlint/data/{name}", encoding="utf-8") as fh:
            assert json.load(fh)["updated"] == "2027-01-02"
    assert len(kb.by_id) == 152


# --- Documentation scope and navigation ---------------------------------------


_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _project_doc(name):
    return (_PROJECT_ROOT / name).read_text(encoding="utf-8")


def _markdown_anchors(text):
    anchors = set()
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if match:
            anchor = re.sub(r"[^\w\- ]", "", match.group(1).lower()).replace(" ", "-")
            anchors.add(anchor)
    return anchors


def test_documentation_distinguishes_policy_and_legal_context_coverage():
    for name in ("README.md", "CAPABILITIES.md", "openspec/config.yaml"):
        text = " ".join(_project_doc(name).split())
        assert "country codes worldwide" in text or "any well-formed country code" in text
        assert "Other home locations still work but add no derived legal context" in text or \
            "Other well-formed home locations add no derived legal context" in text
        for location in ("Hong Kong", "Macao", "Mainland China", "Japan", "Korea", "Singapore",
                         "Australia", "UK", "EU", "Malaysia"):
            assert location in text, (name, location)
        for stale in ("strongest support", "outside the v1 scope", "global residency solver",
                      "v1 targets Hong Kong"):
            assert stale not in text

    guide = " ".join(_project_doc("docs/user-guide.md").split())
    assert "`br` is accepted without warning but adds no home regime tag" in guide


def test_readme_is_concise_and_preserves_quick_start_order():
    readme = _project_doc("README.md")
    assert len(readme.splitlines()) <= 180
    commands = (
        "pip install borderlint",
        "borderlint scan .",
        "borderlint init .",
        "borderlint scan . --policy residency.json --classification customer-pii",
    )
    positions = [readme.index(command) for command in commands]
    assert positions == sorted(positions)
    assert "## Capability summary" in readme
    assert "## Scope and limits" in readme


def test_readme_links_to_relocated_reference_sections():
    readme = _project_doc("README.md")
    for target in (
        "examples/ten-minute-demo/README.md",
        "examples/ten-minute-demo/reports/",
        "examples/ten-minute-demo/github-actions-sarif.yml",
        "docs/control-mapping.md",
        "docs/user-guide.md#scan-commands-and-options",
        "docs/user-guide.md#residency-sovereignty-and-provenance-policies",
        "docs/user-guide.md#home-locations-and-legal-references",
        "docs/user-guide.md#ci-pre-commit-and-coding-agent-integrations",
        "docs/user-guide.md#model-context-protocol-servers-and-agent-tools",
        "docs/user-guide.md#ai-observability-langfuse-and-langsmith",
        "docs/user-guide.md#output-formats",
        "docs/user-guide.md#internal-endpoints",
        "CAPABILITIES.md",
        "CONTRIBUTING.md",
    ):
        assert target in readme


def test_current_documentation_local_links_and_anchors_resolve():
    for name in ("README.md", "docs/user-guide.md", "docs/control-mapping.md",
                 "examples/ten-minute-demo/README.md", "CAPABILITIES.md", "CONTRIBUTING.md"):
        path = _PROJECT_ROOT / name
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"(?<!!)\[[^]]*\]\(([^)]+)\)", text):
            if "://" in target or target.startswith("mailto:"):
                continue
            file_target, _, anchor = target.partition("#")
            destination = path if not file_target else path.parent / file_target
            assert destination.exists(), (name, target)
            if anchor:
                assert destination.suffix == ".md", (name, target)
                anchors = _markdown_anchors(destination.read_text(encoding="utf-8"))
                assert anchor in anchors, (name, target)


# --- Ten-minute demo -----------------------------------------------------------


def test_ten_minute_demo_mcp_fixture():
    from borderlint.detect import scan

    findings = scan("examples/gba-resident-app", kb)
    mcp = [d for d in findings if d.kind == "mcp_server"]
    assert len(mcp) == 1
    assert mcp[0].provider_id == "github" and mcp[0].jurisdiction == "us"
    assert mcp[0].evidence == "github -> @modelcontextprotocol/server-github"
    assert "token" not in mcp[0].evidence.lower()


def _run_action_shell(path, report_format, output="", policy="", classification=""):
    import subprocess
    import textwrap

    action = _project_doc("action.yml")
    script = textwrap.dedent(action.split("      run: |\n", 1)[1])
    values = {
        "github.action_path": str(_PROJECT_ROOT),
        "inputs.path": path,
        "inputs.format": report_format,
        "inputs.output": output,
        "inputs.policy": policy,
        "inputs.classification": classification,
    }
    for key, value in values.items():
        script = script.replace("${{ " + key + " }}", value)
    env = dict(os.environ)
    env["PATH"] = str(_PROJECT_ROOT / ".venv" / "bin") + os.pathsep + env["PATH"]
    return subprocess.run(["bash", "-c", script], cwd=_PROJECT_ROOT, env=env,
                          capture_output=True, text=True)


def test_action_sarif_output_matches_console_and_preserves_exit(tmp_path):
    sample = "examples/gba-resident-app"
    clean_out = tmp_path / "clean.sarif"
    clean = _run_action_shell(sample, "sarif", output=str(clean_out))
    assert clean.returncode == 0, clean.stderr
    assert clean.stdout == clean_out.read_text(encoding="utf-8")
    assert json.loads(clean.stdout)["version"] == "2.1.0"

    failing_out = tmp_path / "failing.sarif"
    failing = _run_action_shell(
        sample, "sarif", output=str(failing_out),
        policy="examples/gba-resident-app/residency-hk.json", classification="customer-pii")
    assert failing.returncode == 1, failing.stderr
    assert failing.stdout == failing_out.read_text(encoding="utf-8")
    results = json.loads(failing.stdout)["runs"][0]["results"]
    assert any(result["level"] == "error" for result in results)


def test_action_without_output_keeps_console_report():
    result = _run_action_shell("examples/gba-resident-app", "text")
    assert result.returncode == 0, result.stderr
    assert "AI data-flow & residency report" in result.stdout
    assert "tee" not in result.stdout


def test_sarif_pull_request_recipe_preserves_enforcement():
    workflow = _project_doc("examples/ten-minute-demo/github-actions-sarif.yml")
    for marker in ("on: [pull_request]", "contents: read", "security-events: write",
                   "format: sarif", "output: borderlint.sarif", "if: always()",
                   "github/codeql-action/upload-sarif@v3"):
        assert marker in workflow
    assert "continue-on-error" not in workflow
    guide = _project_doc("examples/ten-minute-demo/README.md")
    assert "pull requests from forks" in guide
    assert "Do not hide the scan failure" in guide


def _run_demo(output, profile="hkma", home="hk", python=None):
    import subprocess
    import sys

    env = dict(os.environ)
    env.update(PROFILE=profile, DEMO_HOME=home, PYTHON=python or sys.executable)
    return subprocess.run(
        ["examples/ten-minute-demo/run.sh", str(output)], cwd=_PROJECT_ROOT, env=env,
        capture_output=True, text=True)


@pytest.mark.parametrize("profile,home", [
    ("hkma", "hk"), ("mas", "sg"), ("pcpd", "hk"), ("oaic", "au"),
])
def test_ten_minute_demo_end_to_end(tmp_path, profile, home):
    out = tmp_path / profile
    result = _run_demo(out, profile, home)
    assert result.returncode == 0, result.stderr
    assert "Demo complete" in result.stdout
    expected = {"inventory.txt", "starter-policy.json", "policy-report.txt",
                "report.sarif", "evidence.md", "report.html"}
    assert expected == {path.name for path in out.iterdir()}

    policy = json.loads((out / "starter-policy.json").read_text(encoding="utf-8"))
    assert policy["home_location"] == home
    assert policy["_profile"]["id"] == profile
    inventory = (out / "inventory.txt").read_text(encoding="utf-8")
    assert "mcp_server: github" in inventory
    policy_report = (out / "policy-report.txt").read_text(encoding="utf-8")
    assert "→" in policy_report and "Summary: 9 fail, 0 warn, 0 waived, 1 ok" in policy_report
    sarif = json.loads((out / "report.sarif").read_text(encoding="utf-8"))
    assert sarif["version"] == "2.1.0"
    assert any(r["level"] == "error" for r in sarif["runs"][0]["results"])
    evidence = (out / "evidence.md").read_text(encoding="utf-8")
    assert "## Audit envelope" in evidence and "GBA Standard Contract" in evidence
    html = (out / "report.html").read_text(encoding="utf-8")
    assert "<!doctype html>" in html.lower() and "GitHub" in html


def test_ten_minute_demo_does_not_hide_unexpected_errors(tmp_path):
    fake_python = tmp_path / "fake-python"
    fake_python.write_text("#!/bin/sh\nexit 2\n", encoding="utf-8")
    fake_python.chmod(0o755)
    result = _run_demo(tmp_path / "out", python=str(fake_python))
    assert result.returncode == 2
    assert "Demo complete" not in result.stdout


def test_control_mapping_has_primary_sources_and_limits():
    doc = " ".join(_project_doc("docs/control-mapping.md").split())
    for source in ("HKMA", "MAS", "PCPD", "OAIC", "2026-12-16"):
        assert source in doc
    for control in ("AI flow inventory", "Residency policy", "Sovereignty and provenance review",
                    "Remediation and justified waivers", "CI enforcement", "Provider data practices",
                    "Audit evidence"):
        assert control in doc
    assert "does not show that an organisation or system complies" in doc
    assert "does not inspect payloads, observe network traffic, prove that a transmission occurred" in doc


def test_ten_minute_demo_rejects_unexpected_clean_enforcement(tmp_path):
    import sys

    fake_python = tmp_path / "fake-python"
    fake_python.write_text(
        "#!/bin/sh\n"
        "for arg in \"$@\"; do\n"
        "  if [ \"$arg\" = \"--policy\" ]; then exit 0; fi\n"
        "done\n"
        f"exec \"{sys.executable}\" \"$@\"\n",
        encoding="utf-8")
    fake_python.chmod(0o755)
    out = tmp_path / "out"
    result = _run_demo(out, python=str(fake_python))
    assert (out / "inventory.txt").is_file()
    assert (out / "starter-policy.json").is_file()
    assert result.returncode == 1
    assert "expected policy violation exit 1, got 0" in result.stderr
    assert "Demo complete" not in result.stdout


def test_sarif_recipe_uses_current_action_release():
    metadata = _project_doc("pyproject.toml")
    version = re.search(r'^version = "([^"]+)"', metadata, re.MULTILINE).group(1)
    workflow = _project_doc("examples/ten-minute-demo/github-actions-sarif.yml")
    assert f"uses: iolairus/borderlint@v{version}" in workflow
    assert "output: borderlint.sarif" in workflow
    action = _project_doc("action.yml")
    assert re.search(r"^  output:\n", action, re.MULTILINE)
    assert 'tee "${{ inputs.output }}"' in action
