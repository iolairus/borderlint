"""Scan a path for AI provider usage (SDK imports + endpoint references)."""

from __future__ import annotations

import ast
import json
import os
import re
import warnings
from dataclasses import dataclass, replace
from pathlib import Path

IGNORE = {".git", "node_modules", "__pycache__", ".venv", "venv", "site-packages", "build",
          "dist", ".mypy_cache", ".pytest_cache", ".tox", ".ruff_cache"}
TEXT_EXT = {".env", ".ts", ".tsx", ".js", ".jsx", ".yaml", ".yml", ".toml", ".json", ".ini", ".cfg", ".sh"}
JS_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
JVM_EXT = {".java", ".kt", ".kts"}
CS_EXT = {".cs", ".csx"}
MAX_FILE_BYTES = 5 * 1024 * 1024  # skip files larger than this; no source file is this big

# AI endpoint declared via a config key or a base_url kwarg — anchored on the key, not the URL,
# so arbitrary URLs are not flagged. Works across YAML/JSON/TOML and Python/JS code.
_ENDPOINT_KEY = re.compile(
    r"""(?i)\b(base_?url|api_base|openai_api_base|azure_endpoint|api_endpoint|inference_endpoint)\b['"]?\s*[:=]\s*['"]?\s*([^\s'"#,}\]]+)""")
_LOOPBACK = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}

# Env-style endpoint keys: TELLMEWHY_LLM_SERVER_URL=... — segment-matched so EMAIL_URL's "AI"
# substring never qualifies. The stem list is deliberately curated (no bare MODEL/API).
_ENV_KEY = re.compile(r"""(?im)^[ \t]*-?[ \t]*([A-Za-z][A-Za-z0-9_]*)[ \t]*[:=][ \t]*['"]?[ \t]*([^\s'"#,}\]]+)""")
_ENV_STEMS = frozenset({"llm", "openai", "anthropic", "gpt", "claude", "gemini", "mistral",
                        "deepseek", "qwen", "ollama", "vllm", "inference",
                        "completion", "completions", "embedding", "embeddings"})
_ENV_SUFFIXES = frozenset({"url", "endpoint", "base", "host"})


def _env_key_matches(key: str) -> bool:
    segs = key.lower().split("_")
    return len(segs) >= 2 and segs[-1] in _ENV_SUFFIXES and any(x in _ENV_STEMS for x in segs)

# Inline waiver: `borderlint: allow <reason>` in any comment. The reason (justification) is required.
_WAIVER = re.compile(r"borderlint:\s*allow\b[ \t]*(.*)", re.I)

# Capture the module specifier from: `import X from "pkg"`, `import "pkg"`, `export ... from "pkg"`,
# `require("pkg")`, dynamic `import("pkg")`. Regex over tree-sitter keeps borderlint zero-dependency.
_JS_IMPORT = re.compile(
    r'''(?:^[ \t]*import\b[^'"\n]*?\bfrom[ \t]*|^[ \t]*import[ \t]*|^[ \t]*export\b[^'"\n]*?\bfrom[ \t]*|\brequire[ \t]*\([ \t]*|\bimport[ \t]*\([ \t]*)['"]([^'"]+)['"]''',
    re.M)

# OpenAI-compatible API call by its request-path signature. A static host is resolved only when its
# `scheme://host` sits in the same literal directly before the path; otherwise the host is dynamic.
_API_PATH = re.compile(
    r"""(?:https?://(?P<host>[^\s'"`/]+))?(?P<path>/v1/(?:chat/completions|completions|responses|embeddings))\b""")

# Quoted string literals, any language — candidates for model-reference matching. The KB does the
# anchoring (model-id charset + known prefix), so this can stay permissive.
_STR_LITERAL = re.compile(r"""['"]([^'"\n]{3,100})['"]""")


def _line_no(src: str, pos: int) -> int:
    """1-based line number of a match offset in a scanned source file."""
    return src.count("\n", 0, pos) + 1


@dataclass(frozen=True)
class Detection:
    provider_id: str
    kind: str  # detection contract passed through to reports, including "agent_tool_endpoint"
    evidence: str
    file: str
    line: int
    jurisdiction: str
    waiver: str | None = None  # justification, if an inline `borderlint: allow` waiver applies
    sovereignty: str = "unknown"  # compelled-disclosure bloc; resolved in scan() from the provider KB
    provenance: str = "unknown"  # model-weights bloc; bound model reference or first-party default
    model: str | None = None  # the bound model identifier, when one resolved the provenance
    model_org: str | None = None  # the matched pattern's developer organisation, when known


def _scan_py(path: str, src: str, kb, claims=()) -> list[Detection]:
    out: list[Detection] = []
    try:
        with warnings.catch_warnings():  # ponytail: hush the scanned file's own warnings, not ours
            warnings.simplefilter("ignore")
            tree = ast.parse(src)
    except SyntaxError:
        return out  # resilient: skip unparseable files
    lines = src.split("\n")
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line) + 1)

    def position(lineno, byte_col):
        line = lines[lineno - 1]
        return offsets[lineno - 1] + len(line.encode("utf-8")[:byte_col].decode("utf-8"))

    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                pid = kb.match_sdk(a.name)
                if pid:
                    out.append(Detection(pid, "sdk_import", a.name, path, n.lineno, kb.default_jurisdiction(pid)))
        elif isinstance(n, ast.ImportFrom):
            pid = kb.match_sdk(n.module or "")
            if pid:
                out.append(Detection(pid, "sdk_import", n.module, path, n.lineno, kb.default_jurisdiction(pid)))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            m = kb.match_endpoint(n.value)
            if m:
                start = position(n.lineno, n.col_offset)
                end = position(n.end_lineno, n.end_col_offset)
                if any(start < claim_end and end > claim_start for claim_start, claim_end in claims):
                    continue
                out.append(Detection(m[0], "endpoint_reference", m[1], path, n.lineno, m[2]))
    return out


def _scan_text(path: str, src: str, kb, claims=()) -> list[Detection]:
    out: list[Detection] = []
    offset = 0
    for i, raw_line in enumerate(src.splitlines(keepends=True), 1):
        line = raw_line.rstrip("\r\n")
        for start, end in claims:
            lo, hi = max(start - offset, 0), min(end - offset, len(line))
            if 0 <= lo < hi:
                line = line[:lo] + " " * (hi - lo) + line[hi:]
        m = kb.match_endpoint(line)
        if m:
            out.append(Detection(m[0], "endpoint_reference", m[1], path, i, m[2]))
        offset += len(raw_line)
    return out


def _scan_js(path: str, src: str, kb) -> list[Detection]:
    out: list[Detection] = []
    for m in _JS_IMPORT.finditer(src):
        pid = kb.match_npm(m.group(1))
        if pid:
            line = _line_no(src, m.start())
            out.append(Detection(pid, "sdk_import", m.group(1), path, line, kb.default_jurisdiction(pid)))
    return out


_JVM_IMPORT = re.compile(r"^[ \t]*import\s+(?:static\s+)?([\w.]+)", re.M)  # Java `;` and Kotlin bare forms


def _scan_jvm(path: str, src: str, kb) -> list[Detection]:
    out: list[Detection] = []
    for m in _JVM_IMPORT.finditer(src):
        pid = kb.match_jvm(m.group(1))
        if pid:
            line = _line_no(src, m.start())
            out.append(Detection(pid, "sdk_import", m.group(1), path, line, kb.default_jurisdiction(pid)))
    return out


# C# using directives: plain, `global`, `static`, and alias (`using X = Some.Namespace;`) forms.
# The trailing `;` keeps `using` declarations/statements (`using var x = …`, `using (…)`) out:
# their first token is never a bare dotted name ending in `;`.
_CS_USING = re.compile(r"^\s*(?:global\s+)?using\s+(?:static\s+)?(?:\w+\s*=\s*)?([\w.]+)\s*;", re.M)


def _scan_cs(path: str, src: str, kb) -> list[Detection]:
    out: list[Detection] = []
    for m in _CS_USING.finditer(src):
        pid = kb.match_dotnet(m.group(1))
        if pid:
            line = _line_no(src, m.start())
            out.append(Detection(pid, "sdk_import", m.group(1), path, line, kb.default_jurisdiction(pid)))
    return out


def _host_of(value: str) -> str | None:
    v = value.strip().strip("'\"")
    if "://" in v:
        v = v.split("://", 1)[1]
    v = v.split("/", 1)[0].rsplit("@", 1)[-1]
    if v.startswith("["):  # ipv6 literal, e.g. [::1]:8080
        return v.split("]", 1)[0].lstrip("[") or None
    return v.split(":", 1)[0] or None


_DECLARED_KEY = re.compile(
    r"""(?i)\b([A-Za-z][A-Za-z0-9_]*)['"]?\]?[ \t]*[:=][ \t]*['"]?[ \t]*(?!{[A-Za-z])([^\s'"#,}\]]+)""")
_AGENT_TOOL_KEYS = frozenset(
    f"{stem}_{suffix}"
    for stem in ("mcp", "mcp_server", "mcp_gateway", "agent_tool")
    for suffix in ("url", "endpoint", "base_url", "host")
)
_OBSERVABILITY_KEYS = frozenset({
    "LANGFUSE_BASE_URL", "LANGFUSE_HOST", "LANGFUSE_BASEURL", "LANGFUSE_OTEL_HOST",
    "LANGSMITH_ENDPOINT", "LANGCHAIN_ENDPOINT",
})


def _comment_spans(src: str, hash_comments: bool) -> list[tuple[int, int]]:
    out = []
    i = 0
    quote = None
    while i < len(src):
        c = src[i]
        if quote:
            if c in "\r\n" and quote != "`":
                quote = None
                i += 1
                continue
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
            i += 1
            continue
        if c in "'\"`":
            quote = c
            i += 1
            continue
        if src.startswith("/*", i):
            end = src.find("*/", i + 2)
            end = len(src) if end < 0 else end + 2
            out.append((i, end))
            i = end
            continue
        if (hash_comments and c == "#") or (src.startswith("//", i) and (i == 0 or src[i - 1] != ":")):
            end = src.find("\n", i)
            end = len(src) if end < 0 else end
            out.append((i, end))
            i = end
            continue
        i += 1
    return out


def _scan_declared_endpoints(path: str, src: str, kb, keys, kind: str,
                             claims: list[tuple[int, int]] | None = None,
                             normalize_case: bool = True) -> list[Detection]:
    out: list[Detection] = []
    p = Path(path)
    hash_comments = p.name == ".env" or p.suffix in {".env", ".py", ".sh", ".yaml", ".yml",
                                                      ".toml", ".ini", ".cfg"}
    comments = _comment_spans(src, hash_comments)
    for m in _DECLARED_KEY.finditer(src):
        raw_key = m.group(1)
        key = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", raw_key).lower() if normalize_case else raw_key
        if key not in keys:
            continue
        if any(start <= m.start(1) < end for start, end in comments):
            continue
        raw = m.group(2)
        line = _line_no(src, m.start(1))
        runtime = ("${" in raw or "{{" in raw or raw.startswith("$")
                   or raw.startswith(("process.env.", "os.environ.", "os.environ["))
                   or (("(" in raw or ")" in raw) and "://" not in raw))
        if runtime:
            if claims is not None:
                claims.append(m.span(2))
            out.append(Detection("custom_endpoint", kind,
                                 f"{raw_key} -> runtime-resolved", path, line, "unknown"))
            continue
        host = _host_of(re.split(r"[?#]", raw, maxsplit=1)[0])
        if host:
            try:
                host = re.split(r"[;`&|<>]", host, maxsplit=1)[0].encode("idna").decode("ascii").lower()
            except UnicodeError:
                continue
        if not host or not re.fullmatch(r"[a-z0-9._-]+|[0-9a-f:]+", host):
            continue
        is_loop = host in _LOOPBACK or host.endswith(".localhost")
        host_shaped = re.search(r"[a-z0-9]\.[a-z0-9]", host) or "://" in raw
        if not is_loop and not host_shaped:
            continue
        if claims is not None:
            claims.append(m.span(2))
        evidence = f"{raw_key} -> {host}"
        if is_loop:
            out.append(Detection("local", kind, evidence, path, line, "local"))
        elif hit := kb.match_endpoint(host):
            out.append(Detection(hit[0], kind, evidence, path, line, hit[2]))
        else:
            out.append(Detection("custom_endpoint", kind, evidence, path, line, "unknown"))
    return out


def _scan_agent_tool_endpoints(path: str, src: str, kb,
                               claims: list[tuple[int, int]] | None = None) -> list[Detection]:
    return _scan_declared_endpoints(path, src, kb, _AGENT_TOOL_KEYS, "agent_tool_endpoint", claims)


def _scan_observability_endpoints(path: str, src: str, kb,
                                  claims: list[tuple[int, int]] | None = None) -> list[Detection]:
    return _scan_declared_endpoints(path, src, kb, _OBSERVABILITY_KEYS, "observability_endpoint",
                                    claims, normalize_case=False)


def _scan_config_endpoints(path: str, src: str, kb, claims=()) -> list[Detection]:
    """Endpoints declared behind an AI-endpoint key (config, base_url kwarg, or env-style key)."""
    out: list[Detection] = []
    matches = list(_ENDPOINT_KEY.finditer(src))
    seen_spans = {m.span(2) for m in matches}
    for m in _ENV_KEY.finditer(src):
        if _env_key_matches(m.group(1)) and m.span(2) not in seen_spans:
            matches.append(m)
    for m in matches:
        if any(m.start(2) >= start and m.end(2) <= end for start, end in claims):
            continue
        raw = m.group(2)
        if "(" in raw or ")" in raw:
            continue  # environment getter / code call: runtime-resolved, the .env is the source
        host = _host_of(raw)
        if not host:
            continue
        low = host.lower()
        is_loop = low in _LOOPBACK or low.endswith(".localhost")
        host_shaped = re.search(r"[A-Za-z0-9]\.[A-Za-z0-9]", host) or "://" in raw
        if not is_loop and not host_shaped:
            continue  # not host-shaped: bare enums, "." / "./src" (e.g. tsconfig baseUrl), skip
        line = _line_no(src, m.start())
        if is_loop:
            out.append(Detection("local", "config_endpoint", host, path, line, "local"))
        else:
            hit = kb.match_endpoint(host)
            if hit:  # known provider host (incl. region resolution)
                out.append(Detection(hit[0], "config_endpoint", hit[1], path, line, hit[2]))
            else:  # custom / OpenAI-compatible host we can't place — surface for assertion
                out.append(Detection("custom_endpoint", "config_endpoint", host, path, line, "unknown"))
    return out


_MCP_LAUNCHERS = {"npx", "uvx", "bunx", "pipx", "node", "python", "python3", "deno", "docker", "uv"}
_MCP_SKIP_VALUE_FLAGS = {"-e", "--env", "--env-file", "-v", "--volume", "--mount", "--name", "--network", "-w", "--workdir"}


def _is_mcp_config(p) -> bool:
    if p.name in (".mcp.json", "claude_desktop_config.json"):
        return True
    return p.name == "mcp.json" and p.parent.name in (".cursor", ".vscode")


def _strip_pkg_version(t: str) -> str:
    """Drop a trailing @version from an npm-style package id (scoped or not)."""
    if t.startswith("@"):
        return "@" + t[1:].split("@", 1)[0]
    return t.split("@", 1)[0]


def _mcp_package(command: str, args: list) -> str:
    """The server package/binary/image a stdio entry runs.

    ponytail: token heuristic over launcher argv — skips flags, docker plumbing, and
    env assignments, takes the first plausible package token; full CLI grammars per
    launcher if real configs defeat it.
    """
    cmd = command.strip().replace("\\", "/").rsplit("/", 1)[-1]
    if cmd.lower() not in _MCP_LAUNCHERS:
        return cmd  # the command itself is the server binary
    skip_next = False
    for t in args:
        if not isinstance(t, str) or skip_next:
            skip_next = False
            continue
        if t in _MCP_SKIP_VALUE_FLAGS:
            skip_next = True
            continue
        if t.startswith("-") or t in ("run", "exec") or "=" in t:
            continue
        return _strip_pkg_version(t)
    return cmd


def _key_line(src: str, key: str) -> int:
    idx = src.find(f'"{key}"')
    return src.count("\n", 0, idx) + 1 if idx >= 0 else 1


def _scan_mcp_config(path: str, src: str, kb) -> list[Detection]:
    """One detection per configured MCP server; raises ValueError on malformed JSON."""
    doc = json.loads(src)
    if not isinstance(doc, dict):
        return []
    servers = doc.get("mcpServers")
    if not isinstance(servers, dict):
        servers = doc.get("servers")  # VS Code .vscode/mcp.json uses a top-level `servers` key
    if not isinstance(servers, dict):
        return []
    out: list[Detection] = []
    for sname, entry in servers.items():
        if not isinstance(entry, dict):
            continue
        line = _key_line(src, sname)
        url = entry.get("url")
        if isinstance(url, str) and url.strip():
            if "${" in url:  # env-templated: destination resolved at runtime
                out.append(Detection("custom_endpoint", "mcp_server", f"{sname} -> {url}", path, line, "unknown"))
                continue
            host = _host_of(url)
            low = (host or "").lower()
            if low in _LOOPBACK or low.endswith(".localhost"):
                out.append(Detection("local", "mcp_server", f"{sname} -> {host}", path, line, "local"))
            elif host and (hit := kb.match_endpoint(host)):
                out.append(Detection(hit[0], "mcp_server", f"{sname} -> {hit[1]}", path, line, hit[2]))
            else:
                out.append(Detection("custom_endpoint", "mcp_server", f"{sname} -> {host or url}", path, line, "unknown"))
            continue
        cmd = entry.get("command")
        if not isinstance(cmd, str) or not cmd.strip():
            continue
        args = entry.get("args") if isinstance(entry.get("args"), list) else []
        pkg = _mcp_package(cmd, args)
        pid = kb.mcp_servers.get(pkg)
        if pid == "local":
            out.append(Detection("local", "mcp_server", f"{sname} -> {pkg}", path, line, "local"))
        elif pid:
            out.append(Detection(pid, "mcp_server", f"{sname} -> {pkg}", path, line, kb.default_jurisdiction(pid)))
        else:  # unmapped server package — surface loudly, never guess
            out.append(Detection("custom_endpoint", "mcp_server", f"{sname} -> {pkg}", path, line, "unknown"))
    return out


def _scan_api_calls(path: str, src: str, kb) -> list[Detection]:
    """OpenAI-compatible calls by request-path signature; host resolved only if static in the literal."""
    out: list[Detection] = []
    for m in _API_PATH.finditer(src):
        line = _line_no(src, m.start())
        host = _host_of(m.group("host")) if m.group("host") else None
        if host:
            low = host.lower()
            if low in _LOOPBACK or low.endswith(".localhost"):
                out.append(Detection("local", "api_call", host, path, line, "local"))
                continue
            hit = kb.match_endpoint(host)
            if hit:  # known provider host (incl. region resolution)
                out.append(Detection(hit[0], "api_call", hit[1], path, line, hit[2]))
                continue
            out.append(Detection("custom_endpoint", "api_call", host, path, line, "unknown"))
        else:  # dynamic host, outside the literal, or relative path → destination set at runtime
            out.append(Detection("custom_endpoint", "api_call", m.group("path"), path, line, "unknown"))
    return out


def _waivers(src: str) -> dict[int, str]:
    """Line number → justification for each `borderlint: allow <reason>` comment."""
    out: dict[int, str] = {}
    for i, line in enumerate(src.splitlines(), 1):
        m = _WAIVER.search(line)
        if m:
            out[i] = m.group(1).strip()
    return out


def _apply_waiver(d: Detection, waivers: dict) -> Detection:
    fw = waivers.get(d.file)
    if fw:
        reason = fw.get(d.line) or fw.get(d.line - 1)  # the flagged line or the line above it
        if reason:  # non-empty justification only — a bare waiver is ignored
            return replace(d, waiver=reason)
    return d


def _resolve_sovereignty(detections, kb) -> list[Detection]:
    """Populate the sovereignty bloc on each detection from the provider KB (D3).

    Sovereignty is derived from the provider (its home legal regime), not the endpoint region;
    region-in-endpoint providers inherit the provider sovereignty regardless of resolved residency.
    """
    return [replace(d, sovereignty=kb.resolve_sovereignty(d.provider_id, d.evidence, d.jurisdiction))
            for d in detections]


def _scan_model_refs(src: str, kb) -> list[tuple[int, str, str, str | None]]:
    """(line, identifier, bloc, org) for each string literal matching the model-ID pattern map."""
    out = []
    for m in _STR_LITERAL.finditer(src):
        hit = kb.match_model(m.group(1))
        if hit:
            out.append((_line_no(src, m.start()), hit[0], hit[1], hit[2]))
    return out


def _model_eligible(d: Detection, kb) -> bool:
    return (d.kind not in ("agent_tool_endpoint", "observability_endpoint")
            and kb.category(d.provider_id) != "observability")


def _attach_models(path: str, src: str, dets: list[Detection], kb) -> list[Detection]:
    """Bind model references to same-file provider detections (D4).

    Refs resolving to exactly one distinct bloc bind to the file's eligible provider detections;
    otherwise (no eligible provider, or ambiguous blocs) each ref stands alone as a
    `model_reference` finding with residency `unknown`. Agent-tool and observability detections
    never bind models.
    """
    refs = _scan_model_refs(src, kb)
    if not refs:
        return dets
    blocs = {b for _, _, b, _ in refs}
    eligible = [d for d in dets if _model_eligible(d, kb)]
    if eligible and len(blocs) == 1:
        # ponytail: first ref represents same-bloc siblings; per-ref pairing needs call-site AST
        return [replace(d, provenance=refs[0][2], model=refs[0][1], model_org=refs[0][3])
                if _model_eligible(d, kb) else d for d in dets]
    return dets + [Detection("model_reference", "model_reference", ref, path, line, "unknown",
                             provenance=bloc, model=ref, model_org=org)
                   for line, ref, bloc, org in refs]


def _resolve_provenance(detections, kb) -> list[Detection]:
    """Tier-2 provenance (D3): unbound flows on first-party-only providers get the org's bloc."""
    return [replace(d, provenance=kb.default_provenance(d.provider_id))
            if d.provenance == "unknown" and d.kind != "model_reference" and _model_eligible(d, kb) else d
            for d in detections]


def _walk_files(root: Path) -> list[Path]:
    """Single-pass walk pruning ignored and environment subtrees — never traversed at all.

    Environments are recognised by their markers (PEP 405 `pyvenv.cfg`, conda's `conda-meta/`),
    regardless of directory name; symlinked directories are not followed, matching rglob.
    """
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [n for n in dirnames
                       if n not in IGNORE
                       and not os.path.isfile(os.path.join(dirpath, n, "pyvenv.cfg"))
                       and not os.path.isdir(os.path.join(dirpath, n, "conda-meta"))]
        out.extend(Path(dirpath) / f for f in filenames)
    return out


def scan(root, kb) -> list[Detection]:
    root = Path(root)
    paths = [root] if root.is_file() else _walk_files(root)
    seen, out, waivers = set(), [], {}
    for p in paths:
        if any(part in IGNORE for part in p.parts):
            continue
        suffix = p.suffix
        is_py = suffix == ".py"
        is_js = suffix in JS_EXT
        is_jvm = suffix in JVM_EXT
        is_cs = suffix in CS_EXT
        is_text = suffix in TEXT_EXT or p.name == ".env"
        if not (is_py or is_js or is_jvm or is_cs or is_text):
            continue
        try:
            if p.stat().st_size > MAX_FILE_BYTES:  # don't read a huge file into memory (DoS guard)
                continue
            src = p.read_text("utf-8", errors="ignore")
        except OSError:
            continue
        fw = _waivers(src)
        if fw:
            waivers[str(p)] = fw
        mcp_dets = None
        if _is_mcp_config(p):
            try:  # structural parse claims the file; malformed JSON falls back to line scanning
                mcp_dets = _scan_mcp_config(str(p), src, kb)
            except ValueError:
                mcp_dets = None
        claims = []
        tools = [] if mcp_dets is not None else _scan_agent_tool_endpoints(str(p), src, kb, claims)
        observability = [] if mcp_dets is not None else _scan_observability_endpoints(str(p), src, kb, claims)
        cfg = [] if mcp_dets is not None else _scan_config_endpoints(str(p), src, kb, claims)  # AI-endpoint keys / base_url kwargs, any file
        if mcp_dets is not None:
            dets = mcp_dets
        elif is_py:
            dets = _scan_py(str(p), src, kb, claims) + _scan_api_calls(str(p), src, kb) + cfg
        elif is_js:  # imports + endpoint literals (text scan) + OpenAI-compatible call paths
            dets = _scan_js(str(p), src, kb) + _scan_text(str(p), src, kb, claims) + _scan_api_calls(str(p), src, kb) + cfg
        elif is_jvm:  # same shape as JS: imports + endpoint literals + call paths
            dets = _scan_jvm(str(p), src, kb) + _scan_text(str(p), src, kb, claims) + _scan_api_calls(str(p), src, kb) + cfg
        elif is_cs:  # same shape as JVM: using directives + endpoint literals + call paths
            dets = _scan_cs(str(p), src, kb) + _scan_text(str(p), src, kb, claims) + _scan_api_calls(str(p), src, kb) + cfg
        else:
            dets = _scan_text(str(p), src, kb, claims) + cfg
        dets += tools + observability
        # one detection per flow per line: drop an api_call already produced by another scanner on its line
        anchored = {(d.provider_id, d.jurisdiction, d.line) for d in dets if d.kind != "api_call"}
        dets = [d for d in dets if d.kind != "api_call" or (d.provider_id, d.jurisdiction, d.line) not in anchored]
        if mcp_dets is None:  # MCP server names are not model references; skip binding on claimed configs
            dets = _attach_models(str(p), src, dets, kb)  # bind model refs → provenance (per file)
        for d in dets:
            key = (d.provider_id, d.kind, d.evidence, d.file, d.line)
            if key not in seen:
                seen.add(key)
                out.append(d)
    return _resolve_provenance(_resolve_sovereignty([_apply_waiver(d, waivers) for d in out], kb), kb)
