"""接口用例复用（引用语义）——执行期内联展开的单元测试。

核心：节点带 referenced_case_id 时，执行期用被引用接口用例（单节点用例）的唯一
节点配置完全接管（api/提取/断言/等待/契约模板/环境），变量写当前节点命名空间。

引用展开全程走内存缓存（_node_cache/_ref_case_cache/_api_cache），不触发查询；
FakeDb 一旦被查询即抛错——守「预载后执行期零查询」的承诺。
"""
from types import SimpleNamespace

from app.engine.dag_executor import DagExecutor


class FakeDb:
    """最小 Session 替身：引用展开测试预置缓存，不应有任何查询落到这里"""
    def query(self, *_a, **_kw):
        raise AssertionError("引用展开测试预置缓存，不应触发查询")


class MemorySink:
    def __init__(self):
        self.steps = []

    def record_step(self, result):
        self.steps.append(result)


class StubHttpClient:
    def __init__(self, response=None):
        self.headers = {}
        self.session = None
        self.response = response if response is not None else {"code": 200, "data": {"id": 42}}

    def post(self, path, json=None, timeout=None):
        return self.response

    def get(self, path, params=None, timeout=None):
        return self.response


def _executor(sink=None):
    env = SimpleNamespace(variables={}, timeout=5)
    case = SimpleNamespace(id=1, dag_config={"nodes": [], "edges": []})
    return DagExecutor(FakeDb(), case, env, sink=sink)


def _api(**over):
    base = dict(id=10, name="下单", path="/order/create", method="POST",
                request_template={}, api_fields=None, fields=[])
    base.update(over)
    return SimpleNamespace(**base)


def _node_cfg(**over):
    """节点结构配置（SimpleNamespace）：默认裸接口绑定（referenced_case_id=None）"""
    base = dict(case_id=1, node_id="n1", api_id=None, referenced_case_id=None,
                post_extract=None, assertions=None, wait_after_ms=0,
                contract_template_id=None, env_id=None)
    base.update(over)
    return SimpleNamespace(**base)


class TestResolveEffectiveNode:
    def test_plain_node_returns_unchanged(self):
        """未带 referenced_case_id → 原样返回，api 由 config.api_id 解析"""
        config = _node_cfg(api_id=10)
        api = _api()
        ex = _executor()
        ex._api_cache = {10: api}

        eff, resolved_api, err = ex._resolve_effective_node("n1", config)

        assert err is None
        assert eff is config
        assert resolved_api is api

    def test_ref_node_takes_over_all_fields(self):
        """引用节点 → 用被引用用例的 api/提取/断言/等待/模板/环境完全接管"""
        config = _node_cfg(referenced_case_id=5)
        ref_cfg = _node_cfg(case_id=5, node_id="r1", api_id=20,
                            post_extract=[{"name": "order_id", "json_path": "$.data.id"}],
                            assertions=[{"type": "json_path_equals", "path": "$.code", "expected": 0}],
                            wait_after_ms=300, contract_template_id=7, env_id=9)
        api = _api(id=20, name="推送资产", path="/asset")
        ex = _executor()
        ex._ref_case_cache = {5: [ref_cfg]}
        ex._api_cache = {20: api}

        eff, resolved_api, err = ex._resolve_effective_node("n1", config)

        assert err is None
        assert eff is not config
        assert eff.api_id == 20
        assert eff.post_extract == ref_cfg.post_extract
        assert eff.assertions == ref_cfg.assertions
        assert eff.wait_after_ms == 300
        assert eff.contract_template_id == 7
        assert eff.env_id == 9
        assert eff.node_id == "n1"  # 命名空间仍是当前节点，非被引用用例的节点
        assert resolved_api is api

    def test_ref_missing_case_returns_error(self):
        """引用不存在的用例（缓存里无该 case）→ error 非空，api 为 None"""
        config = _node_cfg(referenced_case_id=999)
        ex = _executor()
        ex._ref_case_cache = {}

        eff, api, err = ex._resolve_effective_node("n1", config)

        assert err is not None
        assert "999" in err
        assert api is None

    def test_ref_to_non_single_node_case_returns_error(self):
        """被引用用例有多个节点 → error（接口用例形态须为单节点）"""
        config = _node_cfg(referenced_case_id=5)
        ex = _executor()
        ex._ref_case_cache = {5: [_node_cfg(), _node_cfg()]}

        eff, api, err = ex._resolve_effective_node("n1", config)

        assert err is not None
        assert api is None

    def test_ref_to_nested_case_returns_error(self):
        """被引用用例的节点又引用了别的用例（嵌套）→ error（第一版禁止嵌套）"""
        config = _node_cfg(referenced_case_id=5)
        nested = _node_cfg(case_id=5, referenced_case_id=8)
        ex = _executor()
        ex._ref_case_cache = {5: [nested]}

        eff, api, err = ex._resolve_effective_node("n1", config)

        assert err is not None


class TestExecuteNodeReference:
    def test_referenced_node_executes_with_referenced_api_and_extracts_to_current_ns(self):
        """引用节点执行：请求打到被引用接口，提取的变量写进当前节点命名空间"""
        config = _node_cfg(referenced_case_id=5)
        ref_cfg = _node_cfg(case_id=5, node_id="r1", api_id=20,
                            post_extract=[{"name": "order_id", "json_path": "$.data.id"}])
        api = _api(id=20, name="推送资产", path="/asset")
        sink = MemorySink()
        ex = _executor(sink=sink)
        ex._node_cache = {"n1": config}
        ex._ref_case_cache = {5: [ref_cfg]}
        ex._api_cache = {20: api}
        ex.http_client = StubHttpClient(response={"code": 200, "data": {"id": 42}})

        passed, wait_ms = ex._execute_node(100, "n1", {"id": "n1"})

        assert passed is True
        ev = sink.steps[0]
        assert ev.status == "success"
        assert ev.api_name == "推送资产"  # 来自被引用接口，非节点自身的 api
        assert ev.api_path == "/asset"
        # 变量写当前节点命名空间（下游 {{n1.order_id}} 可取）
        assert ex.context.registry.read("n1", "order_id") == 42

    def test_referenced_node_invalid_ref_emits_failed_step(self):
        """引用无效 → 节点失败事件，error 说明原因（不冒泡拖垮整条执行）"""
        config = _node_cfg(referenced_case_id=999)
        sink = MemorySink()
        ex = _executor(sink=sink)
        ex._node_cache = {"n1": config}
        ex._ref_case_cache = {}
        ex._api_cache = {}

        passed, wait_ms = ex._execute_node(100, "n1", {"id": "n1"})

        assert passed is False
        assert len(sink.steps) == 1
        ev = sink.steps[0]
        assert ev.status == "failed"
        assert "999" in str(ev.response_body)
