#!/usr/bin/env python3
"""改代飞挂对撞：升代瞬间飞行挂抵达、见证半写回滚、邻桥见证串、飞行挂与新挂交错。

直接调模块（不经 HTTP），在临时库上跑四组撞法，每组建库后单跑，最后汇总。
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="br_epoch_clash_"))

from app import seed  # noqa: E402
from app.db import 连接  # noqa: E402
from app.modules import 桥代见证钉  # noqa: E402

主桥 = "桥-升代"
日志 = []


def 记(名, **kw):
    日志.append({"撞法": 名, **kw})


def 新库():
    import app.db as dbmod

    d = Path(tempfile.mkdtemp(prefix="br_epoch_i_"))
    dbmod.数据目录 = d
    dbmod.库路径 = d / "桥纽.db"
    seed.初始化库()
    return 连接()


def 撞一_升代瞬间飞行挂抵达():
    c = 新库()
    同窗 = 桥代见证钉.飞行挂抵达(c, 主桥, "veth-对撞-a", 同窗=True)
    升 = 桥代见证钉.升代(c, 主桥, "代-4")
    收 = 桥代见证钉.见证收口(c, 主桥)
    核 = 桥代见证钉.桥代核(c)
    c.close()
    记(
        "升代瞬间飞行挂抵达",
        飞行=同窗,
        升代=升,
        收口=收,
        核对=核[0],
    )
    assert 同窗["ok"] is True
    assert 同窗["代钉"] == 3
    assert 升["ok"] is False and 升["错码"] == "升代飞行同窗"
    assert 升["世代"] == 3 and 升["水位"] == 3


def 撞二_见证半写回滚():
    c = 新库()
    升 = 桥代见证钉.升代(c, 主桥, "代-4", 半途拉起=True)
    收 = 桥代见证钉.见证收口(c, 主桥)
    核 = 桥代见证钉.桥代核(c)
    c.close()
    记("见证半写回滚", 升代=升, 收口=收)
    assert 升["ok"] is False and 升["错码"] == "见证半写回滚"
    assert 升["水位"] == 3
    assert 收["水位"] == 3
    assert 核[0][0]["世代"] == 3


def 撞三_邻桥见证串():
    c = 新库()
    c.execute(
        "UPDATE 挂缆单 SET 见证号='桥见-桥-显代-代3' WHERE 缆号='F-飞-001'"
    )
    c.commit()
    升 = 桥代见证钉.升代(c, 主桥, "代-4")
    核 = 桥代见证钉.桥代核(c)
    c.close()
    记("邻桥见证串", 升代=升, 核对=核[1])
    assert 升["ok"] is False and 升["错码"] == "邻桥世代票串"


def 撞四_飞行挂与新挂交错():
    c = 新库()
    # 飞行挂不停抬，新挂携代 3 见证升起后跟新代；升代只动没飞的。
    升 = 桥代见证钉.升代(c, 主桥, "代-4")
    assert 升["ok"] is True
    # 新挂（后续）现已是代 4；再挂一笔正常新缆，应钉代 4 见证。
    桥 = 桥代见证钉.取桥(c, 主桥)
    证 = 桥代见证钉.保证见证(c, 主桥, 桥["世代"])
    c.execute(
        "INSERT INTO 挂缆单(缆号,口名,桥号,域号,态,挂时,代钉,见证号,桥摘要,飞行,飞行窗) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        ("缆-交错-新", "veth-续-b", 主桥, "域甲", "挂", "t", 4, 证["见证号"], 证["摘要"], 0, 0),
    )
    c.commit()
    核 = 桥代见证钉.桥代核(c)
    c.close()
    记("飞行挂与新挂交错", 升代=升, 核对=核[0])
    assert "F-飞-001" in 核[2]
    assert "缆-交错-新" not in 核[2]
    assert "F-飞-001" in 核[2]


def 对照袋对拍():
    c = 新库()
    袋 = 桥代见证钉.对照袋(c)
    c.close()
    冻 = 袋["冻结袋"]
    显 = 袋["漂移袋"]
    记(
        "分袋对拍",
        冻结_十六=冻["世代摘要"].encode("utf-8").hex(),
        漂移_十六=显["世代摘要"].encode("utf-8").hex(),
    )
    assert 冻["世代摘要"] != 显["世代摘要"]
    assert 冻["见证线"] == "冻结代" and 显["见证线"] == "见证册"


def main():
    撞一_升代瞬间飞行挂抵达()
    撞二_见证半写回滚()
    撞三_邻桥见证串()
    撞四_飞行挂与新挂交错()
    对照袋对拍()
    for 行 in 日志:
        print(行)
    print("\n全部撞法通过：", len(日志), "组")


if __name__ == "__main__":
    main()
