import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";
import Table from "../Table.jsx";

export default function 桥盘台() {
  const [rows, setRows] = useState([]);
  const [错, set错] = useState("");
  const [代串, set代串] = useState("代-4");
  const 刷新 = async () => {
    set错("");
    try { setRows(await 取("/桥盘台")); } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  const 列 = ["桥号", "名", "所属域", "态", "世代", "世代串", "见证线", "飞行代", "新代旁注", "水位"];
  const 升代 = async (桥号) => {
    try {
      const r = await 发("/升代", { 桥号, 新代串: 代串 });
      if (!r.ok) set错(`${r.错码}：${r.因 || ""}（水位 ${r.水位}）`);
      else set错("");
      await 刷新();
    } catch (e) { set错(String(e.message || e)); }
  };
  return (
    <div className="卡">
      <h2>桥盘台</h2>
      <p>在指定网域建桥；升代只抬没在飞的后续挂缆，飞行代列与升代旁注分列只读。</p>
      <div className="钮行">
        <button className="主" onClick={async () => { try { await 发("/演示建桥", { 域号: "域甲" }); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>演示建桥</button>
        <input value={代串} onChange={(e) => set代串(e.target.value)} style={{ width: 84 }} aria-label="升代字串" />
        {rows.map((r) => (
          <button key={r.桥号} className="次主" onClick={() => 升代(r.桥号)} disabled={!r.世代}>升代 {r.桥号}</button>
        ))}
        <button onClick={刷新}>刷新</button>
      </div>
      {错 && <p className="错">{错}</p>}
      <Table rows={rows} cols={列} />
    </div>
  );
}
