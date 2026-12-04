import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 桥纽核() {
  const [核, set核] = useState(null);
  const [代核, set代核] = useState(null);
  const [错, set错] = useState("");
  const 刷新 = async () => {
    set错("");
    try {
      set核(await 取("/桥纽核"));
      set代核(await 取("/桥代核"));
    } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  const 列 = ["桥号", "世代", "世代串", "见证线", "见证有无", "世代摘要", "飞行占用", "停旧代", "水位", "问题"];
  return (
    <div className="卡">
      <h2>桥纽核</h2>
      <p>域 / 对端 / 桥 / 挂缆同票核对；桥代核逐桥读桥号、见证有无、世代摘要、飞行占用。</p>
      <div className="钮行"><button className="主" onClick={刷新}>再核</button></div>
      {错 && <p className="错">{错}</p>}
      {核 && (
        <>
          <p className={核.核对位 === "通过" ? "过" : "漂"}>核对位：{核.核对位}</p>
          {核.问题?.length > 0 && (
            <ul>{核.问题.map((x, i) => <li key={i}>{x}</li>)}</ul>
          )}
          <div className="格" style={{ marginTop: 12 }}>
            {Object.entries(核.总览 || {}).map(([k, v]) => (
              <div className="项" key={k}><span>{k}</span><b>{v}</b></div>
            ))}
          </div>
        </>
      )}
      {代核 && (
        <>
          <h2 style={{ marginTop: 18 }}>桥代核</h2>
          <p>飞行代列与升代旁注分列只读；停旧代列出仍停在旧代的挂缆。</p>
          {代核.停旧代?.length > 0 && (
            <p className="漂">停旧代：{代核.停旧代.join("、")}</p>
          )}
          <Table rows={代核.桥 || []} cols={列} />
        </>
      )}
    </div>
  );
}
