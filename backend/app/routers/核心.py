from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import 连接
from app.modules import 桥纽栈, 桥代见证钉

api = APIRouter()


def 行(r):
    return dict(r) if r is not None else None


@api.get("/健康")
def 健康():
    return {"ok": True, "服务": "桥纽"}


@api.get("/总览")
def 总览():
    c = 连接()
    try:
        return 桥纽栈.总览(c)
    finally:
        c.close()


@api.get("/空桩")
def 空桩列表():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 空桩 ORDER BY 名").fetchall()]
    c.close()
    return rows


@api.get("/网域袋")
def 列域():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 网域袋 ORDER BY 入册时, 域号").fetchall()]
    c.close()
    return rows


@api.get("/对端口")
def 列对():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 对端口 ORDER BY 成对时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/桥盘台")
def 列桥():
    c = 连接()
    try:
        return 桥代见证钉.桥盘台行列表(c)
    finally:
        c.close()


@api.get("/挂缆单")
def 列缆():
    c = 连接()
    try:
        return 桥代见证钉.挂缆行列表(c)
    finally:
        c.close()


@api.get("/通断试")
def 列试():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 通断试 ORDER BY 记时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/拆缆账")
def 列拆():
    c = 连接()
    rows = [行(r) for r in c.execute("SELECT * FROM 拆缆账 ORDER BY 记时 DESC").fetchall()]
    c.close()
    return rows


@api.get("/桥纽核")
def 核():
    c = 连接()
    try:
        return 桥纽栈.桥纽核(c)
    finally:
        c.close()


@api.post("/演示清台")
def 清台():
    c = 连接()
    try:
        return 桥纽栈.演示清台(c)
    finally:
        c.close()


@api.post("/演示成对")
def 成对():
    c = 连接()
    try:
        return 桥纽栈.演示成对(c)
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 建桥体(BaseModel):
    域号: str = "域甲"


@api.post("/演示建桥")
def 建桥(body: 建桥体):
    c = 连接()
    try:
        return 桥纽栈.演示建桥(c, body.域号)
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 挂缆体(BaseModel):
    桥号: str = ""
    口名: str = ""


@api.post("/挂缆入桥")
def 挂缆(body: 挂缆体):
    c = 连接()
    try:
        return 桥纽栈.挂缆入桥(c, body.桥号, body.口名)
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 忙体(BaseModel):
    缆号: str = ""


@api.post("/占忙点")
def 占忙(body: 忙体):
    c = 连接()
    try:
        return 桥纽栈.占忙点(c, body.缆号)
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 拆体(BaseModel):
    缆号: str


@api.post("/强拆挂缆")
def 强拆(body: 拆体):
    c = 连接()
    try:
        return 桥纽栈.强拆挂缆(c, body.缆号)
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 试体(BaseModel):
    源口: str = ""
    目标口: str = ""


@api.post("/通断一试")
def 一试(body: 试体):
    c = 连接()
    try:
        return 桥纽栈.通断一试(c, body.源口, body.目标口)
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 升代体(BaseModel):
    桥号: str = "桥-升代"
    新代串: str = ""
    半途拉起: bool = False
    同窗: bool = False


@api.post("/升代")
def 升代(body: 升代体):
    c = 连接()
    try:
        桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (body.桥号,)).fetchone()
        if not 桥:
            raise HTTPException(404, "桥盘不存在")
        新串 = body.新代串 or 桥代见证钉.规范世代串(int(桥["世代"]) + 1)
        同窗 = body.同窗
        if 同窗:
            桥代见证钉.飞行挂抵达(c, body.桥号, f"veth-同窗-{桥代见证钉.uuid4短()}", 同窗=True)
        结果 = 桥代见证钉.升代(c, body.桥号, 新串, 半途拉起=body.半途拉起)
        if not 结果.get("ok"):
            桥代见证钉.见证收口(c, body.桥号)
            return 结果
        return 结果
    except 桥纽栈.桥纽异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


class 收口体(BaseModel):
    桥号: str = "桥-升代"


@api.post("/见证收口")
def 收口(body: 收口体):
    c = 连接()
    try:
        return 桥代见证钉.见证收口(c, body.桥号)
    finally:
        c.close()


class 飞行体(BaseModel):
    桥号: str = "桥-升代"
    口名: str = ""
    同窗: bool = False


@api.post("/飞行挂抵达")
def 飞行抵达(body: 飞行体):
    c = 连接()
    try:
        return 桥代见证钉.飞行挂抵达(c, body.桥号, body.口名, 同窗=body.同窗)
    finally:
        c.close()


class 回包体(BaseModel):
    缆号: str = "F-飞-001"
    见证号: str = ""


@api.post("/飞行挂回包")
def 飞回包(body: 回包体):
    c = 连接()
    try:
        return 桥代见证钉.飞行回包(c, body.缆号, body.见证号)
    finally:
        c.close()


class 跟代体(BaseModel):
    缆号: str = "F-飞-001"


@api.post("/让飞行跟新代")
def 跟新(body: 跟代体):
    c = 连接()
    try:
        return 桥代见证钉.跟新代(c, body.缆号)
    finally:
        c.close()


@api.get("/桥代核")
def 桥代核():
    c = 连接()
    try:
        列表, 问题, 停旧代 = 桥代见证钉.桥代核(c)
        return {
            "核对位": "通过" if not 问题 else "漂移",
            "问题": 问题,
            "停旧代": 停旧代,
            "桥": 列表,
        }
    finally:
        c.close()


@api.get("/桥代对照袋")
def 对照袋():
    c = 连接()
    try:
        return 桥代见证钉.对照袋(c)
    finally:
        c.close()
