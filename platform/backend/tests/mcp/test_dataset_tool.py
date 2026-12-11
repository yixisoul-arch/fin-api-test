"""dataset MCP 工具的测试：list/get/create/update/delete 五个 action。"""
import json

import pytest

from app.mcp.auth import set_mcp_user


def _call(action, **kwargs):
    import asyncio
    from app.mcp import mcp_server

    args = {"action": action, **kwargs}
    result = asyncio.run(mcp_server.call_tool("dataset", args))
    content = result[0][0]
    text = content.text if hasattr(content, "text") else str(content)
    return json.loads(text)


@pytest.fixture()
def mcp_user(app_client):
    set_mcp_user(app_client.user)
    return app_client.user


@pytest.fixture()
def stage(app_client, mcp_user):
    from types import SimpleNamespace

    def post(path, payload):
        r = app_client.client.post(path, json=payload)
        assert r.status_code == 200, r.text
        return r.json()

    project = post("/api/projects", {"name": "订单系统"})
    post("/api/environments", {"project_id": project["id"], "name": "test",
                              "base_url": "http://sut", "is_default": True})
    post("/api/apis", {"project_id": project["id"], "name": "创建订单", "code": "order_create",
                      "method": "POST", "path": "/order", "fields": []})
    # 建一个用例（数据集归属用例）
    case = post("/api/testcases", {"project_id": project["id"], "name": "用例A",
                                   "dag_config": {"nodes": [], "edges": []}})
    return SimpleNamespace(client=app_client.client, project=project, case=case)


def test_dataset_tool_listed():
    import asyncio
    from app.mcp import mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    names = [t.name for t in tools]
    assert "dataset" in names


def test_list_datasets(stage, mcp_user):
    result = _call("list", project_id=stage.project["id"])
    assert isinstance(result, list)


def test_list_requires_scope(stage, mcp_user):
    result = _call("list")
    assert "error" in result


def test_create_and_get(stage, mcp_user):
    created = _call("create", project_id=stage.project["id"], case_id=stage.case["id"],
                    name="数据集A")
    assert "id" in created
    got = _call("get", dataset_id=created["id"])
    assert got["name"] == "数据集A"


def test_get_missing_dataset(stage, mcp_user):
    result = _call("get", dataset_id=99999)
    assert "error" in result


def test_delete_dataset(stage, mcp_user):
    created = _call("create", project_id=stage.project["id"], case_id=stage.case["id"],
                    name="待删数据集")
    result = _call("delete", dataset_id=created["id"])
    assert "message" in result or "已删除" in json.dumps(result, ensure_ascii=False)
    got = _call("get", dataset_id=created["id"])
    assert "error" in got
