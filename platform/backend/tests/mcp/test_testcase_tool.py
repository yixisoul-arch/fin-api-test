"""testcase MCP 工具的测试：list/get/create/update/delete/run 六个 action。

工具直接调 crud/service，不经过 HTTP；用 mcp_server.call_tool 直接调用。
鉴权 user 通过 set_mcp_user 写入 contextvar；db 用 app_client 的内存 SQLite。
"""
import json

import pytest

from app.mcp.auth import set_mcp_user


def _call(action, **kwargs):
    """同步封装 mcp_server.call_tool，返回解析后的 JSON。"""
    import asyncio
    from app.mcp import mcp_server

    args = {"action": action, **kwargs}
    result = asyncio.run(mcp_server.call_tool("testcase", args))
    content = result[0][0]
    text = content.text if hasattr(content, "text") else str(content)
    return json.loads(text)


@pytest.fixture()
def mcp_user(app_client):
    """写入 MCP 鉴权 contextvar，返回 user。"""
    set_mcp_user(app_client.user)
    return app_client.user


@pytest.fixture()
def stage(app_client, mcp_user):
    """单项目舞台：项目 + 默认环境 + 接口，经 HTTP 造数。"""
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
    return SimpleNamespace(client=app_client.client, project=project, env=env, api=api)


def _chain(*node_ids):
    nodes = [{"id": n, "position": {"x": i * 200, "y": 0}, "data": {"label": n}}
             for i, n in enumerate(node_ids)]
    edges = [{"id": f"e_{a}_{b}", "source": a, "target": b} for a, b in zip(node_ids, node_ids[1:])]
    return {"nodes": nodes, "edges": edges}


def test_testcase_tool_listed():
    """testcase 工具已注册。"""
    import asyncio
    from app.mcp import mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    names = [t.name for t in tools]
    assert "testcase" in names


def test_list_returns_json_array(app_client, mcp_user):
    """list action 返回 JSON 数组。"""
    result = _call("list")
    assert isinstance(result, list)


def test_get_missing_case(app_client, mcp_user):
    """get 不存在的用例返回明确错误。"""
    result = _call("get", case_id=99999)
    assert "error" in result


def test_run_missing_case(app_client, mcp_user):
    """run 不存在的用例返回明确错误。"""
    result = _call("run", case_id=99999)
    assert "error" in result


def test_create_and_get(stage, mcp_user):
    """create 建用例，get 能查到。"""
    created = _call("create", name="登录用例", project_id=stage.project["id"],
                    dag_config=_chain("n1"),
                    node_configs=[{"node_id": "n1", "api_id": stage.api["id"]}])
    assert "id" in created
    got = _call("get", case_id=created["id"])
    assert got["name"] == "登录用例"


def test_create_with_referenced_case(stage, mcp_user):
    """create 的 node_configs 带 referenced_case_id：引用单节点接口用例落库。"""
    # 先建一个单节点接口用例
    api_case = _call("create", name="接口用例", project_id=stage.project["id"],
                     dag_config=_chain("r1"),
                     node_configs=[{"node_id": "r1", "api_id": stage.api["id"]}])
    # 再建场景用例引用它
    scene = _call("create", name="场景用例", project_id=stage.project["id"],
                  dag_config=_chain("n1"),
                  node_configs=[{"node_id": "n1", "referenced_case_id": api_case["id"]}])
    assert "id" in scene
    # 校验引用落库
    got = _call("get", case_id=scene["id"])
    assert got["node_configs"][0]["referenced_case_id"] == api_case["id"]


def test_create_rejects_api_id_and_reference_together(stage, mcp_user):
    """api_id 与 referenced_case_id 同给 → 报互斥错误。"""
    api_case = _call("create", name="接口用例", project_id=stage.project["id"],
                     dag_config=_chain("r1"),
                     node_configs=[{"node_id": "r1", "api_id": stage.api["id"]}])
    result = _call("create", name="场景", project_id=stage.project["id"],
                   dag_config=_chain("n1"),
                   node_configs=[{"node_id": "n1", "api_id": stage.api["id"],
                                  "referenced_case_id": api_case["id"]}])
    assert "error" in result
    assert "互斥" in result["error"]


def test_delete_case(stage, mcp_user):
    """delete 删除用例，get 查不到。"""
    created = _call("create", name="待删", project_id=stage.project["id"],
                    dag_config=_chain("n1"),
                    node_configs=[{"node_id": "n1", "api_id": stage.api["id"]}])
    result = _call("delete", case_id=created["id"])
    assert "message" in result or "已删除" in json.dumps(result, ensure_ascii=False)
    got = _call("get", case_id=created["id"])
    assert "error" in got


def test_delete_referenced_case_is_rejected_by_application(stage, mcp_user):
    """不依赖数据库外键：被其他用例引用的接口用例必须由 MCP 应用层阻止删除。"""
    api_case = _call("create", name="接口用例", project_id=stage.project["id"],
                     dag_config=_chain("r1"),
                     node_configs=[{"node_id": "r1", "api_id": stage.api["id"]}])
    scene = _call("create", name="场景用例", project_id=stage.project["id"],
                  dag_config=_chain("n1"),
                  node_configs=[{"node_id": "n1", "referenced_case_id": api_case["id"]}])

    result = _call("delete", case_id=api_case["id"])

    assert "error" in result
    assert scene["id"]
    assert _call("get", case_id=api_case["id"])["id"] == api_case["id"]
    assert _call("get", case_id=scene["id"])["node_configs"][0]["referenced_case_id"] == api_case["id"]


def test_referenced_case_id_has_no_database_foreign_key():
    """引用关系由应用校验维护；数据库列只存 ID，不声明外键。"""
    from app import models

    column = models.CaseNodeConfig.__table__.c.referenced_case_id
    assert not column.foreign_keys
