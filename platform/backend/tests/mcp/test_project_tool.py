"""project MCP 工具的测试：list/get/create/update/delete 五个 action。"""
import json

import pytest

from app import models
from app.mcp.auth import set_mcp_user
from app.services import scheduler


def _call(action, **kwargs):
    import asyncio

    from app.mcp import mcp_server

    args = {"action": action, **kwargs}
    result = asyncio.run(mcp_server.call_tool("project", args))
    content = result[0][0]
    text = content.text if hasattr(content, "text") else str(content)
    return json.loads(text)


@pytest.fixture()
def mcp_user(app_client):
    set_mcp_user(app_client.user)
    return app_client.user


def test_project_tool_listed():
    import asyncio

    from app.mcp import mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    names = [t.name for t in tools]
    assert "project" in names


def test_create_and_get_project(app_client, mcp_user):
    created = _call("create", name="订单系统", description="下单与履约")
    assert "id" in created
    got = _call("get", project_id=created["id"])
    assert got["name"] == "订单系统"
    assert got["description"] == "下单与履约"


def test_list_projects(app_client, mcp_user):
    _call("create", name="项目A")
    _call("create", name="项目B")
    result = _call("list")
    assert isinstance(result, list)
    assert len(result) == 2


def test_update_project(app_client, mcp_user):
    created = _call("create", name="旧名", description="原描述")
    result = _call("update", project_id=created["id"], name="新名")
    assert result["name"] == "新名"
    # 未传字段不更新：description 保持原值
    assert result["description"] == "原描述"


def test_get_missing_project(app_client, mcp_user):
    result = _call("get", project_id=99999)
    assert "error" in result


def test_delete_project(app_client, mcp_user):
    created = _call("create", name="待删项目")
    result = _call("delete", project_id=created["id"])
    assert "已删除" in json.dumps(result, ensure_ascii=False)
    got = _call("get", project_id=created["id"])
    assert "error" in got


def test_delete_refused_when_foreign_case_references(app_client, mcp_user, monkeypatch):
    """项目 A 的接口被项目 B 的用例节点引用时，删除 A 应被拒绝（ResourceInUseError）。"""
    removed_jobs = []
    monkeypatch.setattr(scheduler.scheduler_service, "remove", removed_jobs.append)

    a = _call("create", name="A系统")
    b = _call("create", name="B系统")
    with app_client.factory() as db:
        api = models.ApiDefinition(project_id=a["id"], name="创建订单", code="order_create",
                                   path="/order")
        db.add(api)
        db.flush()
        foreign_case = models.TestCase(project_id=b["id"], name="跨系统-下单",
                                       dag_config={"nodes": [], "edges": []})
        db.add(foreign_case)
        db.flush()
        db.add(models.CaseNodeConfig(case_id=foreign_case.id, node_id="nx", api_id=api.id))
        db.commit()

    result = _call("delete", project_id=a["id"])

    assert "error" in result
    assert "A系统" in result["error"]
    assert removed_jobs == []
