# 横移压枪 · 音游判定版

> Apex Legends 横移压枪训练器（非官方粉丝工具）
> 在线版：https://luo198198.github.io/apex-strafe/

原站 [apexrecoilstrafing.com](https://apexrecoilstrafing.com/zh) 只负责“告诉你什么时候按 A/D”。
这一版在它的节奏数据基础上加了**音游式判定**：按准没有、按住多久、换手早晚，全都实时给反馈。

---

## 功能

- **长按判定**：按下（±25/50/80 ~ ±60/110/170 三档）、按住（不足 55% 算断按）、松手偏差分开统计
- **音游反馈**：收缩圆环、保持进度环、判定字、连击、上下两条彩色判定条（上=实际 / 下=应该）
- **每段持续音**：A = 440Hz 低音（偏左），D = 660Hz 高音（偏右），音长 = 这一段要按住的时间
- **22 条武器 pattern**：数据来自 ahn99 的 *Strafe Patterns Of All Weapons With Recoil in Apex Legends*（Tab 1，2026-01-12），含 Prowler Burst/Auto、Hemlok Burst/Elite、RE-45 Elite、Flatline/Volt Paintball、Rampage Thermite、Devotion Turbo
- **时间结构**：3 秒准备 → 整匣 pattern ×N → 换弹 → 预备拍
- **练习速度**：0.7× / 0.8× / 1.0× / 1.15×
- **游戏内**：本地桥接（全局键盘钩子）+ 文档画中画悬浮窗；F8 开始/停止；普通弹窗自动置顶
- **音画同步**：自动补偿音频输出延迟 + 手动微调（−150 ~ +300ms）
- **结算**：准确率、分布、平均按下/松手偏差、稳定度 σ、左右手、最近 10 局趋势
- 纯前端，无账号、无后端，数据只存在浏览器本地

---

## 快速开始（网页版）

1. 打开 https://luo198198.github.io/apex-strafe/ （Edge / Chrome）
2. 左侧选武器，新手先用 `偏慢 0.8×`
3. 按 `Space` 开始，**按住 A 或 D**，到下一拍松开换手
4. 打完看结算

页面右上角有 **「使用说明」** 按钮，内容和本文一致。

---

## 游戏内判定（Apex）

浏览器在 Apex 抢焦点后收不到键盘，必须配一个本地桥接（只监听 A/D、F8，只开 `127.0.0.1:8765`，不联网）。

1. 在网页「游戏内判定」框里下载 `keys_bridge.py` 和 `启动游戏内判定.bat`
2. 两个文件放**同一个文件夹**，双击 bat → Windows 弹“无法验证发布者”点「运行」
3. 窗口出现 `[ok] 全局键盘钩子已安装` 即成功，**保持窗口开着**
4. 网页圆点变绿、bat 窗口出现 `[link] 网页已连接`
5. 勾选「用桥接按键判定」
6. 点「打开悬浮窗」：一般是文档画中画（自动置顶）；不支持时退化成普通弹窗，桥接在线会自动用 Windows API 置顶
7. Apex 视频设置选 **无边框窗口**（全屏独占会盖住悬浮窗）
8. 游戏里按 **F8** 开始/停止，按住 A/D 跟拍

悬浮窗右上角心跳点：闪烁 = 正在刷新；绿色 = 桥接在线。

---

## 判定规则

| 情况 | 结果 |
|---|---|
| 方向对、在窗口内 | PERFECT / GREAT / GOOD |
| 方向对、提前量不超过约半拍 | 算命中，最高 GOOD |
| 方向错、离拍点 ±60ms 内 | 错边 |
| 离所有拍都远 | 空拍（不会吞掉下一拍） |
| 按住不足这一段 55% | 断按 |
| 过窗口没按 | MISS |

准确率 =（PERFECT×1 + GREAT×0.8 + GOOD×0.55）/（命中 + MISS + 错边 + 断按）

---

## 目录结构

**网站上/仓库里**（就是本仓库根目录）：

```
├─ index.html               单文件训练器（CSS/JS 全内联）
├─ keys_bridge.py           游戏内按键桥接（Python，仅 Windows）
├─ 启动游戏内判定.bat         桥接启动器
└─ 使用说明.md               完整说明
```

**本地开发**：

```
├─ index.html / style.css / app.js   多文件源码
├─ build.py                          打包成 dist/index.html
├─ keys_bridge.py / 启动游戏内判定.bat
└─ dist/                             部署用（单文件 + 附件）
```

---

## 更新 / 自行部署

**更新**：改完源码后运行

```bat
python build.py
```

重新生成 `dist/index.html`，上传覆盖即可（GitHub Pages 约 1 分钟生效）。

**部署到自己的 Pages**：把 `dist/` 里的文件上传到任意仓库，Settings → Pages → Deploy from a branch → `main` + `/(root)`。

---

## 技术备注

- 节拍由 `AudioContext` 时钟排程，按键时间取 `event.timeStamp`，不受 `setTimeout` 抖动影响
- 画面按“听到的声音”对齐：`currentTime - outputLatency - 手动补偿`
- 判定推进同时跑在主窗口和悬浮窗的渲染循环里，页面被游戏遮挡时也不会停
- 桥接用 `WH_KEYBOARD_LL` 全局钩子，64 位下按 `LONG_PTR` 声明，过滤按住产生的自动重复
- 网页部署在 https 时，Chrome 的 Private Network Access 需要 `Access-Control-Allow-Private-Network: true`（桥接已返回）

---

## 常见问题

- **bat 弹“无法验证发布者”**：批处理没有数字签名，点「运行」；想以后不弹：右键 → 属性 → 勾「解除锁定」
- **按了没反应**：没桥接时浏览器必须在前台；有桥接时看圆点是否绿色、bat 是否还在跑
- **游戏里看不见悬浮窗**：确认 Apex 是无边框窗口；看页面「悬浮窗：…」是否显示置顶
- **悬浮窗卡顿**：关掉系统节能 / Edge 效率模式
- **手机/平板**：需要键盘，用不了

---

## 致谢与声明

- 节奏数据与思路：ahn99（*Strafe Patterns Of All Weapons With Recoil in Apex Legends*）、原站作者 RaVeN_ShP
- 本项目是非官方粉丝工具，与 EA / Respawn 无关；Apex Legends 商标归其所有
- 只监听键盘，不读取或修改游戏内存

如果你发现某把枪的方向或节奏和文档不一致，欢迎提 issue 或直接改 `app.js` 里的 `WEAPONS` 数据。
