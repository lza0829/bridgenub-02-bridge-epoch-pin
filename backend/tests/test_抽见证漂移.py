"""抽见证漂移：见证半写回滚、双权威、邻桥串、手改世代串、无见证放行。"""
import json

from app.modules import 桥代见证钉

主桥 = "桥-升代"


def test_升代瞬间飞行挂抵达_同窗失败闭(client):
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4", "同窗": True}).json()
    assert 升["ok"] is False
    assert 升["错码"] == "升代飞行同窗"
    # 失败闭：世代与水位都没抬。
    assert 升["世代"] == 3
    assert 升["水位"] == 3
    核 = client.get("/桥代核").json()
    桥 = next(b for b in 核["桥"] if b["桥号"] == 主桥)
    assert 桥["世代"] == 3


def test_见证半写拉起退回升代前水位(client):
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4", "半途拉起": True}).json()
    assert 升["ok"] is False
    assert 升["错码"] == "见证半写回滚"
    assert 升["水位"] == 3
    # 半写见证被收口清除，不留半截。
    c_路 = "/桥代核"
    核 = client.get(c_路).json()
    桥 = next(b for b in 核["桥"] if b["桥号"] == 主桥)
    assert 桥["世代"] == 3
    assert 桥["水位"] == 3
    assert 桥["见证有无"] is True
    assert 桥["问题"] == []


def test_阵列双权威即错(client):
    from app.db import 连接

    c = 连接()
    # 见证册线桥又被挂上冻结代 → 双权威。
    c.execute("UPDATE 桥盘台 SET 冻结代=3 WHERE 桥号=?", (主桥,))
    c.commit()
    c.close()
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["ok"] is False
    assert 升["错码"] == "桥代双权威"
    核 = client.get("/桥代核").json()
    桥 = next(b for b in 核["桥"] if b["桥号"] == 主桥)
    assert "桥代双权威" in 桥["问题"]


def test_邻桥世代票禁串(client):
    from app.db import 连接

    c = 连接()
    # 把另一条见证册线桥（桥-显代）的见证号串到主桥飞行挂上 → 邻串。
    c.execute(
        "UPDATE 挂缆单 SET 见证号='桥见-桥-显代-代3' WHERE 缆号='F-飞-001'"
    )
    c.commit()
    c.close()
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["ok"] is False
    assert 升["错码"] == "邻桥世代票串"


def test_手改世代字串整拒(client):
    from app.db import 连接

    c = 连接()
    c.execute("UPDATE 桥盘台 SET 世代串='代-3x' WHERE 桥号=?", (主桥,))
    c.commit()
    c.close()
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["ok"] is False
    assert 升["错码"] == "世代字串手改"
    assert 升["世代"] == 3


def test_来串不规范也整拒(client):
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "第四代"}).json()
    assert 升["ok"] is False
    assert 升["错码"] == "世代字串手改"


def test_无见证按新代放行固定错码(client):
    from app.db import 连接

    c = 连接()
    # 抽掉飞行挂自己携带的见证号 → 真正的无见证。
    c.execute("UPDATE 挂缆单 SET 见证号='' WHERE 缆号='F-飞-001'")
    c.commit()
    c.close()
    r = client.post("/让飞行跟新代", json={"缆号": "F-飞-001"}).json()
    assert r["ok"] is False
    assert r["错码"] == "飞行桥见证空"


def test_飞行挂跟新代必红(client):
    升 = client.post("/升代", json={"桥号": 主桥, "新代串": "代-4"}).json()
    assert 升["ok"] is True
    r = client.post("/让飞行跟新代", json={"缆号": "F-飞-001"}).json()
    assert r["ok"] is False
    assert r["错码"] == "飞行桥摘要漂移"


冻 = "桥-冻结"


def test_对照袋分袋十六进制对拍(client):
    袋 = client.get("/桥代对照袋").json()
    冻结 = 袋["冻结袋"]
    漂移 = 袋["漂移袋"]
    assert 冻结["见证线"] == "冻结代"
    assert 漂移["见证线"] == "见证册"
    assert 冻结["见证有无"] is True
    assert 漂移["见证有无"] is True
    h1 = bytes(json.dumps(冻结["世代摘要"], ensure_ascii=False), "utf-8").hex()
    h2 = bytes(json.dumps(漂移["世代摘要"], ensure_ascii=False), "utf-8").hex()
    assert h1 != h2
    assert 冻结["世代摘要"] == 桥代见证钉.世代摘要(冻, 3)
    assert 漂移["世代摘要"] == 桥代见证钉.世代摘要("桥-显代", 3)


def test_对照袋冻结代侧升代钉死(client):
    升 = client.post("/升代", json={"桥号": 冻, "新代串": "代-4"}).json()
    assert 升["ok"] is True
    assert 升["新代"] == 4
    冻缆 = next(r for r in client.get("/挂缆单").json() if r["缆号"] == "F-飞-冻")
    assert 冻缆["代钉"] == 3
    assert 冻缆["见证号"] == 桥代见证钉.见证名(冻, 3)
    assert 冻缆["桥摘要"] == 桥代见证钉.世代摘要(冻, 3)
    核 = client.get("/桥代核").json()
    桥 = next(b for b in 核["桥"] if b["桥号"] == 冻)
    assert 桥["世代"] == 4
    assert 桥["见证有无"] is True
    assert 桥["世代摘要"] == 桥代见证钉.世代摘要(冻, 4)
    assert "F-飞-冻" in 核["停旧代"]
