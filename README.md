# 横移压枪 · 音游判定版（网页版）

单文件训练器：`index.html` 里已经内联了全部 CSS/JS，没有外部依赖。
直接双击 `index.html` 就能用；上传到 GitHub Pages / Cloudflare Pages / 任意静态空间即可“输入网址即用”。

```
dist/
├─ index.html                    ← 整个训练器（单文件）
├─ keys_bridge.py                ← 游戏内按键桥接（可选下载）
├─ 启动游戏内判定.bat             ← 桥接启动器（可选下载）
├─ 使用说明.md                    ← 完整说明
└─ README.md                     ← 本文件
```

> 游戏内判定必须在本地跑桥接（浏览器无法读 Apex 抢焦点后的键盘）。
> 网页上的「游戏内判定」框里有下载链接，下载这两个文件放到同一文件夹，双击 bat 即可。

---

## 部署到 GitHub Pages（约 5 分钟）

### 方式 A：网页上传（不用命令行）

1. 打开 https://github.com/new ，仓库名随意（例如 `apex-strafe`），选 **Public**，创建；
2. 进入仓库 → **Add file → Upload files** → 把 `dist` 文件夹里的
   `index.html`、`keys_bridge.py`、`启动游戏内判定.bat`、`使用说明.md` 全部拖进去 → **Commit changes**；
3. 仓库 **Settings → Pages** → Source 选 **Deploy from a branch** → Branch 选 **main**、目录选 **/(root)** → **Save**；
4. 等 1–2 分钟，Pages 页面顶部会给出网址：
   `https://<你的用户名>.github.io/apex-strafe/`
5. 打开这个网址就是在线版。

### 方式 B：命令行（git）

```bat
cd /d "C:\Users\123\Desktop\apex练枪\dist"
git init
git add index.html keys_bridge.py "启动游戏内判定.bat" "使用说明.md"
git commit -m "apex strafe trainer"
git branch -M main
git remote add origin https://github.com/<你的用户名>/apex-strafe.git
git push -u origin main
```

然后按方式 A 的第 3、4 步开启 Pages。

### 更新

改完页面后重新上传/提交，Pages 会在 1 分钟左右自动重建，网址不变。
（如果沿用多文件版本，用 `dist` 重新生成单文件再上传。）

### 自定义域名（可选）

1. 在仓库 Settings → Pages → Custom domain 填你的域名；
2. 在域名服务商加一条 CNAME 指向 `<用户名>.github.io`；
3. 勾选 Enforce HTTPS。

> 国内访问 GitHub Pages 时快时慢，介意的话换成 Cloudflare Pages（同样免费、无需备案），操作几乎一样。

---

## 注意

- 页面需要键盘，手机/平板用不了；
- 浏览器必须支持文档画中画（Edge / Chrome 116+）才能自动置顶悬浮窗；
  不支持时桥接在线会自动把普通弹窗钉成置顶；
- 非官方粉丝工具，只监听键盘，不读取或修改游戏。
