"""飞行桥摘要冻结：升代那笔飞行挂，摘要/见证必须钉在升代前见证上。"""
from app.modules import 桥代见证钉

主桥 = "桥-升代"


def _核(client):
    return client.get("/桥代核").json()


def test_预置飞行挂停旧代_后续新挂可跟新代(client):
    核 = _核(client)
    桥 = next(b for b in 核["桥"] if b["桥号"] == 主桥)
    assert 桥["世代"] == 3
    assert 桥["见证有无"] is True
    assert 桥["飞行占用"] == 1
    assert 桥["飞行缆"] == ["F-飞-001"]
    assert 桥["停旧代"] == []  # 未升代时飞行挂就在当前代
    before = client.get("/挂缆单").json()
    飞 = next(r for r in before if r["缆号"] == "F-飞-001")
    续 = next(r for r in before if r["缆号"] == "缆-后续-001")
    assert 飞["代钉"] == 3
    assert 飞["飞行"] == "飞"
    assert 续["代钉"] == 3 and 续["飞行"] == "—"

    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["ok"] is True
    assert 升["新代"] == 4
    assert "F-飞-001" in 升["停旧代"]
    assert "缆-后续-001" in 升["抬后续"]

    after = client.get("/挂缆单").json()
    新飞 = next(r for r in after if r["缆号"] == "F-飞-001")
    新续 = next(r for r in after if r["缆号"] == "缆-后续-001")
    # 飞行挂所见摘要不随新代漂：仍是代 3 见证。
    assert 新飞["代钉"] == 3
    assert 新飞["见证号"] == 桥代见证钉.见证名(主桥, 3)
    assert 新飞["桥摘要"] == 桥代见证钉.世代摘要(主桥, 3)
    # 后续新挂可以跟新代。
    assert 新续["代钉"] == 4
    assert 新续["见证号"] == 桥代见证钉.见证名(主桥, 4)
    assert 新续["桥摘要"] == 桥代见证钉.世代摘要(主桥, 4)

    核 = _核(client)
    桥 = next(b for b in 核["桥"] if b["桥号"] == 主桥)
    assert 核["核对位"] == "通过"
    assert 桥["世代摘要"] == 桥代见证钉.世代摘要(主桥, 4)
    assert "F-飞-001" in 核["停旧代"]


def test_审计点出停在旧代的挂缆(client):
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["停旧代"] == ["F-飞-001"]
    核 = _核(client)
    assert 核["停旧代"] == ["F-飞-001"]
    桥 = next(b for b in 核["桥"] if b["桥号"] == 主桥)
    assert 桥["停旧代"] == ["F-飞-001"]
    assert 桥["飞行缆"] == ["F-飞-001"]


def test_飞行回包有见证放行(client):
    r = client.post("/飞行挂回包", json={"缆号": "F-飞-001", "见证号": "桥见-桥-升代-代3"}).json()
    assert r["ok"] is True


def test_飞行回包缺见证整拒_固定错码(client):
    r = client.post("/飞行挂回包", json={"缆号": "F-飞-001", "见证号": ""}).json()
    assert r["ok"] is False
    assert r["错码"] == "飞行桥见证空"
    assert r["整拒"] is True


def test_抽掉见证后让飞行跟新代必红(client):
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["ok"] is True
    # 临场抽掉 F-飞 的见证号（模拟见证丢失）。
    from app.db import 连接

    c = 连接()
    c.execute("UPDATE 挂缆单 SET 见证号='' WHERE 缆号='F-飞-001'")
    c.commit()
    c.close()
    r = client.post("/让飞行跟新代", json={"缆号": "F-飞-001"}).json()
    assert r["ok"] is False
    assert r["错码"] == "飞行桥见证空"
