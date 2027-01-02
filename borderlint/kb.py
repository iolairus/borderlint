"""Provider knowledge base: load and resolve a provider/endpoint to a jurisdiction."""

from __future__ import annotations

import datetime as dt
import json
import re
from importlib.resources import files

_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _iso_date(s: str) -> bool:
    """True for a valid ISO-8601 YYYY-MM-DD date string."""
    if not _ISO_DATE.match(s or ""):
        return False
    try:
        dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False

# Region-coded endpoints (the host carries the region) → ccTLD jurisdiction.
_AWS_RE = re.compile(r"\b([a-z]{2}(?:-gov)?-[a-z]+-\d)\b")
_AWS_REGION = {
    "ap-east-1": "hk", "ap-east-2": "hk", "cn-north-1": "cn", "cn-northwest-1": "cn",
    "ap-southeast-1": "sg", "ap-southeast-2": "au", "ap-southeast-3": "id",
    "ap-southeast-5": "my", "ap-southeast-7": "th", "ap-south-1": "in", "ap-south-2": "in",
    "ap-northeast-1": "jp", "ap-northeast-2": "kr", "ap-northeast-3": "jp",
    "eu-west-1": "ie", "eu-west-2": "gb", "eu-west-3": "fr", "eu-central-1": "de",
    "eu-central-2": "ch", "eu-north-1": "se", "eu-south-1": "it", "eu-south-2": "es",
    "me-south-1": "bh", "me-central-1": "ae", "af-south-1": "za", "il-central-1": "il",
}
_AZURE_RE = re.compile(
    r"\b(eastus2?|westus[123]?|centralus|southcentralus|northcentralus|canadacentral|canadaeast|"
    r"brazilsouth|northeurope|westeurope|uksouth|ukwest|francecentral|germanywestcentral|"
    r"switzerlandnorth|swedencentral|norwayeast|polandcentral|italynorth|spaincentral|eastasia|"
    r"southeastasia|japaneast|japanwest|koreacentral|australiaeast|australiasoutheast|centralindia|"
    r"southindia|uaenorth|qatarcentral|southafricanorth|israelcentral|chinaeast2?|chinanorth[23]?)\b")
_AZURE_REGION = {
    "eastus": "us", "eastus2": "us", "westus": "us", "westus2": "us", "westus3": "us",
    "centralus": "us", "southcentralus": "us", "northcentralus": "us", "canadacentral": "ca",
    "canadaeast": "ca", "brazilsouth": "br", "northeurope": "ie", "westeurope": "nl",
    "uksouth": "gb", "ukwest": "gb", "francecentral": "fr", "germanywestcentral": "de",
    "switzerlandnorth": "ch", "swedencentral": "se", "norwayeast": "no", "polandcentral": "pl",
    "italynorth": "it", "spaincentral": "es", "eastasia": "hk", "southeastasia": "sg",
    "japaneast": "jp", "japanwest": "jp", "koreacentral": "kr", "australiaeast": "au",
    "australiasoutheast": "au", "centralindia": "in", "southindia": "in", "uaenorth": "ae",
    "qatarcentral": "qa", "southafricanorth": "za", "israelcentral": "il",
    "chinaeast": "cn", "chinaeast2": "cn", "chinanorth": "cn", "chinanorth2": "cn", "chinanorth3": "cn",
}

# GCP regions in a Vertex AI host: <region>-aiplatform.googleapis.com ; multi-region aiplatform.<us|eu>.rep...
_GCP_RE = re.compile(r"\b([a-z]+-[a-z]+\d+)-aiplatform\.googleapis\.com")
_GCP_MULTI_RE = re.compile(r"\baiplatform\.(us|eu)\.rep\.googleapis\.com")
_GCP_REGION = {
    "us-central1": "us", "us-east1": "us", "us-east4": "us", "us-east5": "us", "us-west1": "us",
    "us-west4": "us", "us-south1": "us", "northamerica-northeast1": "ca", "northamerica-northeast2": "ca",
    "southamerica-east1": "br", "southamerica-west1": "cl", "europe-west1": "be", "europe-west2": "gb",
    "europe-west3": "de", "europe-west4": "nl", "europe-west6": "ch", "europe-west8": "it",
    "europe-west9": "fr", "europe-west12": "it", "europe-central2": "pl", "europe-north1": "fi",
    "europe-southwest1": "es", "asia-east1": "tw", "asia-east2": "hk", "asia-northeast1": "jp",
    "asia-northeast2": "jp", "asia-northeast3": "kr", "asia-south1": "in", "asia-south2": "in",
    "asia-southeast1": "sg", "asia-southeast2": "id", "australia-southeast1": "au",
    "australia-southeast2": "au", "me-west1": "il", "me-central1": "qa", "me-central2": "sa",
    "africa-south1": "za",
}


# Aliyun region tokens: mainland cities carry no trailing digit (cn-hangzhou), international
# regions do (ap-southeast-1). Both shapes are matched; unmapped tokens degrade to unknown.
_ALIYUN_RE = re.compile(r"\b((?:cn-[a-z]+|[a-z]{2}-[a-z]+-\d))(?=\.pai-eas\.aliyuncs\.com)")
_ALIYUN_REGION = {
    "cn-hongkong": "hk",
    "ap-southeast-1": "sg", "ap-southeast-3": "my", "ap-southeast-5": "id",
    "ap-northeast-1": "jp", "ap-northeast-2": "kr",
    "us-east-1": "us", "us-west-1": "us",
    "eu-central-1": "de", "eu-west-1": "gb", "me-east-1": "ae",
}


# Huawei region tokens in MaaS hosts (api-<region>.modelarts-maas.com): AWS-style token syntax
# with different geography (Huawei ap-southeast-1 = CN-Hong Kong, me-east-1 = Riyadh). Verified
# against Huawei's ECS region table (33 regions); mainland cn-* tokens resolve as a class.
_HUAWEI_RE = re.compile(r"\bapi-([a-z]{2}-[a-z]+-\d+)(?=\.modelarts-maas\.com)")
_HUAWEI_REGION = {
    "ap-southeast-1": "hk", "ap-southeast-2": "th", "ap-southeast-3": "sg",
    "ap-southeast-4": "id", "ap-southeast-5": "ph",
    "me-east-1": "sa", "ae-ad-1": "ae",
    "af-north-1": "eg", "af-south-1": "za", "tr-west-1": "tr",
    "eu-west-0": "fr", "eu-west-101": "ie",
    "la-north-2": "mx", "na-mexico-1": "mx", "sa-brazil-1": "br", "la-south-2": "cl",
    "my-kualalumpur-1": "my", "ru-moscow-1": "ru",
}


def _region_jurisdiction(text: str, scheme: str):
    if scheme == "aliyun":
        m = _ALIYUN_RE.search(text)
        if not m:
            return None
        r = m.group(1)
        if r in _ALIYUN_REGION:
            return _ALIYUN_REGION[r]
        return "cn" if r.startswith("cn-") else None  # mainland cities → cn; unmapped intl → unknown
    if scheme == "huawei":
        m = _HUAWEI_RE.search(text)
        if not m:
            return None  # token-less api.modelarts-maas.com → provider default cn
        r = m.group(1)
        if r in _HUAWEI_REGION:
            return _HUAWEI_REGION[r]
        # mainland tokens are a class; a captured-but-unmapped token is an explicit unknown —
        # never None, which would fall through to the cn provider default
        return "cn" if r.startswith("cn-") else "unknown"
    if scheme == "aws":
        m = _AWS_RE.search(text)
        if not m:
            return None
        r = m.group(1)
        return _AWS_REGION.get(r) or {"us": "us", "ca": "ca", "sa": "br", "cn": "cn"}.get(r.split("-")[0])
    if scheme == "azure":
        m = _AZURE_RE.search(text)
        return _AZURE_REGION.get(m.group(1)) if m else None
    if scheme == "gcp":
        m = _GCP_RE.search(text)
        if m:
            return _GCP_REGION.get(m.group(1))
        mr = _GCP_MULTI_RE.search(text)
        return mr.group(1) if mr else None  # global aiplatform.googleapis.com -> None -> default unknown
    return None


_SPECIAL_TOKENS = {"CN-GBA", "GBA", "local", "unknown"}


def _valid_jurisdiction(token: str) -> bool:
    return token in _SPECIAL_TOKENS or (len(token) == 2 and token.isalpha() and token.islower())


# --- Sovereignty dimension ----------------------------------------------------
# Sovereignty blocs: which government can compel disclosure of a flow's data, derived from the
# provider's home legal regime (not the endpoint region). Distinct from residency.
_SOVEREIGNTY_BLOCS = frozenset(
    {"us", "eu", "cn", "uk", "ru", "in", "il", "ca", "jp", "kr", "sg", "au", "ae", "ch", "vn", "local", "unknown"})


def _valid_sovereignty(token: str) -> bool:
    """A sovereignty bloc must be one of the fixed vocabulary."""
    return token in _SOVEREIGNTY_BLOCS


def _load_sovereignty_map() -> dict:
    """Bundled provider id → sovereignty bloc map (advisory; never adjudicates legality)."""
    return json.loads(files("borderlint").joinpath("data/sovereignty.json").read_text("utf-8"))


_LOOPBACK_EVIDENCE = re.compile(
    r"(?<![a-z0-9_.-])(?:localhost|127\.0\.0\.1|0\.0\.0\.0|::1|"
    r"[a-z0-9_][a-z0-9_.-]*\.localhost)(?![a-z0-9_.-])", re.I)


def _is_loopback_evidence(evidence: str) -> bool:
    """True if the evidence string references a loopback host (self-hosted → local sovereignty)."""
    return _LOOPBACK_EVIDENCE.search(evidence) is not None


# --- Provenance dimension -----------------------------------------------------
# Provenance blocs: the legal regime of the model's developer (whose weights), derived from model
# references found statically in code. The sovereignty vocabulary minus `local` — weights always
# have a developer. Distinct from residency and sovereignty.
_PROVENANCE_BLOCS = frozenset(
    {"us", "eu", "cn", "uk", "ru", "in", "il", "ca", "jp", "kr", "sg", "au", "ae", "ch", "unknown"})

# A model identifier: no spaces, model-id punctuation only. Anchors prefix matching so prose
# strings that merely start with a model name ("gpt-4 is great") are never flagged.
_MODEL_ID = re.compile(r"^[A-Za-z0-9._/:-]{3,100}$")

# Vertex/Bedrock-style version pin ("claude-3-5-haiku@20241022"). Digit-led only: an email's
# domain starts with a letter, so "gemini-team@google.com" is never split into a candidate.
_VERSION_SUFFIX = re.compile(r"@(?:\d[A-Za-z0-9.-]*|default|latest)$")

# ponytail: tool names that resemble a model-family prefix; a stoplist beats a veto mechanism
_NOT_MODELS = ("llama_index", "llama-index", "llamaindex", "llama_cpp", "llama-cpp", "llamafile")


def _valid_provenance(token: str) -> bool:
    """A provenance bloc must be one of the fixed vocabulary."""
    return token in _PROVENANCE_BLOCS


def _load_provenance_map() -> dict:
    """Bundled model-ID pattern → bloc map + first-party provider defaults (advisory)."""
    return json.loads(files("borderlint").joinpath("data/provenance.json").read_text("utf-8"))


# --- Data-practices dimension -------------------------------------------------
# Per-provider data-practice facts (training default, retention, subprocessors, enterprise
# delta), hand-curated with per-fact citations. Strictly advisory: read-only for renderers,
# never consulted by detection or policy evaluation.
_TRAINING_DEFAULTS = frozenset({"yes", "no", "opt-out"})


def _valid_training_default(token) -> bool:
    return token is None or token in _TRAINING_DEFAULTS


def _validate_data_practices(entries: dict) -> dict:
    """Raise loudly on an invalid training default, missing review date, or incomplete citation."""
    for pid, entry in entries.items():
        if not _valid_training_default(entry.get("training_default")):
            raise ValueError(
                f"invalid training_default '{entry.get('training_default')}' for provider '{pid}' "
                "(use one of yes, no, opt-out, or null when undocumented)")
        if not _iso_date(entry.get("reviewed", "")):
            raise ValueError(f"data-practices entry '{pid}' has no ISO-8601 'reviewed' date")
        for fact, cite in entry.get("citations", {}).items():
            if not all(cite.get(k) for k in ("url", "locator", "retrieved")):
                raise ValueError(f"citation for '{fact}' on '{pid}' needs url, locator, retrieved")
    return entries


def load_data_practices() -> dict:
    """Bundled provider id → data-practice entry (advisory; each fact carries its citation)."""
    doc = json.loads(files("borderlint").joinpath("data/data_practices.json").read_text("utf-8"))
    return _validate_data_practices(dict(doc.get("entries", {})))


def _validate_regulator_profiles(profiles: dict) -> dict:
    """Raise loudly on an invalid seat, jurisdiction token, or missing citation/review date."""
    for pid, profile in profiles.items():
        if not profile.get("seats"):
            raise ValueError(f"regulator profile '{pid}' lists no supported seats")
        for seat in profile["seats"]:
            # Seats are two-letter ccTLDs here (hk, sg, ...); the wizard's seat list owns
            # the full vocabulary — the loader only checks token well-formedness.
            if not (len(seat) == 2 and seat.isalpha() and seat.islower()):
                raise ValueError(f"regulator profile '{pid}' names unsupported seat '{seat}'")
        if not profile.get("regulator", "").strip():
            raise ValueError(f"regulator profile '{pid}' has no regulator name")
        cite = profile.get("citation") or {}
        if not all(cite.get(k) for k in ("url", "retrieved")):
            raise ValueError(f"regulator profile '{pid}' needs a citation with url + retrieved")
        if not _iso_date(profile.get("reviewed", "")):
            raise ValueError(f"regulator profile '{pid}' has no ISO-8601 'reviewed' date")
        for cls, allow in (profile.get("defaults") or {}).items():
            if not isinstance(allow, list) or not allow:
                raise ValueError(
                    f"regulator profile '{pid}' class '{cls}' needs a non-empty allow-list")
            for token in allow:
                if not _valid_jurisdiction(token):
                    raise ValueError(
                        f"regulator profile '{pid}' class '{cls}' uses invalid jurisdiction "
                        f"'{token}' (use a ccTLD/ISO code or one of CN-GBA, GBA, local, unknown)")
    return profiles


def load_regulator_profiles() -> dict:
    """Bundled profile id → regulator profile (advisory seeds for the init wizard)."""
    doc = json.loads(files("borderlint").joinpath(
        "data/regulator_profiles.json").read_text("utf-8"))
    return _validate_regulator_profiles(dict(doc.get("profiles", {})))


def _endpoints_provider(endpoints: dict) -> dict:
    for host, juris in endpoints.items():
        if not _valid_jurisdiction(juris):
            raise ValueError(
                f"invalid jurisdiction '{juris}' for endpoint '{host}' "
                "(use a ccTLD/ISO code or one of CN-GBA, GBA, local, unknown)")
    return {"id": "internal_endpoint", "name": "Internal endpoint", "_user": True,
            "sdks": [], "npm": [], "endpoints": list(endpoints), "jurisdiction": "unknown",
            "endpoint_jurisdictions": dict(endpoints)}


def load_kb(path: str | None = None) -> "KB":
    """Load the bundled KB; if a user file is given, merge it on top (user entries win)."""
    bundled = json.loads(files("borderlint").joinpath("data/providers.json").read_text("utf-8"))
    providers = list(bundled.get("providers", []))
    sov_doc = _load_sovereignty_map()
    sov_map = dict(sov_doc.get("providers", {}))  # bundled provider id → bloc (copy; user merges in)
    prov_doc = _load_provenance_map()
    prov_patterns = {pat.lower(): (entry["bloc"], entry.get("org"))
                     for pat, entry in prov_doc.get("patterns", {}).items()}
    user_prov_patterns: dict = {}
    if path:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
        user_providers = [dict(p, _user=True) for p in user.get("providers", [])]
        if user.get("endpoints"):
            user_providers.append(_endpoints_provider(user["endpoints"]))
        providers = user_providers + providers  # user first → precedence
        # User sovereignty overrides: a top-level "sovereignty" map (provider id → bloc) takes
        # precedence over the bundled map; validated against the bloc vocabulary.
        user_sov = user.get("sovereignty", {})
        if isinstance(user_sov, dict):
            for pid, bloc in user_sov.items():
                if not _valid_sovereignty(bloc):
                    raise ValueError(
                        f"invalid sovereignty bloc '{bloc}' for provider '{pid}' "
                        "(use one of us, eu, cn, uk, ru, in, il, ca, jp, kr, sg, au, ae, ch, vn, local, unknown)")
                sov_map[pid] = bloc  # user wins
        # User provenance overrides: a top-level "provenance" map (model-ID pattern → bloc) takes
        # precedence over the bundled patterns — even shorter user patterns beat longer bundled
        # ones, mirroring the provider KB; validated against the bloc vocabulary.
        user_prov = user.get("provenance", {})
        if isinstance(user_prov, dict):
            for pat, bloc in user_prov.items():
                if not _valid_provenance(bloc):
                    raise ValueError(
                        f"invalid provenance bloc '{bloc}' for model pattern '{pat}' "
                        "(use one of us, eu, cn, uk, ru, in, il, ca, jp, kr, sg, au, ae, ch, unknown)")
                user_prov_patterns[pat.lower()] = (bloc, None)
    kb = KB(providers)
    mcp_doc = json.loads(files("borderlint").joinpath("data/mcp_servers.json").read_text("utf-8"))
    kb.mcp_servers = dict(mcp_doc.get("servers", {}))
    kb.mcp_updated = mcp_doc.get("updated")
    for pkg, pid in kb.mcp_servers.items():
        if pid != "local" and pid not in kb.by_id:
            raise ValueError(f"mcp_servers.json maps '{pkg}' to unknown provider id '{pid}'")
    kb.updated = bundled.get("updated")
    kb.sovereignty_map = sov_map
    kb.sovereignty_updated = sov_doc.get("updated")
    kb.provenance_defaults = dict(prov_doc.get("provider_defaults", {}))
    kb.provenance_passthrough = [o.lower() for o in prov_doc.get("passthrough_orgs", [])]
    kb.provenance_updated = prov_doc.get("updated")
    kb.data_practices = load_data_practices()
    kb.set_provenance_patterns(prov_patterns, user_prov_patterns)
    return kb


class KB:
    def __init__(self, providers: list[dict]):
        self.by_id = {}
        for p in providers:
            self.by_id.setdefault(p["id"], p)  # first wins; user providers are passed first
        sdks, npm, jvm, dotnet, eps = [], [], [], [], []
        for p in providers:
            prio = 0 if p.get("_user") else 1  # user-supplied entries resolve in preference
            for s in p.get("sdks", []):
                sdks.append((prio, s, p["id"]))
            for n in p.get("npm", []):
                npm.append((prio, n, p["id"]))
            for j in p.get("jvm", []):
                jvm.append((prio, j, p["id"]))
            for d in p.get("dotnet", []):
                dotnet.append((prio, d, p["id"]))
            ej = p.get("endpoint_jurisdictions", {})
            for h in p.get("endpoints", []):
                eps.append((prio, h, p["id"], ej.get(h, p.get("jurisdiction", "unknown"))))
        # User entries first; within a source, longest match wins.
        self._sdks = sorted(sdks, key=lambda x: (x[0], -len(x[1])))
        self._npm = sorted(npm, key=lambda x: (x[0], -len(x[1])))
        self._jvm = sorted(jvm, key=lambda x: (x[0], -len(x[1])))
        self._dotnet = sorted(dotnet, key=lambda x: (x[0], -len(x[1])))
        self._eps = sorted(eps, key=lambda x: (x[0], -len(x[1])))
        self.region_scheme = {p["id"]: p["region_scheme"] for p in providers if p.get("region_scheme")}
        self.updated: str | None = None  # KB last-reviewed date, set by load_kb
        self.mcp_servers: dict = {}  # MCP server package/binary id → provider id, set by load_kb
        self.mcp_updated: str | None = None  # MCP server map last-reviewed date
        self.sovereignty_map: dict = {}  # provider id → sovereignty bloc, set by load_kb
        self.sovereignty_updated: str | None = None  # sovereignty map last-reviewed date
        self.provenance_defaults: dict = {}  # provider id → bloc for first-party-only providers
        self.provenance_passthrough: list = []  # quantizer/community org prefixes, stripped before match
        self.provenance_updated: str | None = None  # provenance map last-reviewed date
        self._prov_patterns: list = []  # (pattern, bloc, org, exact), longest first

    def set_provenance_patterns(self, patterns: dict, user_patterns: dict | None = None) -> None:
        """Install model-ID pattern → bloc maps; a trailing `$` requires exact matching.

        User patterns take precedence over bundled ones — even a shorter user pattern beats a
        longer bundled pattern, mirroring the provider KB. Within a source, longest pattern wins.
        """
        user = user_patterns or {}
        items = [(0, p, v) for p, v in user.items()] + \
                [(1, p, v) for p, v in patterns.items() if p not in user]
        ordered = sorted(items, key=lambda x: (x[0], -len(x[1].removesuffix("$"))))
        self._prov_patterns = [(p.removesuffix("$"), v[0], v[1], p.endswith("$"))
                               for _, p, v in ordered]

    def name(self, pid: str) -> str:
        return self.by_id.get(pid, {}).get("name", pid)

    def default_jurisdiction(self, pid: str) -> str:
        return self.by_id.get(pid, {}).get("jurisdiction", "unknown")

    def default_sovereignty(self, pid: str) -> str:
        """Provider-level sovereignty bloc from the (merged) sovereignty map; 'unknown' if unmapped."""
        return self.sovereignty_map.get(pid, "unknown")

    def resolve_sovereignty(self, provider_id: str, evidence: str = "", jurisdiction: str = "") -> str:
        """Resolve a flow's sovereignty bloc.

        Precedence: host/region-level override on the provider KB entry → provider-level value
        from the sovereignty map → 'unknown'. Loopback evidence → 'local'. Region-in-endpoint
        providers (Bedrock, Azure OpenAI, Vertex) inherit the provider sovereignty regardless of
        the resolved residency (D3): the endpoint region determines residency, not sovereignty.
        A host-level override keys off the resolved jurisdiction (e.g. AWS China regions resolve
        to jurisdiction 'cn', which maps to sovereignty 'cn' via the Sinnet ring-fence override).
        """
        if evidence and _is_loopback_evidence(evidence):
            return "local"
        entry = self.by_id.get(provider_id, {})
        # Region-level override keyed off the resolved jurisdiction (e.g. AWS China regions,
        # operated by Sinnet/NWCD, resolve to jurisdiction 'cn' → sovereignty 'cn'). The region
        # is already encoded in the jurisdiction for region-in-endpoint providers, so an exact
        # jurisdiction lookup is enough — no substring matching against raw evidence.
        overrides = entry.get("sovereignty_overrides", {})
        if jurisdiction and jurisdiction in overrides:
            return overrides[jurisdiction]
        return self.default_sovereignty(provider_id)

    def normalize_model(self, literal: str) -> str | None:
        """The map's identifier normalization: strip → version pin → gate → basename →
        passthrough → stoplist. Returns the normalized lowercase form, or None if the literal
        does not look like a model identifier. Deny-list matching reuses this (design D2)."""
        s = literal.strip()
        base = _VERSION_SUFFIX.sub("", s)  # provenance is a property of the base identifier
        if not _MODEL_ID.match(base):
            return None
        low = base.lower()
        if low.endswith((".gguf", ".onnx", ".safetensors")):  # model-file path: directories defeat start-anchoring
            low = low.rsplit("/", 1)[-1]
        low = self._strip_passthrough(low)  # quantizer hubs and launcher namespaces carry no provenance
        if low.startswith(_NOT_MODELS):
            return None
        return low

    def _strip_passthrough(self, low: str) -> str:
        """Drop one leading passthrough org (quantizer hub / launcher namespace / region profile)."""
        for org in self.provenance_passthrough:
            if low.startswith(org):
                return low[len(org):]
        return low

    def model_candidates(self, literal: str) -> list[str]:
        """Ordered normalized forms to try against the family patterns, most-qualified first.

        (1) the primary form from normalize_model(); (2) each successive form with one leading
        **host-like** segment dropped — a registry or mirror host says where the weights were pulled
        from, not who developed them — re-applying passthrough stripping at every step, so a
        redistributor sitting under a host still reaches its family; (3) once a host segment has been
        dropped the literal is demonstrably an image reference, so the final segment alone is tried too
        (`docker.io/library/llama3:8b`). A leading segment that is not host-like — an unknown org, or a
        plain directory — is never dropped: that is what keeps `src/deepseek/client.py` and
        `solarwinds-agent` unmatched. Used by both pattern matching and the deny list, so neither can
        be dodged by a namespace the other has not seen.
        """
        primary = self.normalize_model(literal)
        if primary is None:
            return []
        out: list[str] = []
        seen: set[str] = set()

        def add(form: str) -> None:
            form = self._strip_passthrough(form)
            if form and not form.startswith(_NOT_MODELS) and form not in seen:
                seen.add(form)
                out.append(form)

        add(primary)
        # Segment walk runs on the raw literal: normalize_model() already basenames model-file
        # paths, so the full segment list is gone by the time we get the primary form back.
        segs = _VERSION_SUFFIX.sub("", literal.strip()).lower().split("/")
        i, host_dropped = 0, False
        while i < len(segs) - 1 and "." in segs[i]:
            i += 1
            host_dropped = True
            add("/".join(segs[i:]))
        if host_dropped and len(segs) > 1:
            add(segs[-1])
        return out

    def match_model(self, literal: str) -> tuple[str, str, str | None] | None:
        """Match a string literal against model-ID patterns → (identifier, bloc, org).

        The whole literal must look like a model identifier (no spaces, model-id charset). A
        trailing `$` in a pattern requires candidate equality; other patterns match by prefix.
        Longest pattern wins. Local-model forms (D7): a model-file path
        (`.gguf`/`.onnx`/`.safetensors`) matches by basename; a redistributor org
        (quantizer/community hub) is stripped so the model family in the repo name carries the
        provenance. A trailing version pin is stripped before matching; the returned identifier
        keeps it. The org is the matched pattern's developer organisation (None for user-KB
        patterns). Registry and runtime namespaces are tried as additional candidates
        (model_candidates), most-qualified first, so an identifier that already resolves keeps
        resolving identically.
        """
        for form in self.model_candidates(literal):
            for pattern, bloc, org, exact in self._prov_patterns:
                matches = form == pattern if exact else form.startswith(pattern)
                if matches:
                    return literal.strip(), bloc, org
        return None

    def default_provenance(self, pid: str) -> str:
        """Tier-2 provenance: the org's bloc for providers that serve only their own models."""
        return self.provenance_defaults.get(pid, "unknown")

    def category(self, pid: str) -> str:
        """Provider category: 'inference' (default), 'vector_store', or 'aggregator'."""
        return self.by_id.get(pid, {}).get("category", "inference")

    def match_sdk(self, module: str) -> str | None:
        for _prio, s, pid in self._sdks:
            if module == s or module.startswith(s + "."):
                return pid
        return None

    def match_npm(self, pkg: str) -> str | None:
        for _prio, name, pid in self._npm:
            if pkg == name or pkg.startswith(name + "/"):
                return pid
        return None

    def match_jvm(self, package: str) -> str | None:
        """Java/Kotlin import path → provider, dot-boundary prefix match (match_sdk semantics)."""
        for _prio, s, pid in self._jvm:
            if package == s or package.startswith(s + "."):
                return pid
        return None

    def match_dotnet(self, namespace: str) -> str | None:
        """C# using-directive namespace → provider, case-sensitive dot-boundary prefix match."""
        for _prio, s, pid in self._dotnet:
            if namespace == s or namespace.startswith(s + "."):
                return pid
        return None

    def match_endpoint(self, text: str):
        for _prio, h, pid, juris in self._eps:
            if h in text:
                scheme = self.region_scheme.get(pid)
                if scheme:
                    juris = _region_jurisdiction(text, scheme) or juris
                return pid, h, juris
        return None
