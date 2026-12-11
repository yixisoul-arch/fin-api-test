"""用例保存校验（环境绑定 / 节点环境 / 接口用例引用）。

从 routers/testcases.py 下沉到 service 层：路由与 MCP 工具共用同一套校验，
避免两边各写一份导致规则失同步。
"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .. import crud, models


def validate_case_env(db: Session, data) -> None:
    """环境严格绑定校验：显式传入 env_id 时须存在（创建/更新共用）"""
    if data.env_id is not None and not crud.get_environment(db, data.env_id):
        raise HTTPException(400, f"绑定的环境不存在: {data.env_id}")


def validate_node_envs(db: Session, case, data) -> None:
    """节点级环境绑定校验（跨系统编排，2026-11-12）：env 须存在，且项目须与
    该节点绑定接口的项目一致（api 为空时与用例项目一致）——相对 path 拼错域
    会全数打偏，宁可在保存期拦下。"""
    node_configs = getattr(data, "node_configs", None) or []
    case_project = getattr(case, "project_id", None) if case is not None else getattr(data, "project_id", None)
    for nc in node_configs:
        if not getattr(nc, "env_id", None):
            continue
        env = crud.get_environment(db, nc.env_id)
        if not env:
            raise HTTPException(400, f"节点 {nc.node_id} 绑定的环境不存在: {nc.env_id}")
        if nc.api_id:
            api = crud.get_api(db, nc.api_id)
            api_project = api.project_id if api else None
        else:
            api_project = case_project
        if env.project_id != api_project:
            raise HTTPException(
                400, f"节点 {nc.node_id} 的环境「{env.name}」(项目 {env.project_id}) "
                     f"与接口所在项目 ({api_project}) 不一致——跨系统节点须绑定接口所属项目的环境")


def validate_node_refs(db: Session, case, data) -> None:
    """接口用例引用校验（完全接管语义，2026-12-10）：

    1. api_id 与 referenced_case_id 互斥；
    2. referenced_case_id 须指向存在的用例，且该用例恰好一个节点（接口用例形态）；
    3. 被引用用例的节点不得再带 referenced_case_id（禁止嵌套，杜绝环）。
    校验失败一律 400 定位到具体节点。
    """
    node_configs = getattr(data, "node_configs", None) or []
    case_id = getattr(case, "id", None) if case is not None else None
    for nc in node_configs:
        ref_id = getattr(nc, "referenced_case_id", None)
        api_id = getattr(nc, "api_id", None)
        if ref_id is not None and api_id is not None:
            raise HTTPException(
                400, f"节点 {nc.node_id} 不能同时绑定接口与引用接口用例"
                     f"（api_id 与 referenced_case_id 互斥）")
        if ref_id is None:
            continue
        if case_id is not None and ref_id == case_id:
            raise HTTPException(400, f"节点 {nc.node_id} 不能引用用例自身")
        ref_case = crud.get_testcase(db, ref_id)
        if not ref_case:
            raise HTTPException(400, f"节点 {nc.node_id} 引用的接口用例不存在: {ref_id}")
        ref_nodes = (db.query(models.CaseNodeConfig)
                     .filter(models.CaseNodeConfig.case_id == ref_id).all())
        if len(ref_nodes) != 1:
            raise HTTPException(
                400, f"节点 {nc.node_id} 引用的用例「{ref_case.name}」不是接口用例"
                     f"（须恰好一个节点，当前 {len(ref_nodes)} 个）")
        if ref_nodes[0].referenced_case_id is not None:
            raise HTTPException(
                400, f"节点 {nc.node_id} 引用的接口用例「{ref_case.name}」的节点"
                     f"又引用了其它接口用例（禁止嵌套）")
