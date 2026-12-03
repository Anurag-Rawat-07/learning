# =====================================================================
# FILE:        src/frugalia/core/k8s_client.py
# PURPOSE:     Everything Frugalia needs from the Kubernetes API, as plain functions:
#              loading credentials, API client getters, quantity parsing/formatting
#              ("250m", "512Mi"), and small read helpers (deployment requests, mounted PVCs,
#              ready endpoints, label-selector matching). Tools never parse raw objects twice.
# SRS:         FR-DATA-1, FR-DATA-3, FR-RS-4, FR-ZR-1, FR-ZR-2, FR-SP-1
# MILESTONE:   M3 (quantity functions), M4 (API helpers)
# LEARN FIRST: Kubernetes resource quantities (m, Mi, Gi, G), Deployments/ReplicaSets/Pods,
#              label selectors, EndpointSlices, in-cluster config vs kubeconfig
#              (Study Guide ch. 2 "Kubernetes objects"; Free Ed. ch. 5)
# DEPENDS ON:  kubernetes (client, config, utils.parse_quantity), frugalia.log
# USED BY:     every tool; tests/unit/test_quantities.py; tests/conftest.py factories imitate
#              the objects these functions read
# FUNCTIONS:
#   load_kube() -> None
#     WHAT:  loads in-cluster credentials, else ~/.kube/config. Sets module flag _loaded.
#     WHY:   same code works in the pod (ServiceAccount) and on the laptop (make run-local).
#     HOW:   1. return if _loaded  2. try load_incluster_config  3. except -> load_kube_config
#            4. if both fail, log a warning (tests have no cluster) and leave _loaded False.
#     EDGE:  called at import AND lazily by the *_api() getters, so a failed import-time load
#            does not break unit tests; the real error surfaces on first real API call.
#     TEST:  indirectly (unit tests monkeypatch the helpers, so no cluster is touched).
#   core_api() / apps_api() / policy_api() / discovery_api() -> client objects
#     WHAT:  CoreV1Api, AppsV1Api, PolicyV1Api, DiscoveryV1Api.
#     WHY:   one place that guarantees load_kube() ran; tests monkeypatch these.
#     HOW:   load_kube(); return client.XxxApi().   EDGE: none.   TEST: test_apply_patch.py fakes apps_api.
#   parse_cpu(q: str | None) -> float   (cores)
#     WHAT:  "250m" -> 0.25, "1" -> 1.0, None -> 0.0.
#     HOW:   float(parse_quantity(q)).   EDGE: None/"" -> 0.0 (container without requests).
#     TEST:  test_quantities.py.
#   parse_mem(q: str | None) -> float   (bytes)
#     WHAT:  "512Mi" -> 536870912.0, "1G" -> 1e9, None -> 0.0.   TEST: test_quantities.py.
#   fmt_cpu(cores: float) -> str
#     WHAT:  rounds UP to 10m steps, min "10m": 0.144 -> "150m".
#     WHY:   requests like "143.7m" are ugly; rounding UP never under-provisions.
#     HOW:   millis = max(10, ceil(round(cores*100, 6)) * 10).
#     EDGE:  float noise: 0.15*100 = 15.000000000000002 -> round(...,6) first, else "160m".
#     TEST:  test_quantities.py (0.144 -> "150m", 0.15 -> "150m", 0 -> "10m").
#   fmt_mem(n_bytes: float) -> str
#     WHAT:  rounds UP to 64Mi steps, min "64Mi": 234Mi -> "256Mi".   HOW: same idea as fmt_cpu.
#     TEST:  test_quantities.py.
#   age_days(created) -> int
#     WHAT:  whole days since a creation timestamp (timezone-aware datetime). None -> 0.
#   list_deployments(ns: str) -> list[V1Deployment]
#   list_pods(ns: str | None) -> list[V1Pod]   (None = all namespaces)
#   list_pvcs(ns) / list_services(ns) / list_pvs() / list_nodes() / list_pdbs(ns) -> list
#     WHAT:  one-line wrappers around the matching list_* API calls (.items only).
#     WHY:   tools call these instead of the raw API, so unit tests can monkeypatch ONE plain
#            function that returns a list of SimpleNamespace objects (tests/conftest.py).
#     TEST:  test_zombies.py, test_spot_candidates.py monkeypatch them.
#   container_requests(containers: list) -> dict[str, tuple[float, float]]
#     WHAT:  container name -> (cpu cores, memory bytes) from resources.requests.
#     EDGE:  resources None or requests None -> (0.0, 0.0).
#   deployment_requests(ns: str) -> dict[str, dict]
#     WHAT:  {deployment: {"replicas", "age_days", "pods": [names], "containers": {name: (cpu, mem)}}}.
#     WHY:   analyze_rightsizing needs requests per container and which pods belong to which
#            deployment (Prometheus reports per POD).
#     HOW:   1. list deployments and pods once  2. per deployment, pods whose labels match
#            spec.selector.matchLabels  3. read container requests.
#     EDGE:  replicas None -> 1 (API default); container without resources -> (0.0, 0.0).
#     TEST:  test_rightsizing.py monkeypatches this function's output.
#   mounted_pvcs(ns: str | None) -> set[tuple[str, str]]
#     WHAT:  {(namespace, claimName)} for every PVC referenced by any pod.
#     TEST:  test_zombies.py.
#   has_ready_endpoints(ns: str, service: str) -> bool
#     WHAT:  True if any EndpointSlice of the service has an endpoint with ready=True.
#     WHY:   a LoadBalancer with no ready backends costs money and serves nothing.
#     EDGE:  conditions.ready may be None ("unknown") -> treated as not ready.
#     TEST:  test_zombies.py.
#   selector_matches(match_labels: dict | None, labels: dict) -> bool
#     WHAT:  subset check: every key/value of the selector is in labels. None -> False.
#     EDGE:  {} -> True (policy/v1: an empty PDB selector selects every pod in the namespace).
#     TEST:  test_spot_candidates.py.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/k8s_client.py
#   uv run pytest tests/unit/test_quantities.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Kubernetes helpers: credentials, API getters, quantities and small read functions."""
#
# import datetime as dt
# import math
#
# from kubernetes import client, config
# from kubernetes.utils import parse_quantity
#
# from frugalia.log import get_logger
#
# log = get_logger(__name__)
#
# MI = 1024 * 1024
# MEM_STEP = 64 * MI  # memory recommendations are multiples of 64Mi
#
# # # Module flag: True once credentials are loaded. A module-level variable is the simplest
# # # "do it once" mechanism; no class or singleton needed.
# _loaded = False
#
#
# def load_kube() -> None:
#     """Load in-cluster credentials, falling back to the local kubeconfig."""
#     global _loaded
#     if _loaded:
#         return
#     try:
#         config.load_incluster_config()  # inside a pod: uses the ServiceAccount token
#     except config.ConfigException:
#         try:
#             config.load_kube_config()  # on the laptop: ~/.kube/config, current context
#         except Exception as exc:  # no cluster at all (unit tests, CI)
#             log.warning(f"kubernetes config not loaded: {exc}")
#             return
#     _loaded = True
#
#
# # # Try once at import time; harmless if it fails (see EDGE in the header).
# load_kube()
#
#
# def core_api() -> client.CoreV1Api:
#     """Pods, services, PVCs, PVs, nodes, namespaces."""
#     load_kube()
#     return client.CoreV1Api()
#
#
# def apps_api() -> client.AppsV1Api:
#     """Deployments (read + patch)."""
#     load_kube()
#     return client.AppsV1Api()
#
#
# def policy_api() -> client.PolicyV1Api:
#     """PodDisruptionBudgets."""
#     load_kube()
#     return client.PolicyV1Api()
#
#
# def discovery_api() -> client.DiscoveryV1Api:
#     """EndpointSlices."""
#     load_kube()
#     return client.DiscoveryV1Api()
#
#
# # # ---------- quantities ----------
# def parse_cpu(q: str | None) -> float:
#     """Return CPU cores: '250m' -> 0.25, '2' -> 2.0, None -> 0.0."""
#     if not q:
#         return 0.0
#     return float(parse_quantity(q))
#
#
# def parse_mem(q: str | None) -> float:
#     """Return bytes: '512Mi' -> 536870912.0, '1G' -> 1e9, None -> 0.0."""
#     if not q:
#         return 0.0
#     return float(parse_quantity(q))
#
#
# def fmt_cpu(cores: float) -> str:
#     """Round UP to a multiple of 10m (minimum 10m): 0.144 -> '150m'."""
#     # # cores*100 counts "tens of millicores". round(..., 6) removes float noise such as
#     # # 15.000000000000002 before ceil, otherwise 0.15 would become 160m.
#     millis = math.ceil(round(cores * 100, 6)) * 10
#     return f"{max(10, millis)}m"
#
#
# def fmt_mem(n_bytes: float) -> str:
#     """Round UP to a multiple of 64Mi (minimum 64Mi): 234Mi -> '256Mi'."""
#     steps = math.ceil(round(n_bytes / MEM_STEP, 6))
#     return f"{max(1, steps) * 64}Mi"
#
#
# def age_days(created: dt.datetime | None) -> int:
#     """Whole days since `created` (a timezone-aware datetime); None -> 0."""
#     if created is None:
#         return 0
#     return (dt.datetime.now(dt.timezone.utc) - created).days
#
#
# # # ---------- reads ----------
# def list_deployments(ns: str) -> list:
#     """All Deployments in a namespace."""
#     return apps_api().list_namespaced_deployment(ns).items
#
#
# def list_pods(ns: str | None) -> list:
#     """Pods in one namespace, or in all namespaces when ns is None."""
#     if ns is None:
#         return core_api().list_pod_for_all_namespaces().items
#     return core_api().list_namespaced_pod(ns).items
#
#
# def list_pvcs(ns: str | None) -> list:
#     """PersistentVolumeClaims in one namespace, or all namespaces when ns is None."""
#     if ns is None:
#         return core_api().list_persistent_volume_claim_for_all_namespaces().items
#     return core_api().list_namespaced_persistent_volume_claim(ns).items
#
#
# def list_services(ns: str | None) -> list:
#     """Services in one namespace, or all namespaces when ns is None."""
#     if ns is None:
#         return core_api().list_service_for_all_namespaces().items
#     return core_api().list_namespaced_service(ns).items
#
#
# def list_pvs() -> list:
#     """All PersistentVolumes (cluster-scoped)."""
#     return core_api().list_persistent_volume().items
#
#
# def list_nodes() -> list:
#     """All Nodes (cluster-scoped)."""
#     return core_api().list_node().items
#
#
# def list_pdbs(ns: str) -> list:
#     """PodDisruptionBudgets in a namespace."""
#     return policy_api().list_namespaced_pod_disruption_budget(ns).items
#
#
# def container_requests(containers: list) -> dict[str, tuple[float, float]]:
#     """Map container name -> (cpu cores, memory bytes) from resources.requests."""
#     result: dict[str, tuple[float, float]] = {}
#     for c in containers:
#         requests = (c.resources.requests if c.resources else None) or {}
#         result[c.name] = (parse_cpu(requests.get("cpu")), parse_mem(requests.get("memory")))
#     return result
#
#
# def deployment_requests(ns: str) -> dict[str, dict]:
#     """Per deployment: replicas, age, its pod names and per-container requests."""
#     pods = list_pods(ns)  # one API call, then match in memory
#     result: dict[str, dict] = {}
#     for dep in list_deployments(ns):
#         match_labels = dep.spec.selector.match_labels
#         pod_names = [p.metadata.name for p in pods
#                      if selector_matches(match_labels, p.metadata.labels or {})]
#         result[dep.metadata.name] = {
#             "replicas": dep.spec.replicas if dep.spec.replicas is not None else 1,
#             "age_days": age_days(dep.metadata.creation_timestamp),
#             "pods": pod_names,
#             "containers": container_requests(dep.spec.template.spec.containers),
#         }
#     return result
#
#
# def mounted_pvcs(ns: str | None) -> set[tuple[str, str]]:
#     """Set of (namespace, claim name) referenced by any pod's volumes."""
#     mounted: set[tuple[str, str]] = set()
#     for pod in list_pods(ns):
#         for volume in pod.spec.volumes or []:
#             if volume.persistent_volume_claim:
#                 mounted.add((pod.metadata.namespace, volume.persistent_volume_claim.claim_name))
#     return mounted
#
#
# def has_ready_endpoints(ns: str, service: str) -> bool:
#     """True if any EndpointSlice of the service has a ready endpoint."""
#     # # EndpointSlices carry the label kubernetes.io/service-name=<service>.
#     selector = f"kubernetes.io/service-name={service}"
#     slices = discovery_api().list_namespaced_endpoint_slice(ns, label_selector=selector).items
#     for endpoint_slice in slices:
#         for endpoint in endpoint_slice.endpoints or []:
#             if endpoint.conditions and endpoint.conditions.ready:
#                 return True
#     return False
#
#
# def selector_matches(match_labels: dict | None, labels: dict) -> bool:
#     """True if every key/value in match_labels is present in labels. None -> False."""
#     if match_labels is None:
#         return False
#     for key, value in match_labels.items():
#         if labels.get(key) != value:
#             return False
#     return True
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - math.ceil(cores * 100) without round(): 0.15 -> "160m" because of float noise.
# - Mixing Mi (2^20) and M (10^6): parse_quantity handles both; never hand-parse suffixes.
# - Calling load_kube_config() unconditionally at import: every unit test then needs a cluster.
# - Treating EndpointSlice conditions.ready=None as ready. None means "unknown" -> not ready.
# - Ignoring matchExpressions in selectors: fine for the lab, but note it as a limitation.
# =====================================================================
