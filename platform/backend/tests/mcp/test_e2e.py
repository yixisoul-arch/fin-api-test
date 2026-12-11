"""MCP 端到端主链路：建数据集 → 建用例 → run → get 结果 → terminate。

执行发射在「提交线程池」处截断（同 executions 路由测试口径），不起后台线程。
"""
import json

import pytest

from app.mcp.auth import set_mcp_user
from app.services import execution_launcher as launcher


@pytest.fixture()
def launches(monkeypatch):
    calls = []
    monkeypatch.setattr(launcher, "submit_batch_execution",
                        lambda specs, concurrency=4: calls.append([list(specs), concurrency]))
    return calls


@pytest.fixture()
def mcp_user(app_client):
    set_mcp_user(app_client.user)
    return app_client.user


def _call(tool, action, **kwargs):
    import asyncio
    from app.mcp import mcp_server

    args = {"action": action, **kwargs}
    result = asyncio.run(mcp_server.call_tool(tool, args))
    content = result[0][0]
    text = content.text if hasattr(content, "text") else str(content)
    return json.loads(text)


@pytest.fixture()
def stage(app_client, mcp_user):
    from types import SimpleNamespace

    def post(path, payload):
        r = app_client.client.post(path, json=payload)
        assert r.status_code == 200, r.text
        return r.json()

    project = post("/api/projects", {"name": "订单系统"})
    env = post("/api/environments", {"project_id": project["id"], "name": "test",
                                     "base_url": "http://sut", "is_default": True})
    api = post("/api/apis", {"project_id": project["id"], "name": "创建订单", "code": "order_create",
                             "method": "POST", "path": "/order", "fields": []})
    return SimpleNamespace(client=app_client.client, client_factory=app_client.factory,
                           project=project, env=env, api=api)


def _chain(*node_ids):
    nodes = [{"id": n, "position": {"x": i * 200, "y": 0}, "data": {"label": n}}
             for i, n in enumerate(node_ids)]
    edges = [{"id": f"e_{a}_{b}", "source": a, "target": b} for a, b in zip(node_ids, node_ids[1:])]
    return {"nodes": nodes, "edges": edges}


def test_full_chain(stage, mcp_user, launches):
    """E2E：建用例 → run → get 结果 → terminate。"""
    # 1. 建用例（自动建默认数据集并绑定）
    case = _call("testcase", "create", name="下单用例", project_id=stage.project["id"],
                 env_id=stage.env["id"],
                 dag_config=_chain("n1"),
                 node_configs=[{"node_id": "n1", "api_id": stage.api["id"]}])
    assert "id" in case

    # 2. 查数据集（默认数据集已自动绑定），并给它造一行数据（执行需要数据行）
    from app import models
    datasets = _call("dataset", "list", project_id=stage.project["id"])
    bound_ids = [d["id"] for d in datasets if d["case_id"] == case["id"]]
    assert len(bound_ids) == 1
    with stage.client_factory() as db:
        db.add(models.DataSetRow(dataset_id=bound_ids[0], row_index=1, data={"nodes": {}}))
        db.commit()

    # 3. run 触发执行，返回 execution_id
    run = _call("testcase", "run", case_id=case["id"])
    assert "execution_id" in run
    exec_id = run["execution_id"]

    # 4. get 查执行状态（running，因为执行被截断）
    got = _call("execution", "get", exec_id=exec_id)
    assert got["status"] == "running"

    # 5. terminate 终止
    terminated = _call("execution", "terminate", exec_id=exec_id)
    assert terminated["status"] == "terminated"
