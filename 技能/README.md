# 快手视频长期二维码 · 技能说明

> 这个技能解决一个具体问题：**平台短链会失效，二维码不能重印**。

## 核心原理

```
二维码 → 你自己控制的固定网址（跳转页）→ 短视频链接
              ↑ 永不变                    ↑ 失效了改这里
```

直接编码 `v.kuaishou.com/xxx` 的码是**不可靠的**：短链一挂，码就废，已印在包装上的物料全部作废。

## 目录结构

```
ks-video-qrcode/
├── SKILL.md                  # 技能主文档（触发条件、流程、坑）
├── README.md                 # 快速上手
├── assets/
│   ├── index.html            # 跳转页模板（多视频版，?id= 区分）
│   └── videos.json           # 视频配置模板
└── scripts/
    ├── build_qrs.py          # 批量生成二维码 + 总表 + 印刷版
    ├── add_video.py          # 追加视频 → 推送 → 重出码 → 自动备份
    ├── backup.py             # 三层备份（本地 + zip + GitHub backup 分支）
    └── verify.py             # cv2 解码 + Playwright 渲染双重校验
```

## 快速开始

```bash
# 1. 生成二维码（从已有 videos.json）
python3 scripts/build_qrs.py \
  --base "https://user.github.io/repo/" \
  --deploy /path/to/deploy \
  --out /workspace/二维码

# 2. 加视频（自动分配 id、推送、重出码、备份）
python3 scripts/add_video.py \
  --deploy /path/to/deploy --base "https://user.github.io/repo/" \
  --url "https://v.kuaishou.com/xxx" --title "标题" --desc "副标题" --plays "1234"

# 3. 单独备份
python3 scripts/backup.py --deploy /path/to/deploy

# 4. 验证（必须做）
python3 scripts/verify.py "二维码.png" "页面URL" "标题关键词"
```

## 实测踩过的坑（重要）

| 坑 | 现象 | 解法 |
|---|---|---|
| **需要登录的托管** | WorkBuddy 资料库链接扫码后跳登录页，用户根本打不开 | 只用匿名可访问的托管（GitHub Pages 等） |
| **Pages 生效延迟** | 刚部署访问返回 404 | 轮询等待，通常 1 分钟内 |
| **git push 无权限** | `No anonymous write access` | 每次 push 注入 `GH_TOKEN=$(gh auth token)` |
| **`gh repo create --push`** | 无 commit 时整体失败，仓库没建成 | 先 commit，再单独 create |
| **中文文件名** | 部分环境 URL 编码出错 | 统一用 `index.html` |
| **中文标题转 id** | 过滤后变成 `video`，无法区分 | 用内容哈希生成 `v+8位短码` |
| **单视频 URL 缺 id** | 页面取不到视频，空白 | 无论单多视频，URL 一律带 `?id=` |

## 验证标准

不能只看 HTTP 200。必须：

1. `cv2.QRCodeDetector` 解码结果 **完全等于** 目标网址
2. Playwright 真实渲染，页面含预期标题、按钮 href 正确
3. 不存在的 id 要显示友好错误页，不能白屏

## 交付话术

- 明确区分「长期有效」（指向跳转页）与「会失效」（直编短链）
- 风险已从「平台说了算」转移到「你的托管账号说了算」
- 印刷：边长 ≥2.5cm，留白 ≥1cm，印完实测
- 备份 `index.html` + `videos.json`
