"""api MCP 工具的测试：接口定义 CRUD（list/get/create/update/delete/copy）
与接口分组（list_groups/create_group/update_group/delete_group）。
"""
import json

import pytest

from app.mcp.auth import set_mcp_user


def _call(action, **kwargs):
    import asyncio

    from app.mcp import mcp_server

    args = {"action": action, **kwargs}
    result = asyncio.run(mcp_server.call_tool("api", args))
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
    return SimpleNamespace(client=app_client.client, project=project)


def test_api_tool_listed():
    import asyncio

    from app.mcp import mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    names = [t.name for t in tools]
    assert "api" in names


# ============ 接口定义本体 ============
def test_create_and_get_api(stage, mcp_user):
    created = _call("create", project_id=stage.project["id"], name="创建订单",
                    code="order_create", method="POST", path="/order")
    assert "id" in created
    got = _call("get", api_id=created["id"])
    assert got["name"] == "创建订单"
    assert got["code"] == "order_create"


def test_list_apis(stage, mcp_user):
    _call("create", project_id=stage.project["id"], name="接口A", code="a",
          method="GET", path="/a")
    _call("create", project_id=stage.project["id"], name="接口B", code="b",
          method="POST", path="/b")
    result = _call("list", project_id=stage.project["id"])
    assert isinstance(result, list)
    assert len(result) == 2


def test_update_api(stage, mcp_user):
    created = _call("create", project_id=stage.project["id"], name="旧名", code="c",
                    method="GET", path="/c")
    result = _call("update", api_id=created["id"], name="新名")
    assert result["name"] == "新名"
    # 未传字段不更新：method 仍为 GET
    assert result["method"] == "GET"


def test_delete_api(stage, mcp_user):
    created = _call("create", project_id=stage.project["id"], name="待删", code="d",
                    method="GET", path="/d")
    result = _call("delete", api_id=created["id"])
    assert "message" in result or "已删除" in json.dumps(result, ensure_ascii=False)
    got = _call("get", api_id=created["id"])
    assert "error" in got


def test_copy_api(stage, mcp_user):
    created = _call("create", project_id=stage.project["id"], name="源接口", code="src",
                    method="POST", path="/src")
    result = _call("copy", api_id=created["id"])
    assert result["id"] != created["id"]
    assert result["name"] == "源接口_copy"
    assert result["code"] == "src_copy"


def test_get_missing_api(stage, mcp_user):
    result = _call("get", api_id=99999)
    assert "error" in result


def test_create_duplicate_code(stage, mcp_user):
    _call("create", project_id=stage.project["id"], name="接口A", code="dup",
          method="GET", path="/a")
    result = _call("create", project_id=stage.project["id"], name="接口B", code="dup",
                   method="GET", path="/b")
    assert "error" in result


# ============ 接口分组 ============
def test_group_crud(stage, mcp_user):
    created = _call("create_group", project_id=stage.project["id"], name="登录组")
    assert "id" in created
    got = _call("list_groups", project_id=stage.project["id"])
    assert isinstance(got, list)
    assert any(g["name"] == "登录组" for g in got)
    updated = _call("update_group", group_id=created["id"], name="改名组")
    assert updated["name"] == "改名组"
    deleted = _call("delete_group", group_id=created["id"])
    assert "已删除" in json.dumps(deleted, ensure_ascii=False)


def test_delete_group_with_apis_blocked(stage, mcp_user):
    group = _call("create_group", project_id=stage.project["id"], name="非空组")
    _call("create", project_id=stage.project["id"], name="组内接口", code="g1",
          method="GET", path="/g1", group_id=group["id"])
    result = _call("delete_group", group_id=group["id"])
    assert "error" in result
