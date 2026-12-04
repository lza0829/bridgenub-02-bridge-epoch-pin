"""桥代见证钉：升代时把飞行挂缆所见摘要钉在升代前见证上。

核心约束：
- 升代只抬「没在飞」的后续挂缆；飞行中那笔停在旧代。
- 飞行桥见证只跟一条线：见证册侧钉死，或冻结代侧钉死；并行双权威即错。
- 无见证绝不放行（固定错码「飞行桥见证空」）。
- 升代与飞行挂同窗失败闭；见证半写回滚到升代前水位。
- 邻桥世代票禁串；手改世代字串整拒。
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from app.modules.桥纽栈 import 桥纽异常, 新号, 现在

见证前缀 = "桥见"

错码_见证空 = "飞行桥见证空"
错码_双权威 = "桥代双权威"
错码_邻串 = "邻桥世代票串"
错码_手改 = "世代字串手改"
错码_同窗 = "升代飞行同窗"
错码_半写 = "见证半写回滚"
错码_漂移 = "飞行桥摘要漂移"
错码_桥缺 = "桥盘不存在"
错码_缆缺 = "挂缆不存在"

线_见证册 = "见证册"
线_冻结代 = "冻结代"


def 规范世代串(世代) -> str:
    return f"代-{int(世代)}"


def 解析世代串(串: str):
    if not isinstance(串, str) or not 串.startswith("代-"):
        return None
    try:
        n = int(串[2:])
    except (TypeError, ValueError):
        return None
    if 规范世代串(n) != 串:
        return None
    return n


def 世代摘要(桥号: str, 世代: int) -> str:
    return hashlib.sha256(f"桥代|{桥号}|{int(世代)}".encode("utf-8")).hexdigest()


def 见证名(桥号: str, 世代: int) -> str:
    return f"{见证前缀}-{桥号}-代{int(世代)}"


def 取桥(c, 桥号: str):
    return c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号,)).fetchone()


def _缆(c, 缆号: str):
    return c.execute("SELECT * FROM 挂缆单 WHERE 缆号=?", (缆号,)).fetchone()


def 有效见证(c, 桥: dict, 世代: int):
    """返回该桥该世代的唯一有效见证；双权威/缺线返回带错码的字典。"""
    线 = 桥["见证线"]
    if 线 == 线_见证册:
        if 桥["冻结代"] is not None:
            return {"错码": 错码_双权威, "因": "见证册侧又挂冻结代"}
        row = c.execute(
            "SELECT * FROM 见证册 WHERE 桥号=? AND 世代=? AND 写态='已完' "
            "ORDER BY 写时 DESC LIMIT 1",
            (桥["桥号"], int(世代)),
        ).fetchone()
        if not row:
            return None
        return {
            "见证号": row["见证号"],
            "摘要": row["摘要"],
            "来源": 线_见证册,
            "世代": int(世代),
        }
    if 线 == 线_冻结代:
        if 桥["冻结代"] is None:
            return None
        row = c.execute("SELECT 1 FROM 见证册 WHERE 桥号=?", (桥["桥号"],)).fetchone()
        if row:
            return {"错码": 错码_双权威, "因": "冻结代侧又写见证册"}
        if int(桥["冻结代"]) != int(世代):
            return None
        return {
            "见证号": 见证名(桥["桥号"], 世代),
            "摘要": 世代摘要(桥["桥号"], 世代),
            "来源": 线_冻结代,
            "世代": int(世代),
        }
    return {"错码": 错码_双权威, "因": f"未知见证线{线}"}


def 保证见证(c, 桥号: str, 世代: int):
    """取有效见证；见证册线缺证时补写一条完整见证（挂缆时盖章用）。"""
    桥 = 取桥(c, 桥号)
    if not 桥:
        return {"错码": 错码_桥缺}
    got = 有效见证(c, 桥, 世代)
    if got is None and 桥["见证线"] == 线_见证册:
        号 = 见证名(桥号, 世代)
        摘 = 世代摘要(桥号, 世代)
        c.execute(
            "INSERT OR REPLACE INTO 见证册(见证号,桥号,世代,摘要,写态,写时) "
            "VALUES(?,?,?,?,?,?)",
            (号, 桥号, int(世代), 摘, "已完", 现在()),
        )
        return {"见证号": 号, "摘要": 摘, "来源": 线_见证册, "世代": int(世代)}
    return got


def 盖章(c, 桥号: str, 缆号: str) -> dict:
    """挂缆入桥时把缆所见摘要钉在当前代见证上。"""
    桥 = 取桥(c, 桥号)
    if not 桥:
        return {"ok": False, "错码": 错码_桥缺}
    got = 保证见证(c, 桥号, 桥["世代"])
    if not got or got.get("错码"):
        return {"ok": False, "错码": (got or {}).get("错码", 错码_见证空)}
    c.execute(
        "UPDATE 挂缆单 SET 代钉=?,见证号=?,桥摘要=?,飞行=0,飞行窗=0 WHERE 缆号=?",
        (int(桥["世代"]), got["见证号"], got["摘要"], 缆号),
    )
    return {
        "ok": True,
        "缆号": 缆号,
        "代钉": int(桥["世代"]),
        "见证号": got["见证号"],
        "桥摘要": got["摘要"],
    }


def _线自洽(c, 桥) -> str:
    """见证线必须只有一条权威；返回错码或空串。"""
    线 = 桥["见证线"]
    if 线 == 线_见证册:
        if 桥["冻结代"] is not None:
            return 错码_双权威
    elif 线 == 线_冻结代:
        if 桥["冻结代"] is None:
            return 错码_双权威
        if c.execute("SELECT 1 FROM 见证册 WHERE 桥号=?", (桥["桥号"],)).fetchone():
            return 错码_双权威
    else:
        return 错码_双权威
    return ""


def _飞行缆(c, 桥号: str, 含卸=False):
    sql = "SELECT * FROM 挂缆单 WHERE 桥号=? AND 飞行=1"
    if not 含卸:
        sql += " AND 态!='卸'"
    return c.execute(sql, (桥号,)).fetchall()


def _见证归属错(c, 桥, 缆) -> str:
    """缆的见证号必须属于本桥自己的权威线；串桥则报邻串。"""
    if 桥["见证线"] == 线_冻结代:
        期望 = 见证名(桥["桥号"], 缆["代钉"])
        return "" if 缆["见证号"] == 期望 else 错码_邻串
    row = c.execute("SELECT * FROM 见证册 WHERE 见证号=?", (缆["见证号"],)).fetchone()
    if not row:
        return 错码_见证空
    if row["桥号"] != 桥["桥号"]:
        return 错码_邻串
    if row["世代"] != int(缆["代钉"]) or row["摘要"] != 缆["桥摘要"]:
        return 错码_漂移
    return ""


def 升代(c, 桥号: str, 新代串: str, 半途拉起: bool = False) -> dict:
    """把桥代抬一格。飞行中挂缆一律停旧代；只抬没在飞的后续。

    失败一律失败闭（不落半截），返回 ok=False + 错码 + 原水位/世代。
    """
    桥 = 取桥(c, 桥号)
    if not 桥:
        return {"ok": False, "错码": 错码_桥缺}
    旧代 = int(桥["世代"])
    旧水 = int(桥["水位"])

    def 拒(错码: str, **extra) -> dict:
        return {
            "ok": False,
            "错码": 错码,
            "桥号": 桥["桥号"],
            "世代": 旧代,
            "水位": 旧水,
            **extra,
        }

    # 手改世代字串整拒：库存串与整数不一致，或来串不规范。
    if (桥["世代串"] or "") != 规范世代串(旧代):
        return 拒(错码_手改, 因="库存世代串与世代不符")
    新代 = 解析世代串(新代串)
    if 新代 is None:
        return 拒(错码_手改, 因="来串非规范世代串")
    if 新代 != 旧代 + 1:
        return 拒(错码_手改, 因="只许逐格抬代")

    # 并行双权威即错。
    线错 = _线自洽(c, 桥)
    if 线错:
        return 拒(线错)

    飞 = _飞行缆(c, 桥号)
    # 邻桥世代票禁串。
    for 缆 in 飞:
        串错 = _见证归属错(c, 桥, 缆)
        if 串错 == 错码_邻串:
            return 拒(错码_邻串, 缆号=缆["缆号"])
        if 串错 == 错码_见证空:
            return 拒(错码_见证空, 缆号=缆["缆号"])

    # 升代跟飞行挂同窗：本窗有飞行抵达 → 失败闭。
    for 缆 in 飞:
        if int(缆["飞行窗"]) == int(桥["窗口"]) + 1:
            return 拒(错码_同窗, 缆号=缆["缆号"])

    前证 = 有效见证(c, 桥, 旧代)
    if 飞 and (not 前证 or 前证.get("错码")):
        return 拒((前证 or {}).get("错码") or 错码_见证空, 因="飞行桥无升代前见证")

    新号_ = 见证名(桥号, 新代)
    新摘 = 世代摘要(桥号, 新代)
    半号 = 新号_ + "-半"
    try:
        c.execute("SAVEPOINT 升代")
        if 桥["见证线"] == 线_见证册:
            c.execute(
                "INSERT OR REPLACE INTO 见证册(见证号,桥号,世代,摘要,写态,写时) "
                "VALUES(?,?,?,?,?,?)",
                (半号, 桥号, 新代, 新摘, "半写", 现在()),
            )
        if 半途拉起:
            raise RuntimeError("见证写到一半拉起")
        if 桥["见证线"] == 线_见证册:
            c.execute(
                "UPDATE 见证册 SET 写态='已完',见证号=?,写时=? WHERE 见证号=?",
                (新号_, 现在(), 半号),
            )
        else:
            c.execute("UPDATE 桥盘台 SET 冻结代=? WHERE 桥号=?", (新代, 桥号))

        # 只抬没在飞的后续；飞行停旧代并点出。
        停旧 = []
        后续 = []
        for 缆 in c.execute(
            "SELECT * FROM 挂缆单 WHERE 桥号=? AND 态!='卸'", (桥号,)
        ).fetchall():
            if int(缆["飞行"]) == 1:
                停旧.append(缆["缆号"])
                continue
            c.execute(
                "UPDATE 挂缆单 SET 代钉=?,见证号=?,桥摘要=? WHERE 缆号=?",
                (新代, 新号_, 新摘, 缆["缆号"]),
            )
            后续.append(缆["缆号"])
        c.execute(
            "UPDATE 桥盘台 SET 世代=?,世代串=?,窗口=窗口+1,水位=? WHERE 桥号=?",
            (新代, 规范世代串(新代), 新代, 桥号),
        )
        c.execute("RELEASE SAVEPOINT 升代")
        c.commit()
        return {
            "ok": True,
            "桥号": 桥号,
            "旧代": 旧代,
            "新代": 新代,
            "见证号": 新号_,
            "摘要": 新摘,
            "水位": 新代,
            "停旧代": 停旧,
            "抬后续": 后续,
        }
    except Exception:
        try:
            c.execute("ROLLBACK TO SAVEPOINT 升代")
            c.execute("RELEASE SAVEPOINT 升代")
        except Exception:
            pass
        c.rollback()
        return 拒(错码_半写 if 半途拉起 else "升代失败闭", 因="见证写到一半或同窗中断")

    finally:
        pass


def 见证收口(c, 桥号: str) -> dict:
    """擦掉半写见证，水位退回最近一条已完见证的世代（升代前水位）。"""
    桥 = 取桥(c, 桥号)
    if not 桥:
        return {"ok": False, "错码": 错码_桥缺}
    c.execute("DELETE FROM 见证册 WHERE 桥号=? AND 写态='半写'", (桥号,))
    已完 = c.execute(
        "SELECT MAX(世代) AS m FROM 见证册 WHERE 桥号=? AND 写态='已完'", (桥号,)
    ).fetchone()["m"]
    水 = int(已完) if 已完 is not None else int(桥["水位"])
    # 不越过当前世代，也不倒退到零。
    水 = min(水, int(桥["世代"]))
    c.execute("UPDATE 桥盘台 SET 水位=? WHERE 桥号=?", (水, 桥号))
    c.commit()
    return {"ok": True, "桥号": 桥号, "水位": 水, "世代": int(桥["世代"])}


def 飞行挂抵达(c, 桥号: str, 口名: str = "", 同窗: bool = False) -> dict:
    """升代瞬间（同窗）抵达的飞行挂：钉升代前见证；同窗则等待升代失败闭。"""
    桥 = 取桥(c, 桥号)
    if not 桥:
        return {"ok": False, "错码": 错码_桥缺}
    if 桥["态"] != "开":
        return {"ok": False, "错码": "封印桥不可挂缆"}
    got = 有效见证(c, 桥, int(桥["世代"]))
    if not got or got.get("错码"):
        return {"ok": False, "错码": (got or {}).get("错码", 错码_见证空), "因": "无升代前见证"}
    if not 口名:
        口名 = f"veth-机-{uuid4短()}"
    已 = c.execute(
        "SELECT 1 FROM 挂缆单 WHERE 口名=? AND 态!='卸'", (口名,)
    ).fetchone()
    if 已:
        return {"ok": False, "错码": "口已挂缆"}
    缆号 = f"F-飞-{uuid4短()}"
    窗 = int(桥["窗口"]) + 1 if 同窗 else int(桥["窗口"])
    域 = 桥["所属域"]
    c.execute(
        "INSERT INTO 挂缆单(缆号,口名,桥号,域号,态,挂时,代钉,见证号,桥摘要,飞行,飞行窗) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (缆号, 口名, 桥号, 域, "挂", 现在(), int(桥["世代"]), got["见证号"], got["摘要"], 1, 窗),
    )
    c.commit()
    return {
        "ok": True,
        "缆号": 缆号,
        "桥号": 桥号,
        "代钉": int(桥["世代"]),
        "见证号": got["见证号"],
        "桥摘要": got["摘要"],
        "飞行": 1,
        "飞行窗": 窗,
        "同窗": bool(同窗),
    }


def uuid4短() -> str:
    return 新号("x")[-6:]


def 飞行回包(c, 缆号: str, 见证号: str = "") -> dict:
    """飞行挂回包：缺见证整拒；串桥/漂移整拒。"""
    缆 = _缆(c, 缆号)
    if not 缆:
        return {"ok": False, "错码": 错码_缆缺}
    if int(缆["飞行"]) != 1:
        return {"ok": False, "错码": "非飞行挂"}
    if not (见证号 or "").strip():
        return {"ok": False, "错码": 错码_见证空, "因": "回包缺见证", "整拒": True}
    if 缆["见证号"] != 见证号:
        return {"ok": False, "错码": 错码_见证空, "因": "回包见证不符", "整拒": True}
    桥 = 取桥(c, 缆["桥号"])
    if not 桥:
        return {"ok": False, "错码": 错码_桥缺}
    错 = _见证归属错(c, 桥, 缆)
    if 错:
        return {"ok": False, "错码": 错, "整拒": True}
    return {"ok": True, "缆号": 缆号, "见证号": 见证号, "整拒": False}


def 跟新代(c, 缆号: str) -> dict:
    """让飞行挂跟新代的尝试一律红：无见证报见证空，有见证报摘要漂移。"""
    缆 = _缆(c, 缆号)
    if not 缆:
        return {"ok": False, "错码": 错码_缆缺}
    if int(缆["飞行"]) != 1:
        return {"ok": False, "错码": "非飞行挂"}
    桥 = 取桥(c, 缆["桥号"])
    if not 桥:
        return {"ok": False, "错码": 错码_桥缺}
    if not (缆["见证号"] or "").strip():
        return {"ok": False, "错码": 错码_见证空, "因": "无见证按新代放行", "缆号": 缆号}
    错 = _见证归属错(c, 桥, 缆)
    if 错 == 错码_邻串:
        return {"ok": False, "错码": 错码_邻串, "缆号": 缆号}
    新摘 = 世代摘要(桥["桥号"], int(桥["世代"]))
    if 缆["桥摘要"] == 新摘 and int(缆["代钉"]) == int(桥["世代"]):
        return {"ok": False, "错码": 错码_漂移, "因": "飞行挂已跟到新代", "缆号": 缆号}
    return {"ok": False, "错码": 错码_漂移, "因": "飞行挂必须停在旧代", "缆号": 缆号}


def 桥代核(c):
    """逐桥核代：桥号 / 见证有无 / 世代摘要 / 飞行占用，并点出停旧代。"""
    列表 = []
    问题 = []
    停旧代 = []
    for 桥 in c.execute("SELECT * FROM 桥盘台 ORDER BY 建时").fetchall():
        桥号 = 桥["桥号"]
        本飞 = _飞行缆(c, 桥号)
        本问题 = []
        if (桥["世代串"] or "") != 规范世代串(桥["世代"]):
            本问题.append(错码_手改)
        线错 = _线自洽(c, 桥)
        if 线错:
            本问题.append(线错)
        got = 有效见证(c, 桥, int(桥["世代"]))
        有无 = bool(got) and not got.get("错码")
        if got and got.get("错码") and got["错码"] not in 本问题:
            本问题.append(got["错码"])
        if not 有无 and not 本问题:
            本问题.append(错码_见证空)
        摘要 = got["摘要"] if 有无 else ""
        for 缆 in 本飞:
            错 = _见证归属错(c, 桥, 缆)
            if 错 and 错 not in 本问题:
                本问题.append(错)
            # 飞行挂停在旧代是正常态，不是漂移；只有跟到新代才是错。
            if int(缆["代钉"]) != int(桥["世代"]):
                停旧代.append(缆["缆号"])
                if 缆["桥摘要"] == 世代摘要(桥号, int(桥["世代"])):
                    本问题.append(错码_漂移)
                elif int(缆["代钉"]) > int(桥["世代"]):
                    本问题.append(错码_漂移)
        半 = c.execute(
            "SELECT COUNT(*) FROM 见证册 WHERE 桥号=? AND 写态='半写'", (桥号,)
        ).fetchone()[0]
        if 半:
            本问题.append(错码_半写)
        列表.append(
            {
                "桥号": 桥号,
                "世代": int(桥["世代"]),
                "世代串": 桥["世代串"],
                "见证线": 桥["见证线"],
                "见证有无": 有无,
                "世代摘要": 摘要,
                "飞行占用": len(本飞),
                "飞行缆": [缆["缆号"] for 缆 in 本飞],
                "停旧代": [缆["缆号"] for 缆 in 本飞 if int(缆["代钉"]) != int(桥["世代"])],
                "水位": int(桥["水位"]),
                "窗口": int(桥["窗口"]),
                "问题": 本问题,
            }
        )
        for 题 in 本问题:
            问题.append(f"{桥号}:{题}")
    return 列表, 问题, 停旧代


def 桥行(c, b) -> dict:
    """桥盘台一行 + 只读的飞行代列 / 新代旁注（分列，不混写）。"""
    飞 = _飞行缆(c, b["桥号"])
    飞代 = "、".join(str(int(x["代钉"])) for x in 飞) if 飞 else "—"
    return {
        "桥号": b["桥号"],
        "名": b["名"],
        "所属域": b["所属域"],
        "态": b["态"],
        "建时": b["建时"],
        "世代": int(b["世代"]),
        "世代串": b["世代串"],
        "见证线": b["见证线"],
        "飞行代": 飞代,
        "飞行占用": len(飞),
        "新代旁注": b["世代串"],
        "水位": int(b["水位"]),
    }


def 缆行(c, 缆, 桥) -> dict:
    """挂缆单一行 + 只读的飞行代列 / 新代旁注（分列，不混写）。"""
    return {
        "缆号": 缆["缆号"],
        "口名": 缆["口名"],
        "桥号": 缆["桥号"],
        "域号": 缆["域号"],
        "态": 缆["态"],
        "挂时": 缆["挂时"],
        "代钉": 缆["代钉"] if 缆["代钉"] is not None else "—",
        "见证号": 缆["见证号"],
        "桥摘要": 缆["桥摘要"],
        "飞行": "飞" if int(缆["飞行"]) == 1 else "—",
        "飞行代": (缆["代钉"] if int(缆["飞行"]) == 1 else "—"),
        "新代旁注": (桥["世代串"] if 桥 else "—"),
    }


def 桥盘台行列表(c):
    行 = []
    for b in c.execute("SELECT * FROM 桥盘台 ORDER BY 建时 DESC").fetchall():
        行.append(桥行(c, b))
    return 行


def 挂缆行列表(c):
    行 = []
    for 缆 in c.execute("SELECT * FROM 挂缆单 ORDER BY 挂时 DESC").fetchall():
        桥 = 取桥(c, 缆["桥号"])
        行.append(缆行(c, 缆, 桥))
    return 行


def 对照袋(c) -> dict:
    """升代对照袋（见证册线）与飞行冻结袋（冻结代线）分袋，供十六进制对拍。"""

    def 缆袋(桥号):
        rows = c.execute(
            "SELECT 缆号,代钉,见证号,桥摘要,飞行,飞行窗 FROM 挂缆单 "
            "WHERE 桥号=? AND 态!='卸' ORDER BY 缆号",
            (桥号,),
        ).fetchall()
        return [dict(r) for r in rows]

    def 桥袋(桥号):
        b = 取桥(c, 桥号)
        if not b:
            return {}
        got = 有效见证(c, b, int(b["世代"]))
        return {
            "桥号": b["桥号"],
            "世代": int(b["世代"]),
            "世代串": b["世代串"],
            "见证线": b["见证线"],
            "见证有无": bool(got) and not (got or {}).get("错码"),
            "世代摘要": (got or {}).get("摘要", ""),
            "水位": int(b["水位"]),
            "窗口": int(b["窗口"]),
            "缆": 缆袋(桥号),
        }

    return {
        "冻结袋": 桥袋("桥-冻结"),
        "漂移袋": 桥袋("桥-显代"),
    }
