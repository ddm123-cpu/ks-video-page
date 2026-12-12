---
name: 快手视频长期二维码
description: 为快手/抖音等短视频生成"长期有效"的二维码。核心做法是先部署一个自建跳转页（固定网址），二维码只指向该网址，短视频链接过期时只改配置不改码。支持单视频、多视频批量、二维码总表、印刷版输出。当用户要做短视频二维码、扫码观看页、视频链接转二维码、批量生成视频码时使用。
allowed-tools: Read, Write, Bash
---

# 快手视频长期二维码

给短视频做**真正长期有效**的二维码。

> `<skill-directory>` 指本 Skill 所在目录，不是用户项目目录。

## 为什么不能直接编码短视频链接

平台（快手/抖音）分享出来的 `v.kuaishou.com/xxx` 这类短链属于**动态短链**，会因内容下架、链接规则调整而失效。二维码是静态图片，内容写死改不了 —— 短链一挂，码就废，只能重印。

**正解**：二维码编码**你自己控制的固定网址**（跳转页），页里再放短视频链接。

```
二维码(你的固定网址) → 跳转页 → 短视频链接
         ↑ 永久不变        ↑ 改这里，不用改码
```

## 何时使用

- 用户要把快手/抖音视频做成二维码，且强调「长期」「永久」「要印在包装/机器上」
- 需要批量给多个视频各生成一个码
- 已有跳转页，要加视频 / 换链接 / 重新出码

## 前置检查

```bash
python3 -c "import qrcode, PIL, cv2" || sudo pip3 install --break-system-packages "qrcode[pil]" opencv-python-headless
fc-list :lang=zh | head -3   # 确认有中文字体
```

## 关键坑（务必避开）

1. **别用需要登录的托管**。WorkBuddy 资料库链接实测会跳登录页，扫码的人根本打不开。必须选**匿名可访问**的托管。
2. **GitHub Pages 部署后约 1 分钟才生效**，`404` 是正常的，要轮询等待。
3. **git push 凭据不会持久化**，每次 push 都要重新注入 token：
   ```bash
   export GH_USER=<账号>; export GH_TOKEN=$(gh auth token)
   git -c credential.helper='!f() { echo username=$GH_USER; echo password=$GH_TOKEN; }; f' push
   ```
4. **`gh repo create --source=. --push` 在没有 commit 时会整体失败**，仓库根本不会建。要分两步：先 `git add/commit`，再单独 `gh repo create`。
5. **网址里别用中文文件名**，改成 `index.html`，否则部分环境编码出错。
6. **生成后必须验证**：用 cv2 解码比对，用 Playwright 实测页面渲染，不能只看 HTTP 200。

## 流程

### 第 1 步：确认用户要单视频还是多视频

- **单视频** → 用单页方案，简单直接
- **多视频（≥2）** → 用 `videos.json` + `?id=` 架构，扩展成本几乎为零

### 第 2 步：生成跳转页

模板见 `<skill-directory>/assets/index.html`（多视频版）与 `assets/index_single.html`（单视频版）。

多视频版的配置放在 `videos.json`：

```json
{
  "videos": [
    {
      "id": "quanmo-banmo",
      "url": "https://v.kuaishou.com/K2uM8qwY",
      "title": "农业机械展示 · 全膜半膜两用机",
      "desc": "农田耕作技术",
      "plays": "1370",
      "site": "快手"
    }
  ]
}
```

> `id` 只能用小写字母/数字/`-`/`_`，**发布后不能改**（改了二维码就失效）。

### 第 3 步：部署到 GitHub Pages

```bash
gh auth status || gh auth login --web --git-protocol https   # 需要用户点授权
mkdir -p /tmp/ksdeploy && cd /tmp/ksdeploy
cp <模板> index.html; cp videos.json .
git init -q && git config user.name wb && git config user.email wb@local
git add -A && git commit -q -m "init"
gh repo create <repo名> --public
git remote add origin https://github.com/<账号>/<repo名>.git
export GH_USER=<账号>; export GH_TOKEN=$(gh auth token)
git -c credential.helper='!f() { echo username=$GH_USER; echo password=$GH_TOKEN; }; f' push -u origin main
gh api -X POST repos/<账号>/<repo名>/pages -f source[branch]=main -f source[path]=/
```

轮询等上线：

```bash
for i in $(seq 1 12); do
  code=$(curl -sL -o /dev/null -w "%{http_code}" "$URL")
  [ "$code" = "200" ] && break; sleep 8
done
```

### 第 4 步：生成二维码

```bash
python3 <skill-directory>/scripts/build_qrs.py \
  --base "https://<账号>.github.io/<repo>/" \
  --deploy /tmp/ksdeploy \
  --out /workspace/二维码
```

产出：
- `二维码/<id>.png` —— 每个视频一张（含标题、播放量文案）
- `二维码/二维码总表.png` —— 所有视频总览，带编号
- `二维码/<id>_印刷版.png` —— 黑白高对比，适合印刷

### 第 5 步：验证（不可跳过）

```bash
python3 <skill-directory>/scripts/verify.py "$URL" "<期望标题关键词>"
```

会用 cv2 解码 + Playwright 真实渲染双重校验。只有两项都通过才能交付。

## 日常维护

**加视频 / 换链接**：只改 `videos.json`，push 一次，二维码不变。

网页改法：GitHub 打开 `videos.json` → 铅笔 ✏️ → 追加对象（注意逗号）→ Commit。

脚本改法（**加完自动备份**）：
```bash
python3 <skill-directory>/scripts/add_video.py --deploy /tmp/ksdeploy \
  --base "https://<账号>.github.io/<repo>/" \
  --url "https://v.kuaishou.com/xxx" --title "标题" --desc "副标题" --plays "1234"
```

`add_video.py` 默认会：追加视频 → 推送 main → 重建全部二维码 → **自动备份**。
加 `--no-backup` 可跳过备份，`--no-push` 可跳过推送（本地测试用）。

## 备份机制

三层备份，因为 `/workspace` 活不过沙箱重建：

| 层级 | 位置 | 持久性 |
|---|---|---|
| 1 | `/workspace/备份_<日期>/` | 沙箱内，临时 |
| 2 | zip 包（用户下载到本地） | 永久 |
| 3 | **GitHub `backup` 分支** | **永久** ⭐ |

单独执行备份：
```bash
python3 <skill-directory>/scripts/backup.py --deploy /tmp/ksdeploy
```

备份内容：`源码/` `二维码/` `技能/` `文档/` + `还原.sh`。

实现要点：用 `git worktree` 在 `/tmp` 建临时工作区操作 `backup` 分支，**不污染主工作区**，
主分支始终保持干净。`backup` 分支与 `main` 完全隔离，不影响 Pages 线上页面。

### 恢复

```bash
bash /workspace/备份_<日期>/还原.sh
```

自动：还原源码 → 还原二维码 → 还原技能 → 推回 GitHub → 验证线上 200。

## 交付话术要点

- 明确告诉用户**哪张是长期有效的**（指向跳转页的那张），哪张不是（直接编码短链的）
- 说清失效风险转移：从"平台说了算"变成"你自己的托管账号说了算"
- 提醒印刷尺寸 ≥2.5cm、留白 ≥1cm、印完实测
- 提醒用户把 zip 备份**下载到本地**，GitHub 那份虽可靠但换账号/误删仍有风险
- `videos.json` 是最关键文件（记录所有 id 和链接），id 发布后不能改
