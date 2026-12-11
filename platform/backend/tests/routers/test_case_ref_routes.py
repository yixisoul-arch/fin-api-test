"""接口用例复用（引用语义）——路由层保存校验与删除保护测试。

接口用例 = 单节点用例；场景用例的节点带 referenced_case_id 引用它（完全接管）。
保存校验守住：api_id 与 referenced_case_id 互斥、引用须指向存在的单节点用例、
且不嵌套（被引用用例的节点不得再引用别的用例）。
删除保护守住：被引用的接口用例不可删除。
"""
from types import SimpleNamespace

import pytest

from app import models
from app.services.scheduler import scheduler_service


@pytest.fixture()
def stage(app_client):
    """单项目舞台：项目 + 默认环境 + 两个接口"""
    def post(path, payload):
        r = app_client.client.post(path, json=payload)
        assert r.status_code == 200, r.text
        return r.json()

    project = post("/api/projects", {"name": "订单系统"})
    env = post("/api/environments", {"project_id": project["id"], "name": "test",
                                     "base_url": "http://sut", "is_default": True})
    api_a = post("/api/apis", {"project_id": project["id"], "name": "创建订单", "code": "order_create",
                               "method": "POST", "path": "/order", "fields": []})
    api_b = post("/api/apis", {"project_id": project["id"], "name": "查询订单", "code": "order_query",
                               "method": "GET", "path": "/order/{id}", "fields": []})
    return SimpleNamespace(client=app_client.client, factory=app_client.factory,
                           project=project, env=env, api_a=api_a, api_b=api_b)


def _chain(*node_ids):
    nodes = [{"id": n, "position": {"x": i * 200, "y": 0}, "data": {"label": n}}
             for i, n in enumerate(node_ids)]
    edges = [{"id": f"e_{a}_{b}", "source": a, "target": b} for a, b in zip(node_ids, node_ids[1:])]
    return {"nodes": nodes, "edges": edges}


def _nc(node_id, api_id=None, **extra):
    return {"node_id": node_id, "api_id": api_id, **extra}


def _case(stage, name, *, dag=None, node_configs=(), env_id=None):
    payload = {"project_id": stage.project["id"], "name": name,
               "dag_config": dag or _chain(), "node_configs": list(node_configs)}
    if env_id is not None:
        payload["env_id"] = env_id
    r = stage.client.post("/api/testcases", json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def _node_configs(stage, case_id):
    """{node_id: (api_id, referenced_case_id)}"""
    with stage.factory() as db:
        rows = db.query(models.CaseNodeConfig).filter(models.CaseNodeConfig.case_id == case_id).all()
        return {r.node_id: (r.api_id, r.referenced_case_id) for r in rows}


def _api_case(stage, name="创建订单接口用例"):
    """单节点接口用例：绑 api_a，带提取与断言"""
    return _case(stage, name, dag=_chain("r1"), node_configs=[
        _nc("r1", stage.api_a["id"],
            post_extract=[{"name": "order_id", "source": "json", "jsonpath": "$.data.id"}],
            assertions=[{"type": "response_status_equals", "expected": 200}])])


class TestReferenceSaveGuards:
    def test_rejects_api_id_and_reference_together(self, stage):
        api_case = _api_case(stage)
        r = stage.client.post("/api/testcases", json={
            "project_id": stage.project["id"], "name": "场景", "dag_config": _chain("n1"),
            "node_configs": [_nc("n1", stage.api_a["id"], referenced_case_id=api_case["id"])]})
        assert r.status_code == 400
        assert "互斥" in r.json()["detail"]

    def test_rejects_missing_referenced_case(self, stage):
        r = stage.client.post("/api/testcases", json={
            "project_id": stage.project["id"], "name": "场景", "dag_config": _chain("n1"),
            "node_configs": [_nc("n1", referenced_case_id=99999)]})
        assert r.status_code == 400
        assert "不存在" in r.json()["detail"]

    def test_rejects_multi_node_referenced_case(self, stage):
        multi = _case(stage, "多节点", dag=_chain("a", "b"),
                      node_configs=[_nc("a", stage.api_a["id"]), _nc("b", stage.api_b["id"])])
        r = stage.client.post("/api/testcases", json={
            "project_id": stage.project["id"], "name": "场景", "dag_config": _chain("n1"),
            "node_configs": [_nc("n1", referenced_case_id=multi["id"])]})
        assert r.status_code == 400
        assert "接口用例" in r.json()["detail"]

    def test_rejects_nested_reference(self, stage):
        """被引用用例的节点又引用了别的用例（嵌套）→ 拒绝。

        接口用例须是「节点绑接口」的单节点用例；「节点引用别的用例」的单节点用例
        不是接口用例，不能再被引用（杜绝环）。"""
        api_case_a = _api_case(stage, "接口用例A")
        # 中间用例：单节点但节点引用 A（非绑接口），不是合法接口用例
        mid = _case(stage, "中间", dag=_chain("m1"),
                    node_configs=[_nc("m1", referenced_case_id=api_case_a["id"])])
        r = stage.client.post("/api/testcases", json={
            "project_id": stage.project["id"], "name": "嵌套", "dag_config": _chain("n1"),
            "node_configs": [_nc("n1", referenced_case_id=mid["id"])]})
        assert r.status_code == 400
        assert "嵌套" in r.json()["detail"]

    def test_rejects_self_reference_on_update(self, stage):
        """更新用例时节点引用用例自身 → 400（防 self-loop）"""
        case = _case(stage, "自引用", dag=_chain("n1"),
                     node_configs=[_nc("n1", stage.api_a["id"])])
        r = stage.client.put(f"/api/testcases/{case['id']}", json={
            "dag_config": _chain("n1"),
            "node_configs": [_nc("n1", referenced_case_id=case["id"])]})
        assert r.status_code == 400
        assert "自身" in r.json()["detail"]

    def test_accepts_and_persists_valid_reference(self, stage):
        api_case = _api_case(stage)
        scene = _case(stage, "下单场景", dag=_chain("n1", "n2"), node_configs=[
            _nc("n1", referenced_case_id=api_case["id"]),
            _nc("n2", stage.api_b["id"])])
        ncs = _node_configs(stage, scene["id"])
        assert ncs["n1"] == (None, api_case["id"])  # api_id 空、referenced_case_id 落库
        assert ncs["n2"] == (stage.api_b["id"], None)


class TestReferenceDeleteGuard:
    def test_rejects_delete_of_referenced_case(self, stage, monkeypatch):
        monkeypatch.setattr(scheduler_service, "remove", lambda *a: None)
        api_case = _api_case(stage)
        _case(stage, "下单场景", dag=_chain("n1"),
              node_configs=[_nc("n1", referenced_case_id=api_case["id"])])
        r = stage.client.delete(f"/api/testcases/{api_case['id']}")
        assert r.status_code == 400
        assert "引用" in r.json()["detail"]
        with stage.factory() as db:
            assert db.get(models.TestCase, api_case["id"]) is not None

    def test_allows_delete_of_unreferenced_case(self, stage, monkeypatch):
        monkeypatch.setattr(scheduler_service, "remove", lambda *a: None)
        api_case = _api_case(stage)
        r = stage.client.delete(f"/api/testcases/{api_case['id']}")
        assert r.status_code == 200, r.text
        with stage.factory() as db:
            assert db.get(models.TestCase, api_case["id"]) is None


class TestReferenceVariablePropagation:
    def test_downstream_can_reference_referenced_case_variable(self, stage):
        """下游节点引用接口用例产出的变量 → 保存数据集不误判悬空。

        接口用例提取 order_id；场景用例 n1 引用它、n2 引用 {{n1.order_id}}。
        静态校验须把被引用用例的提取名展开进 n1 的产出集，否则误判悬空拒绝保存。"""
        api_case = _api_case(stage)  # 提取 order_id
        scene = _case(stage, "下单场景", dag=_chain("n1", "n2"), node_configs=[
            _nc("n1", referenced_case_id=api_case["id"]),
            _nc("n2", stage.api_b["id"])])
        ds_id = scene["bound_dataset_ids"][0]
        r = stage.client.put(f"/api/datasets/{ds_id}/node-config", json={
            "node_id": "n2",
            "params": {"body": {"oid": {"source": "ref", "node_id": "n1", "var_path": "order_id"}}}})
        assert r.status_code == 200, r.text

    def test_params_view_exposes_referenced_case_variable(self, stage):
        """参数视图里引用节点的 productions 含被引用用例的提取变量名"""
        api_case = _api_case(stage)
        scene = _case(stage, "下单场景", dag=_chain("n1", "n2"), node_configs=[
            _nc("n1", referenced_case_id=api_case["id"]),
            _nc("n2", stage.api_b["id"])])
        ds_id = scene["bound_dataset_ids"][0]
        view = stage.client.get(f"/api/datasets/{ds_id}/params-view").json()
        by_node = {n["node_id"]: n for n in view["nodes"]}
        assert "order_id" in by_node["n1"]["productions"]
