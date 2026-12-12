#!/usr/bin/env python3
"""
向 videos.json 追加视频并推送、重建二维码。

单个：
  python3 add_video.py --deploy /tmp/ksdeploy --base https://u.github.io/r/ \
    --url "https://v.kuaishou.com/x" --title "标题" --desc "副标题" --plays "123"

批量（每行 链接|标题|副标题|播放量）：
  python3 add_video.py --deploy /tmp/ksdeploy --base ... --file 清单.txt
"""
import argparse, json, os, re, subprocess, sys


def slugify(s):
    """生成 URL 安全的 id。中文无法直译，改用 pinyin 风格的稳定哈希短码。"""
    import hashlib
    s = (s or "").strip()
    # 纯 ASCII 标题：保留可读性
    ascii_part = re.sub(r"[^a-z0-9\-_]+", "-", s.lower()).strip("-")
    if ascii_part and len(ascii_part) >= 2:
        return ascii_part[:30]
    # 含中文等情况：用内容哈希生成稳定短码
    h = hashlib.md5(s.encode("utf-8")).hexdigest()[:8]
    return "v" + h


def add_one(data, url, title, desc, plays):
    vids = data.setdefault("videos", [])
    base = slugify(title)[:30]
    vid = base
    n, exist = 2, {v["id"] for v in vids}
    while vid in exist:
        vid = "%s-%d" % (base, n)
        n += 1
    vids.append({"id": vid, "url": url, "title": title,
                 "desc": desc, "plays": plays, "site": "快手"})
    return vid


def push(deploy):
    user = subprocess.run(["gh", "api", "user", "--jq", ".login"],
                          capture_output=True, text=True).stdout.strip()
    token = subprocess.run(["gh", "auth", "token"],
                           capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, GH_USER=user, GH_TOKEN=token)
    subprocess.run(["git", "add", "-A"], cwd=deploy)
    subprocess.run(["git", "-c", "user.name=wb", "-c", "user.email=wb@local",
                    "commit", "-m", "feat: add video"], cwd=deploy,
                   capture_output=True, text=True)
    r = subprocess.run(["git", "-c",
                        "credential.helper=!f() { echo username=$GH_USER; echo password=$GH_TOKEN; }; f",
                        "push"], cwd=deploy, env=env, capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", required=True)
    ap.add_argument("--base", default="")
    ap.add_argument("--url")
    ap.add_argument("--title", default="视频")
    ap.add_argument("--desc", default="")
    ap.add_argument("--plays", default="")
    ap.add_argument("--file")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-backup", action="store_true", help="跳过自动备份")
    a = ap.parse_args()

    jp = os.path.join(a.deploy, "videos.json")
    data = json.load(open(jp, encoding="utf-8"))

    if a.file:
        for line in open(a.file, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = (line.split("|") + ["", "", "", ""])[:4]
            print("added:", add_one(data, p[0].strip(), p[1].strip(), p[2].strip(), p[3].strip()))
    else:
        if not a.url:
            sys.exit("需要 --url 或 --file")
        print("added:", add_one(data, a.url, a.title, a.desc, a.plays))

    json.dump(data, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("videos.json 已更新，共", len(data["videos"]), "个视频")

    if not a.no_push:
        push(a.deploy)

    if a.base:
        here = os.path.dirname(os.path.abspath(__file__))
        subprocess.run([sys.executable, os.path.join(here, "build_qrs.py"),
                        "--base", a.base, "--deploy", a.deploy])

    # 自动备份（默认开启，--no-backup 可关闭）
    if not a.no_backup:
        here = os.path.dirname(os.path.abspath(__file__))
        print("==> 自动备份中...")
        r = subprocess.run([sys.executable, os.path.join(here, "backup.py"),
                            "--deploy", a.deploy])
        if r.returncode != 0:
            print("[WARN] 备份未完成，可稍后手动执行 backup.py")


if __name__ == "__main__":
    main()
